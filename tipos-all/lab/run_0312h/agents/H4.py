"""H4: equipment / procedure eras. Energy-distance two-sample tests at documented dates.
Pre-registration: agents/H4_prereg.md (2026-12-03T08:46:11Z). Run: python3 -I agents/H4.py
"""
import json, os, time, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
T0 = time.time()
WIN = 300
B_LOCAL, B_GLOBAL, B_DISCO, B_WF = 9999, 2999, 1999, 20000
if os.environ.get('H4_QUICK'):  # smoke test only
    B_LOCAL, B_GLOBAL, B_DISCO, B_WF = 199, 49, 49, 499


def log(*a):
    print(f'[{time.time()-T0:7.1f}s]', *a, flush=True)


def d(s):
    return dt.date.fromisoformat(s)


# ---------------------------------------------------------------- data
def load(game):
    return json.load(open(os.path.join(DATA, game + '.json')))


def valid_set(m, k, N):
    return m is not None and len(m) == k and len(set(m)) == k and all(1 <= x <= N for x in m)


def make_series(name, recs, k, N, key_main, key_order):
    dates, mains, orders = [], [], []
    for r in recs:
        m, o = key_main(r), key_order(r)
        dates.append(d(r['date'])); mains.append(sorted(m)); orders.append(o)
    return dict(name=name, k=k, N=N, dates=np.array(dates), main=mains, order=orders)


def order_valid_mask(s):
    k = s['k']; n = len(s['main'])
    is_sorted = np.zeros(n, bool); ok = np.zeros(n, bool)
    for i, (m, o) in enumerate(zip(s['main'], s['order'])):
        if o is None or len(o) != k or sorted(o) != m:
            continue
        if list(o) == m:
            is_sorted[i] = True
            continue
        ok[i] = True
    years = np.array([x.year for x in s['dates']])
    bad_years = []
    for y in np.unique(years):
        sel = years == y
        if is_sorted[sel].mean() > 0.05:
            bad_years.append(int(y)); ok[sel] = False
    return ok, bad_years, float(is_sorted.mean())


def feat_I(s):
    X = np.zeros((len(s['main']), s['N']))
    for i, m in enumerate(s['main']):
        X[i, np.array(m) - 1] = 1.0
    return X


def feat_O(s, idx):
    return np.array([s['order'][i] for i in idx], float) / s['N']


def dist(X):
    G = X @ X.T
    sq = np.diag(G)
    D2 = sq[:, None] + sq[None, :] - 2 * G
    np.maximum(D2, 0, out=D2)
    return np.sqrt(D2)


# ---------------------------------------------------------------- energy stats
def T_from_M(M, n):
    """two-sample energy statistic, first n rows = sample A."""
    m = M.shape[0] - n
    sAA = M[:n, :n].sum(); sBB = M[n:, n:].sum(); sAB = M[:n, n:].sum()
    E = 2 * sAB / (n * m) - sAA / n ** 2 - sBB / m ** 2
    return n * m / (n + m) * E, E, sAB / (n * m)


def local_perm(M, n, B, rng, chunk=2000):
    N = M.shape[0]; m = N - n
    Tobs, Eobs, cross = T_from_M(M, n)
    r = M.sum(1); tot = r.sum()
    Ts = []
    done = 0
    while done < B:
        b = min(chunk, B - done)
        L = np.zeros((N, b))
        for j in range(b):
            L[rng.permutation(N)[:n], j] = 1.0
        ML = M @ L
        sAA = (L * ML).sum(0); sA = L.T @ r
        sAB = sA - sAA; sBB = tot - sAA - 2 * sAB
        E = 2 * sAB / (n * m) - sAA / n ** 2 - sBB / m ** 2
        Ts.append(n * m / (n + m) * E); done += b
    Ts = np.concatenate(Ts)
    p = (1 + np.sum(Ts >= Tobs)) / (B + 1)
    return dict(T=float(Tobs), E=float(Eobs), E_rel=float(Eobs / (2 * cross)),
                z_local=float((Tobs - Ts.mean()) / Ts.std()), p_local=float(p), n_before=int(n), n_after=int(m))


# ---------------------------------------------------------------- dates / cells
DATES = {
    'D1': ('Venus 2009 (year of manufacture)', '2009-01-01', '2010-01-01'),
    'D2': ('Akanis framework 15.10.2014', '2014-10-15', '2014-10-15'),
    'D3': ('Venus sold back 21.09.2020', '2020-09-21', '2020-09-21'),
    'D4': ('Topaze6+1 contract 2.10.2024 / delivery <=04.2025', '2024-10-02', '2025-05-01'),
    'D5': ('Friday draws from 07.03.2025', '2025-03-07', '2025-03-07'),
}


def window(dates, before, after):
    ib = np.where(dates < d(before))[0][-WIN:]
    ia = np.where(dates >= d(after))[0][:WIN]
    return ib, ia


def friday_ok(dates):
    ib, ia = window(dates, '2025-03-07', '2025-03-07')
    fri_after = any(dates[i].weekday() == 4 for i in ia)
    fri_before = any(dates[i].weekday() == 4 for i in ib)
    return fri_after and not fri_before, dict(fridays_after=int(sum(dates[i].weekday() == 4 for i in ia)),
                                             fridays_before=int(sum(dates[i].weekday() == 4 for i in ib)))


# ---------------------------------------------------------------- build series
loto = load('Loto')
lrec = [r for r in loto if valid_set(r['main'], 6, 49) and r.get('draw2') and valid_set(r['draw2'].get('main2'), 6, 49)]
LI = make_series('Loto I', lrec, 6, 49, lambda r: r['main'], lambda r: r['order'])
LII = make_series('Loto II', lrec, 6, 49, lambda r: r['draw2']['main2'], lambda r: r['draw2']['order2'])
l5 = [r for r in load('Loto5z35') if valid_set(r['main'], 5, 35)]
L5 = make_series('Loto 5 z 35', l5, 5, 35, lambda r: r['main'], lambda r: r['order'])
em = [r for r in load('Euromiliony') if valid_set(r['main'], 7, 33)]
EM = make_series('Euromiliony', em, 7, 33, lambda r: r['main'], lambda r: r['order'])
ej = [r for r in load('Eurojackpot') if valid_set(r['main'], 5, 50)]
EJ = make_series('Eurojackpot (control)', ej, 5, 50, lambda r: r['main'], lambda r: r['order'])
SERIES = {'LI': LI, 'LII': LII, 'L5': L5, 'EM': EM, 'EJ': EJ}
GROUP = {'LI': 'loto', 'LII': 'loto', 'L5': 'l5', 'EM': 'em', 'EJ': 'ej'}  # joint shuffle groups
APPLIC = {'LI': ['D1', 'D2', 'D3', 'D4', 'D5'], 'LII': ['D1', 'D2', 'D3', 'D4', 'D5'],
          'L5': ['D1', 'D2', 'D3', 'D4', 'D5'], 'EM': ['D3', 'D4'], 'EJ': ['D3', 'D4', 'D5']}

out = dict(agent='H4', prereg='agents/H4_prereg.md (2026-12-03T08:46:11Z)', data={}, H1={}, H2={}, H3={}, H4={}, control={})
for key, s in SERIES.items():
    ok, bad_years, frac_sorted = order_valid_mask(s)
    s['ord_ok'] = ok
    out['data'][key] = dict(n=len(s['main']), first=str(s['dates'][0]), last=str(s['dates'][-1]),
                            order_valid=int(ok.sum()), order_bad_years=bad_years, frac_sorted_records=round(frac_sorted, 4))
    log(key, out['data'][key])
out['data']['loto_evenings_dropped'] = len(loto) - len(lrec)

# D5 applicability
d5_info = {}
for key in ['LI', 'LII', 'L5', 'EM']:
    app, info = friday_ok(SERIES[key]['dates'])
    d5_info[key] = dict(applicable=bool(app), **info)
    if not app and 'D5' in APPLIC[key]:
        APPLIC[key].remove('D5')
out['data']['D5_applicability'] = d5_info
log('D5', d5_info)

# ---------------------------------------------------------------- distance matrices
DI = {k: dist(feat_I(s)) for k, s in SERIES.items()}
SUBO = {k: np.where(s['ord_ok'])[0] for k, s in SERIES.items()}
DO = {k: dist(feat_O(s, SUBO[k])) for k, s in SERIES.items()}
log('distances done')


def build_cells(feature):
    cells = []
    for key, s in SERIES.items():
        for dc in APPLIC[key]:
            _, before, after = DATES[dc]
            if feature == 'I':
                ib, ia = window(s['dates'], before, after)
            else:
                ib, ia = window(s['dates'][SUBO[key]], before, after)  # positions within valid-order subseries
            if feature == 'O' and (len(ib) < 100 or len(ia) < 100):
                continue
            if feature == 'I' and (len(ib) < 30 or len(ia) < 30):
                continue
            cells.append(dict(series=key, date=dc, ib=ib, ia=ia))
    return cells


def run_cells(feature, cells, seed_local):
    rng = np.random.default_rng(seed_local)
    for c in cells:
        D = DI[c['series']] if feature == 'I' else DO[c['series']]
        S = np.concatenate([c['ib'], c['ia']])
        M = D[np.ix_(S, S)]
        c['res'] = local_perm(M, len(c['ib']), B_LOCAL, rng)
        dates = SERIES[c['series']]['dates'] if feature == 'I' else SERIES[c['series']]['dates'][SUBO[c['series']]]
        c['res'].update(before_span=[str(dates[c['ib'][0]]), str(dates[c['ib'][-1]])],
                        after_span=[str(dates[c['ia'][0]]), str(dates[c['ia'][-1]])])
        log(feature, c['series'], c['date'], {k: round(v, 4) if isinstance(v, float) else v for k, v in c['res'].items()})


def global_maxT(feature, cells, B, seed):
    """null: each series shuffled in time (Loto I/II evenings jointly); recompute all cells."""
    rng = np.random.default_rng(seed)
    Tobs = np.array([c['res']['T'] for c in cells])
    Tnull = np.zeros((B, len(cells)))
    groups = sorted(set(GROUP[c['series']] for c in cells))
    for b in range(B):
        perms = {}
        for g in groups:
            if feature == 'I':
                n = len(SERIES['LI' if g == 'loto' else {'l5': 'L5', 'em': 'EM', 'ej': 'EJ'}[g]]['main'])
                perms[g] = rng.permutation(n)
        for j, c in enumerate(cells):
            key = c['series']
            if feature == 'I':
                pi = perms[GROUP[key]]
                D = DI[key]
            else:  # valid-order subsets differ between Loto I and II: shuffle each subseries separately
                if key not in perms:
                    perms[key] = rng.permutation(len(SUBO[key]))
                pi = perms[key]
                D = DO[key]
            S = pi[np.concatenate([c['ib'], c['ia']])]
            Tnull[b, j] = T_from_M(D[np.ix_(S, S)], len(c['ib']))[0]
    mu, sd = Tnull.mean(0), Tnull.std(0)
    zobs = (Tobs - mu) / sd
    znull = (Tnull - mu) / sd
    maxT = zobs.max()
    p = (1 + np.sum(znull.max(1) >= maxT)) / (B + 1)
    sumZ = zobs.sum(); p_sum = (1 + np.sum(znull.sum(1) >= sumZ)) / (B + 1)
    for j, c in enumerate(cells):
        c['res']['z_global'] = float(zobs[j])
        c['res']['p_global_cell'] = float((1 + np.sum(Tnull[:, j] >= Tobs[j])) / (B + 1))
    return dict(maxT=float(maxT), p_maxT=float(p), argmax=f"{cells[int(zobs.argmax())]['series']}-{cells[int(zobs.argmax())]['date']}",
                sumZ=float(sumZ), p_sumZ_secondary=float(p_sum), B=B, n_cells=len(cells))


def halves_followup(feature, c, seed):
    rng = np.random.default_rng(seed)
    D = DI[c['series']] if feature == 'I' else DO[c['series']]
    h = {}
    nb, na = len(c['ib']), len(c['ia'])
    for name, ib, ia in [('near', c['ib'][nb // 2:], c['ia'][:na // 2]), ('far', c['ib'][:nb // 2], c['ia'][na // 2:])]:
        S = np.concatenate([ib, ia])
        r = local_perm(D[np.ix_(S, S)], len(ib), 4999, rng)
        h[name] = dict(p=r['p_local'], z=r['z_local'], n=[int(len(ib)), int(len(ia))])
    return h


def cell_table(cells):
    return [dict(series=c['series'], date=c['date'], event=DATES[c['date']][0], **c['res']) for c in cells]


# ---------------------------------------------------------------- H1 / H2 (+ control cells)
results_cells = {}
for feature, hkey, seed_loc, seed_glob, seed_ctrl in [('I', 'H1', 4411, 4401, 4405), ('O', 'H2', 4412, 4402, 4406)]:
    cells = build_cells(feature)
    run_cells(feature, cells, seed_loc)
    tip = [c for c in cells if c['series'] != 'EJ']
    ctl = [c for c in cells if c['series'] == 'EJ']
    om = global_maxT(feature, tip, B_GLOBAL, seed_glob)
    log(hkey, 'omnibus', om)
    omc = global_maxT(feature, ctl, B_GLOBAL, seed_ctrl) if ctl else None
    log(hkey, 'control omnibus', omc)
    fol = {}
    for c in tip:
        if c['res']['p_local'] < 0.01:
            fol[f"{c['series']}-{c['date']}"] = halves_followup(feature, c, 4420)
    out[hkey] = dict(feature='indicator 0/1' if feature == 'I' else 'order/N vector', omnibus=om,
                     cells=cell_table(tip), followup_halves=fol)
    out['control'][hkey + '_EJ'] = dict(omnibus=omc, cells=cell_table(ctl))
    results_cells[hkey] = tip

# ---------------------------------------------------------------- H3 DISCO over whole eras
ERAS = [('E0', None, '2009-01-01'), ('E1', '2010-01-01', '2014-10-15'), ('E2', '2014-10-15', '2020-09-21'),
        ('E3', '2020-09-21', '2024-10-02'), ('E4', '2025-05-01', None)]


def era_labels(dates):
    lab = -np.ones(len(dates), int)
    for j, (_, a, b) in enumerate(ERAS):
        sel = np.ones(len(dates), bool)
        if a: sel &= np.array([x >= d(a) for x in dates])
        if b: sel &= np.array([x < d(b) for x in dates])
        lab[sel] = j
    return lab


def disco_stat_batch(D, Ls, sizes):
    """Ls: N x (K*b) one-hot blocks; returns statistic per perm."""
    K = len(sizes)
    G = Ls.T @ (D @ Ls)  # (K*b)x(K*b) — only diagonal blocks needed
    b = Ls.shape[1] // K
    stats = np.zeros(b)
    for t in range(b):
        g = G[t * K:(t + 1) * K, t * K:(t + 1) * K]
        s = 0.0
        for j in range(K):
            for l in range(j + 1, K):
                nj, nl = sizes[j], sizes[l]
                E = 2 * g[j, l] / (nj * nl) - g[j, j] / nj ** 2 - g[l, l] / nl ** 2
                s += nj * nl / (nj + nl) * E
        stats[t] = s
    return stats


def onehot_blocks(labs_list, K):
    N = len(labs_list[0]); b = len(labs_list)
    L = np.zeros((N, K * b))
    for t, lab in enumerate(labs_list):
        L[np.arange(N), t * K + lab] = 1.0
    return L


rng3 = np.random.default_rng(4403)
h3 = {}
disco_null = {}
loto_perms = None
for key in ['LI', 'LII', 'L5', 'EM', 'EJ']:
    s = SERIES[key]
    lab = era_labels(s['dates'])
    keep = np.where(lab >= 0)[0]
    labk = lab[keep]
    present = sorted(set(labk.tolist()))
    remap = {e: i for i, e in enumerate(present)}
    labk = np.array([remap[x] for x in labk])
    K = len(present); sizes = np.bincount(labk, minlength=K)
    D = DI[key][np.ix_(keep, keep)]
    Tobs = disco_stat_batch(D, onehot_blocks([labk], K), sizes)[0]
    if key == 'LI':
        loto_perms = [rng3.permutation(len(keep)) for _ in range(B_DISCO)]
    perms = loto_perms if key in ('LI', 'LII') else [rng3.permutation(len(keep)) for _ in range(B_DISCO)]
    Tn = []
    for st in range(0, B_DISCO, 50):
        Tn.append(disco_stat_batch(D, onehot_blocks([labk[p] for p in perms[st:st + 50]], K), sizes))
    Tn = np.concatenate(Tn)
    disco_null[key] = (Tobs, Tn)
    h3[key] = dict(eras=[ERAS[e][0] for e in present], sizes=sizes.tolist(), stat=float(Tobs),
                   z=float((Tobs - Tn.mean()) / Tn.std()), p=float((1 + np.sum(Tn >= Tobs)) / (B_DISCO + 1)))
    log('H3', key, h3[key])
tipk = ['LI', 'LII', 'L5', 'EM']
Z = np.array([(disco_null[k][1] - disco_null[k][1].mean()) / disco_null[k][1].std() for k in tipk]).T
zo = np.array([h3[k]['z'] for k in tipk])
out['H3'] = dict(per_series={k: h3[k] for k in tipk}, omnibus=dict(maxT=float(zo.max()), argmax=tipk[int(zo.argmax())],
                 p_maxT=float((1 + np.sum(Z.max(1) >= zo.max())) / (B_DISCO + 1)), B=B_DISCO))
out['control']['H3_EJ'] = h3['EJ']
log('H3 omnibus', out['H3']['omnibus'])

# ---------------------------------------------------------------- H4 walk-forward in the current era
def era_start_for(key):
    sig = [c for c in results_cells['H1'] if c['series'] == key and c['res']['p_local'] < 0.01]
    if not sig:
        return '2025-05-01', 'default (no H1 cell p<0.01)'
    last = max(sig, key=lambda c: d(DATES[c['date']][2]))
    return DATES[last['date']][2], f"after significant cell {last['date']}"


def walk_forward(key, start, rng, B):
    s = SERIES[key]; k, N = s['k'], s['N']; n = len(s['main'])
    dates = s['dates']
    era = np.where(dates >= d(start))[0]
    X = feat_I(s)
    q = k / N
    rows = []
    for t in era:
        prior = era[era < t]
        if t < int(np.floor(0.8 * n)) or len(prior) < 20:
            continue
        c = X[prior].sum(0); nt = len(prior)
        z = (c - nt * q) / np.sqrt(nt * q * (1 - q))
        rows.append((t, z))
    if not rows:
        return None
    Zs = np.array([r[1] for r in rows])  # T x N
    S_obs = np.array([Zs[i, np.array(s['main'][t]) - 1].sum() for i, (t, _) in enumerate(rows)])
    var = k * (N - k) / (N * (N - 1)) * (Zs ** 2).sum(1)
    den = np.sqrt(var.sum())
    Zobs = S_obs.sum() / den
    # hot ticket
    hits = []
    for i, (t, z) in enumerate(rows):
        prior_c = z  # ordering by z == ordering by count
        order = np.lexsort((np.arange(N), -prior_c))
        ticket = set((order[:k] + 1).tolist())
        hits.append(len(ticket & set(s['main'][t])))
    # null: uniform random draws for eval rows
    Tn = len(rows)
    Znull = np.zeros(B)
    for bb in range(0, B, 500):
        bsz = min(500, B - bb)
        R = rng.random((bsz, Tn, N)).argsort(2)[:, :, :k]  # random k-subsets
        sc = np.take_along_axis(np.broadcast_to(Zs, (bsz, Tn, N)), R, 2).sum(2).sum(1)
        Znull[bb:bb + bsz] = sc / den
    return dict(era_start=start, n_eval=Tn, eval_span=[str(dates[rows[0][0]]), str(dates[rows[-1][0]])],
                Z=float(Zobs), p_one_sided=float((1 + np.sum(Znull >= Zobs)) / (B + 1)),
                mean_S=float(S_obs.mean()), hot_ticket_mean_hits=float(np.mean(hits)), expected_hits=k * k / N,
                hot_ticket_lift=float(np.mean(hits) / (k * k / N))), Znull


rng4 = np.random.default_rng(4404)
h4 = {}; nulls = []
for key in tipk:
    start, why = era_start_for(key)
    r, zn = walk_forward(key, start, rng4, B_WF)
    r['era_rule'] = why
    h4[key] = r; nulls.append(zn)
    log('H4', key, r)
Zom = sum(h4[k]['Z'] for k in tipk) / 2.0
Znull_om = np.sum(nulls, 0) / 2.0
out['H4'] = dict(per_series=h4, omnibus=dict(Z=float(Zom), p_one_sided=float((1 + np.sum(Znull_om >= Zom)) / (B_WF + 1)), B=B_WF))
log('H4 omnibus', out['H4']['omnibus'])
rc, _ = walk_forward('EJ', '2025-05-01', np.random.default_rng(4407), B_WF)
out['control']['H4_EJ'] = rc
log('H4 control EJ', rc)

# ---------------------------------------------------------------- NOT pre-registered extras
# (a) D5 cells for Loto I/II (excluded by the pre-registered applicability rule: 4 Friday draws in the before-window)
lf = SERIES['LI']['dates']; ib, ia = window(lf, '2025-03-07', '2025-03-07')
out['data']['loto_fridays_before_D5'] = [str(lf[i]) for i in ib if lf[i].weekday() == 4]
expl = {}
rngx = np.random.default_rng(4430)
for key in ['LI', 'LII']:
    S = np.concatenate([ib, ia])
    expl[key + '-D5-I'] = local_perm(DI[key][np.ix_(S, S)], len(ib), B_LOCAL, rngx)
    ibo, iao = window(SERIES[key]['dates'][SUBO[key]], '2025-03-07', '2025-03-07')
    S = np.concatenate([ibo, iao])
    expl[key + '-D5-O'] = local_perm(DO[key][np.ix_(S, S)], len(ibo), B_LOCAL, rngx)
out['exploratory_not_prereg'] = dict(loto_D5_cells=expl)
log('exploratory D5', expl)


# (b) power of the indicator energy test: 5/35, 300 vs 248 draws; after-sample has 5 balls with weight 1+delta, 5 with 1-delta
def weighted_draw(w, k, rng):
    w = w.copy(); out_ = []
    for _ in range(k):
        i = rng.choice(len(w), p=w / w.sum()); out_.append(i); w[i] = 0
    return out_


rngp = np.random.default_rng(4440)
power = {}
for delta in [0.1, 0.2, 0.3, 0.5]:
    hits = 0; R = 60
    for rep in range(R):
        Xa = np.zeros((300, 35)); Xb = np.zeros((248, 35))
        for i in range(300): Xa[i, rngp.choice(35, 5, replace=False)] = 1
        w = np.ones(35); w[:5] += delta; w[5:10] -= delta
        for i in range(248): Xb[i, weighted_draw(w, 5, rngp)] = 1
        M = dist(np.vstack([Xa, Xb]))
        hits += local_perm(M, 300, 199, rngp)['p_local'] <= 0.01
    # implied change of per-draw inclusion probability of a +delta ball
    sim = np.zeros(35)
    for i in range(20000): sim[weighted_draw(w, 5, rngp)] += 1
    power[f'delta={delta}'] = dict(power_alpha01=hits / R, incl_prob_up=float(sim[:5].mean() / 20000),
                                   incl_prob_down=float(sim[5:10].mean() / 20000), incl_prob_fair=5 / 35)
    log('power', delta, power[f'delta={delta}'])
out['exploratory_not_prereg']['power_L5_I_300v248'] = power

out['summary_raw_p'] = dict(H1=out['H1']['omnibus']['p_maxT'], H2=out['H2']['omnibus']['p_maxT'],
                            H3=out['H3']['omnibus']['p_maxT'], H4=out['H4']['omnibus']['p_one_sided'],
                            control_EJ_I=out['control']['H1_EJ']['omnibus']['p_maxT'] if out['control']['H1_EJ']['omnibus'] else None,
                            control_EJ_O=out['control']['H2_EJ']['omnibus']['p_maxT'] if out['control']['H2_EJ']['omnibus'] else None,
                            control_EJ_H3=out['control']['H3_EJ']['p'], control_EJ_H4=rc['p_one_sided'])
out['runtime_s'] = round(time.time() - T0, 1)
json.dump(out, open(os.path.join(HERE, 'H4_quick.json' if os.environ.get('H4_QUICK') else 'H4.json'), 'w'), indent=1, ensure_ascii=False)
log('saved', out['summary_raw_p'])
