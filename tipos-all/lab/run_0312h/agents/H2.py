"""H2: Joker digit drums (6 drums x 10 balls 0-9).

Pre-registration: agents/H2_prereg.md (2026-12-03T08:45:15Z).
Run: python3 -I agents/H2.py   (numpy only, fixed seeds)
Output: agents/H2.json
"""
import json, math, os, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
OUT = os.path.join(HERE, 'H2.json')
SEED0 = 20261203
B_MC = 100_000
B_PERM = 10_000
P10 = np.full(10, 0.1)

EPOCHS = [('E1', '0000-00-00', '2014-10-15'),
          ('E2', '2014-10-15', '2020-09-21'),
          ('E3', '2020-09-21', '2024-10-02'),
          ('TR', '2024-10-02', '2025-05-01'),   # transition window (Topaze contract -> delivery)
          ('E4', '2025-05-01', '9999-99-99')]
MAIN_EPOCHS = ['E1', 'E2', 'E3', 'E4']


def pval(null, obs):
    null = np.asarray(null)
    return float((1 + np.sum(null >= obs - 1e-12)) / (1 + null.size))


# ---------------------------------------------------------------- data
def load(game):
    return json.load(open(os.path.join(DATA, game + '.json')))


def valid(j):
    return isinstance(j, list) and len(j) == 6 and all(isinstance(x, int) and 0 <= x <= 9 for x in j)


def build():
    audit = {}
    lo = {r['date']: r['joker'] for r in load('Loto') if r.get('joker') is not None}
    l5 = {r['date']: r['joker'] for r in load('Loto5z35') if r.get('joker') is not None}
    bad = {'Loto': [d for d, j in lo.items() if not valid(j)], 'Loto5z35': [d for d, j in l5.items() if not valid(j)]}
    common = sorted(set(lo) & set(l5))
    conflicts = [d for d in common if valid(lo[d]) and valid(l5[d]) and lo[d] != l5[d]]
    audit['L_merge'] = {'loto_jokers': len(lo), 'loto5z35_jokers': len(l5), 'common_dates': len(common),
                        'conflicting_dates': conflicts, 'conflict_share': len(conflicts) / max(1, len(common)),
                        'only_in_loto5z35': len(set(l5) - set(lo)), 'only_in_loto': len(set(lo) - set(l5))}
    assert len(conflicts) / max(1, len(common)) < 0.05, 'pre-registered: >5% conflicts -> separate streams'
    L = {}
    for d in sorted(set(lo) | set(l5)):
        if d in conflicts:
            continue
        j = lo.get(d) if (d in lo and valid(lo[d])) else l5.get(d)
        if valid(j):
            L[d] = j
    M, J = {}, {}
    for game, S in (('Euromiliony', M), ('Eurojackpot', J)):
        rows = load(game)
        nj = 0
        for r in rows:
            j = r.get('joker')
            if j is None:
                continue
            nj += 1
            if valid(j):
                S[r['date']] = j
            else:
                bad.setdefault(game, []).append(r['date'])
        audit[game] = {'draws': len(rows), 'with_joker': nj, 'valid': len(S),
                       'first_joker': min(S) if S else None, 'last_joker': max(S) if S else None,
                       'first_draw': rows[0]['date']}
    audit['invalid_jokers'] = bad
    # same-date identity checks (identical 6 digits on same date => one physical draw)
    def same(a, b):
        cd = sorted(set(a) & set(b))
        return {'common_dates': len(cd), 'identical': [d for d in cd if a[d] == b[d]],
                'mean_digit_matches_per_position': (float(np.mean([np.mean(np.array(a[d]) == np.array(b[d])) for d in cd])) if cd else None)}
    audit['same_date'] = {'L_vs_M': same(L, M), 'L_vs_J': same(L, J), 'M_vs_J': same(M, J)}
    dup = set()
    for name, (a, b) in {'M_in_L': (L, M), 'J_in_L': (L, J), 'J_in_M': (M, J)}.items():
        for d in set(a) & set(b):
            if a[d] == b[d]:
                dup.add((name[0], d))
    recs = []
    for s, S in (('L', L), ('M', M), ('J', J)):
        for d, j in S.items():
            if (s, d) in dup:
                continue
            recs.append((d, 'LMJ'.index(s), j))
    audit['dedup_removed'] = sorted([f'{s}:{d}' for s, d in dup])
    recs.sort(key=lambda r: (r[0], r[1]))
    dates = np.array([r[0] for r in recs])
    stream = np.array([r[1] for r in recs])
    X = np.array([r[2] for r in recs], dtype=np.int64)
    # holdout: last 20% of each stream (by date)
    hold = np.zeros(len(recs), bool)
    for s in range(3):
        idx = np.where(stream == s)[0]           # already date-sorted
        k = math.ceil(0.2 * len(idx))
        hold[idx[len(idx) - k:]] = True
    ep = np.array([next(i for i, (_, a, b) in enumerate(EPOCHS) if a <= d < b) for d in dates])
    # sortedness audit: share of non-decreasing jokers by year & stream (expected 5005/1e6)
    nd = np.all(np.diff(X, axis=1) >= 0, axis=1)
    years = np.array([int(d[:4]) for d in dates])
    srt = {}
    for s in range(3):
        for y in sorted(set(years[stream == s])):
            m = (stream == s) & (years == y)
            if nd[m].sum() > 0:
                srt[f"{'LMJ'[s]}{y}"] = [int(nd[m].sum()), int(m.sum())]
    audit['nondecreasing'] = {'expected_share': 5005 / 1e6, 'total': [int(nd.sum()), len(nd)],
                              'years_with_any(count,n)': srt}
    audit['streams'] = {('LMJ'[s]): {'n': int((stream == s).sum()), 'first': str(dates[stream == s][0]),
                                     'last': str(dates[stream == s][-1]), 'holdout_n': int((hold & (stream == s)).sum()),
                                     'holdout_from': str(dates[hold & (stream == s)][0])} for s in range(3)}
    audit['pooled_n'] = len(recs)
    audit['epoch_n'] = {EPOCHS[e][0]: int((ep == e).sum()) for e in range(len(EPOCHS))}
    return X, dates, stream, hold, ep, audit


# ---------------------------------------------------------------- helpers
def counts(X):
    return np.stack([np.bincount(X[:, p], minlength=10) for p in range(6)])          # (6,10)


def chi2_unif(C):
    n = C.sum(-1, keepdims=True)
    e = n / 10.0
    return ((C - e) ** 2 / e).sum(-1)                                                  # (...,6)


def mc_counts(rng, n, size):
    return rng.multinomial(n, P10, size=size).astype(float)                           # (*size,10)


def t2_stat(CA, CB):
    zA = CA - CA.sum(-1, keepdims=True) / 10.0
    zB = CB - CB.sum(-1, keepdims=True) / 10.0
    uA = zA / np.maximum(np.linalg.norm(zA, axis=-1, keepdims=True), 1e-12)
    uB = zB / np.maximum(np.linalg.norm(zB, axis=-1, keepdims=True), 1e-12)
    R = np.einsum('...pd,...qd->...pq', uA, uB)
    diag = np.trace(R, axis1=-2, axis2=-1) / 6.0
    off = (R.sum(axis=(-2, -1)) - 6 * diag) / 30.0
    return diag - off, diag, R


def mc_t1(rng, n, B=B_MC, batch=20_000):
    T, per = [], []
    for s in range(0, B, batch):
        C = mc_counts(rng, n, (min(batch, B - s), 6))
        c = chi2_unif(C)
        per.append(c)
        T.append(c.sum(-1))
    return np.concatenate(T), np.concatenate(per)


def test_t1(rng, X, B=B_MC):
    C = counts(X).astype(float)
    n = len(X)
    chi = chi2_unif(C)
    T = float(chi.sum())
    nullT, nullper = mc_t1(rng, n, B)
    f = C / n
    return {'n': n, 'T1': T, 'df': 54, 'p_mc': pval(nullT, T),
            'chi2_per_position': [round(float(x), 3) for x in chi],
            'p_per_position_mc': [pval(nullper[:, p], chi[p]) for p in range(6)],
            'max_chi2': float(chi.max()), 'p_max_chi2_mc': pval(nullper.max(1), chi.max()),
            'effect_(T1-54)/n': (T - 54) / n,
            'max_abs_dev_pp': float(np.abs(f - 0.1).max() * 100),
            'best_digit_share_per_position': [round(float(x), 4) for x in f.max(1)],
            'best_digit_per_position': [int(x) for x in f.argmax(1)],
            'freq_pct': np.round(f * 100, 2).tolist()}


def mc_t2(rng, nA, nB, B=B_MC, batch=20_000):
    T, Dg = [], []
    for s in range(0, B, batch):
        b = min(batch, B - s)
        t, d, _ = t2_stat(mc_counts(rng, nA, (b, 6)), mc_counts(rng, nB, (b, 6)))
        T.append(t); Dg.append(d)
    return np.concatenate(T), np.concatenate(Dg)


def test_t2(rng, XA, XB, B=B_MC, label_perm=False):
    CA, CB = counts(XA).astype(float), counts(XB).astype(float)
    t, d, R = t2_stat(CA, CB)
    nullT, nullD = mc_t2(rng, len(XA), len(XB), B)
    out = {'nA': len(XA), 'nB': len(XB), 'T2': float(t), 'mean_r_within': float(d),
           'mean_r_across': float((R.sum() - 6 * d) / 30), 'p_mc': pval(nullT, t),
           'p_mc_mean_r_within': pval(nullD, d), 'r_within_per_drum': np.round(np.diag(R), 3).tolist()}
    if label_perm:
        import itertools
        tot = R.sum()
        vals = []
        for perm in itertools.permutations(range(6)):
            dg = np.mean([R[p, perm[p]] for p in range(6)])
            vals.append(dg - (tot - 6 * dg) / 30)
        out['p_label_perm_720'] = float(np.mean(np.array(vals) >= t - 1e-12))
    return out


def homog(X, lab, K):
    idx = lab[:, None] * 10 + X + (np.arange(6) * K * 10)[None, :]
    C = np.bincount(idx.ravel(), minlength=6 * K * 10).reshape(6, K, 10).astype(float)
    N = len(lab)
    E = C.sum(2, keepdims=True) * C.sum(1, keepdims=True) / N
    chi = ((C - E) ** 2 / E).sum((1, 2))
    return chi, C


def test_homog(rng, X, lab, K, B=B_PERM):
    chi, C = homog(X, lab, K)
    T = float(chi.sum())
    null = np.empty(B)
    for b in range(B):
        null[b] = homog(X, rng.permutation(lab), K)[0].sum()
    N = len(lab)
    f = C / C.sum(2, keepdims=True)
    maxd = 0.0
    for i in range(K):
        for j in range(i + 1, K):
            maxd = max(maxd, float(np.abs(f[:, i] - f[:, j]).max()))
    return {'N': N, 'rows_n': C[0].sum(1).astype(int).tolist(), 'T': T, 'df': 6 * (K - 1) * 9,
            'p_perm': pval(null, T), 'chi2_per_position': np.round(chi, 3).tolist(),
            'cramers_V_per_position': np.round(np.sqrt(chi / (N * min(K - 1, 9))), 4).tolist(),
            'max_abs_diff_pp_between_epochs': maxd * 100}


PAIRS5 = [(p, p + 1) for p in range(5)]
PAIRS15 = [(a, b) for a in range(6) for b in range(a + 1, 6)]


def indep_chi(X, pairs, E):
    out = []
    for (a, b) in pairs:
        O = np.bincount(X[:, a] * 10 + X[:, b], minlength=100)
        out.append(float(((O - E[(a, b)]) ** 2 / E[(a, b)]).sum()))
    return np.array(out)


def test_t4(rng, X, B=B_PERM, extras=True):
    n = len(X)
    m = [np.bincount(X[:, p], minlength=10).astype(float) for p in range(6)]
    E = {(a, b): np.outer(m[a], m[b]).ravel() / n for (a, b) in PAIRS15}
    pairs = PAIRS15 if extras else PAIRS5

    def eqs(Y):
        d = (Y[:, 1:] - Y[:, :-1]) % 10
        return float(np.mean(d == 0)), float(np.mean((d == 1) | (d == 9)))

    obs = indep_chi(X, pairs, E)
    o5, o15 = obs[:5].sum(), obs.sum()
    oeq, opm = eqs(X)
    n5, n15, neq, npm = np.empty(B), np.empty(B), np.empty(B), np.empty(B)
    for b in range(B):
        Y = rng.permuted(X, axis=0)
        c = indep_chi(Y, pairs, E)
        n5[b], n15[b] = c[:5].sum(), c.sum()
        neq[b], npm[b] = eqs(Y)
    out = {'n': n, 'T4': float(o5), 'df': 5 * 81, 'p_perm': pval(n5, o5),
           'chi2_neighbour_pairs': np.round(obs[:5], 2).tolist(),
           'effect_(T4-405)/n': (o5 - 405) / n,
           'cramers_V_neighbour': np.round(np.sqrt(obs[:5] / (n * 9)), 4).tolist()}
    if extras:
        out.update({'T_all15': float(o15), 'p_perm_all15': pval(n15, o15),
                    'same_digit_neighbour_rate': oeq, 'same_digit_perm_mean': float(neq.mean()),
                    'p_same_digit_two_sided': pval(np.abs(neq - neq.mean()), abs(oeq - neq.mean())),
                    'pm1_neighbour_rate': opm, 'pm1_perm_mean': float(npm.mean()),
                    'p_pm1_two_sided': pval(np.abs(npm - npm.mean()), abs(opm - npm.mean()))})
    return out


def binom_sf(k, n, p):
    if k <= 0:
        return 1.0
    lp, lq = math.log(p), math.log1p(-p)
    logs = [math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq for i in range(k, n + 1)]
    mx = max(logs)
    return min(1.0, math.exp(mx) * sum(math.exp(v - mx) for v in logs))


def walk_forward(rng, X, dates, eval_mask, epoch_start=None):
    """Predict each evaluated draw with per-position argmax of digit counts over draws with strictly earlier date.
    epoch_start: None (all past) or a function date -> start date of the current epoch."""
    n = len(X)
    onehot = np.zeros((n, 6, 10))
    onehot[np.arange(n)[:, None], np.arange(6)[None, :], X] = 1
    cum = np.concatenate([np.zeros((1, 6, 10)), np.cumsum(onehot, 0)])               # cum[i] = counts of rows < i
    first_idx = {}
    for i, d in enumerate(dates):
        first_idx.setdefault(d, i)
    idx = np.where(eval_mask)[0]
    H = np.zeros((len(idx), 6), bool)
    for k, i in enumerate(idx):
        hi = first_idx[dates[i]]
        C = cum[hi].copy()
        if epoch_start is not None:
            s = epoch_start(dates[i])
            lo = int(np.searchsorted(dates, s, side='left'))
            C = C - cum[min(lo, hi)]
        pred = C.argmax(1)                                                              # ties -> lowest digit
        H[k] = pred == X[i]
    N = len(idx)
    hits = int(H.sum())
    hr = H.mean(0)
    trail = {}
    for k in range(1, 7):
        at_least = H[:, 6 - k:].all(1)
        exact = at_least & (~H[:, 5 - k] if k < 6 else True)
        trail[f'last{k}'] = {'at_least_obs': int(at_least.sum()), 'at_least_exp': N * 10.0 ** -k,
                             'exact_obs': int(np.sum(exact)), 'exact_exp': N * (0.9 if k < 6 else 1.0) * 10.0 ** -k}
    for k in (1, 2):
        trail[f'last{k}']['p_one_sided_at_least'] = binom_sf(trail[f'last{k}']['at_least_obs'], N, 10.0 ** -k)
    # implied probabilities (independence across drums) with bootstrap CI over draws
    def implied(hrv):
        out = {'P6': float(np.prod(hrv))}
        for k in range(1, 6):
            out[f'P_exact_last{k}'] = float(np.prod(hrv[6 - k:]) * (1 - hrv[5 - k]))
        return out
    pt = implied(hr)
    Bb = 10_000
    bs = H[rng.integers(0, N, size=(Bb, N))].mean(1)                                    # (Bb,6)
    P6 = np.prod(bs, 1)
    res = {'N_eval': N, 'eval_from': str(dates[idx[0]]), 'eval_to': str(dates[idx[-1]]),
           'hit_rate_per_position': np.round(hr, 4).tolist(), 'hits': hits, 'trials': 6 * N,
           'hit_rate': hits / (6 * N), 'p_one_sided_vs_0.1': binom_sf(hits, 6 * N, 0.1),
           'trailing': trail,
           'implied_P6': pt['P6'], 'implied_P6_ratio_to_1e-6': pt['P6'] / 1e-6,
           'implied_P6_ratio_CI95': [float(np.quantile(P6, 0.025) / 1e-6), float(np.quantile(P6, 0.975) / 1e-6)]}
    for k in range(1, 6):
        base = 0.9 * 10.0 ** -k
        v = np.prod(bs[:, 6 - k:], 1) * (1 - bs[:, 5 - k])
        res[f'implied_P_exact_last{k}_ratio'] = pt[f'P_exact_last{k}'] / base
        res[f'implied_P_exact_last{k}_ratio_CI95'] = [float(np.quantile(v, 0.025) / base), float(np.quantile(v, 0.975) / base)]
    return res


def epoch_start_of(d):
    for name, a, b in EPOCHS:
        if a <= d < b:
            return a
    raise ValueError(d)


# ---------------------------------------------------------------- main
def main():
    t0 = time.time()
    X, dates, stream, hold, ep, audit = build()
    res = {'prereg': 'agents/H2_prereg.md @ 2026-12-03T08:45:15Z', 'audit': audit,
           'epochs': {n: [a, b] for n, a, b in EPOCHS}, 'B_mc': B_MC, 'B_perm': B_PERM}
    n = len(X)
    print('data', n, audit['streams'], audit['epoch_n'], flush=True)

    # ---------------- H1
    rng = np.random.default_rng(SEED0 + 1)
    h1 = test_t1(rng, X)
    h1['secondary_per_stream'] = {('LMJ'[s]): test_t1(rng, X[stream == s]) for s in range(3)}
    res['H1'] = h1
    print('H1', h1['T1'], h1['p_mc'], [h1['secondary_per_stream'][s]['p_mc'] for s in 'LMJ'], flush=True)

    # ---------------- H2
    rng = np.random.default_rng(SEED0 + 2)
    half = n // 2
    h2 = test_t2(rng, X[:half], X[half:], label_perm=True)
    h2['split_date'] = str(dates[half])
    mj_start = min(dates[stream > 0])
    mL = (stream == 0) & (dates >= mj_start)
    h2['secondary_cross_stream_L_vs_MJ'] = test_t2(rng, X[mL], X[stream > 0], label_perm=True)
    h2['secondary_cross_stream_L_vs_MJ']['from'] = str(mj_start)
    # 4 blocks
    bl = np.array_split(np.arange(n), 4)
    Cb = [counts(X[b]).astype(float) for b in bl]
    obs = np.mean([t2_stat(Cb[i], Cb[j])[0] for i in range(4) for j in range(i + 1, 4)])
    null = np.zeros(B_MC)
    for s in range(0, B_MC, 20_000):
        b = min(20_000, B_MC - s)
        Cs = [mc_counts(rng, len(x), (b, 6)) for x in bl]
        null[s:s + b] = np.mean([t2_stat(Cs[i], Cs[j])[0] for i in range(4) for j in range(i + 1, 4)], axis=0)
    h2['secondary_4blocks'] = {'T': float(obs), 'p_mc': pval(null, obs), 'block_starts': [str(dates[b[0]]) for b in bl]}
    res['H2'] = h2
    print('H2', h2['T2'], h2['p_mc'], h2['secondary_cross_stream_L_vs_MJ']['p_mc'], h2['secondary_4blocks']['p_mc'], flush=True)

    # ---------------- H3
    rng = np.random.default_rng(SEED0 + 3)
    main_ids = [i for i, (nm, _, _) in enumerate(EPOCHS) if nm in MAIN_EPOCHS]
    m = np.isin(ep, main_ids)
    lab = np.searchsorted(main_ids, ep[m])
    h3 = test_homog(rng, X[m], lab, 4)
    h3['epoch_rows'] = MAIN_EPOCHS
    sec = {}
    E = {nm: i for i, (nm, _, _) in enumerate(EPOCHS)}
    for name, a, b in (('2014_E1|E2', 'E1', 'E2'), ('2020_E2|E3', 'E2', 'E3'), ('Topaze_E3|E4', 'E3', 'E4')):
        mm = (ep == E[a]) | (ep == E[b])
        sec[name] = test_homog(rng, X[mm], (ep[mm] == E[b]).astype(int), 2)
    mm = ep >= E['E3']
    sec['Topaze_E3|TR+E4'] = test_homog(rng, X[mm], (ep[mm] >= E['TR']).astype(int), 2)
    mm = ((ep == E['E3']) | (ep == E['E4'])) & (stream == 0)
    sec['Topaze_E3|E4_stream_L'] = test_homog(rng, X[mm], (ep[mm] == E['E4']).astype(int), 2)
    h3['secondary'] = sec
    res['H3'] = h3
    print('H3', h3['T'], h3['p_perm'], {k: v['p_perm'] for k, v in sec.items()}, flush=True)

    # ---------------- H4
    rng = np.random.default_rng(SEED0 + 4)
    h4 = test_t4(rng, X)
    h4['secondary_per_stream'] = {('LMJ'[s]): test_t4(rng, X[stream == s], extras=False) for s in range(3)}
    res['H4'] = h4
    print('H4', h4['T4'], h4['p_perm'], h4['p_perm_all15'], h4['p_same_digit_two_sided'], flush=True)

    # ---------------- holdout & epoch checks (computed always; required only if primary p < 0.01)
    rng = np.random.default_rng(SEED0 + 5)
    Xd, Xh = X[~hold], X[hold]
    trig = {h: res[h].get('p_mc', res[h].get('p_perm')) < 0.01 for h in ('H1', 'H2', 'H3', 'H4')}
    ho = {'triggered_by_primary_p<0.01': trig, 'n_discovery': int((~hold).sum()), 'n_holdout': int(hold.sum())}
    ho['H1_T1_holdout'] = test_t1(rng, Xh)
    ho['H1_H2_persistence_discovery_vs_holdout'] = test_t2(rng, Xd, Xh, label_perm=True)
    mE3 = (~hold) & (ep == E['E3'])
    mH4 = hold & (ep == E['E4'])
    mm = mE3 | mH4
    ho['H3_E3discovery_vs_E4holdout'] = test_homog(rng, X[mm], mH4[mm].astype(int), 2)
    ho['H4_T4_holdout'] = test_t4(rng, Xh, extras=False)
    byep = {}
    for i, (nm, _, _) in enumerate(EPOCHS):
        me = ep == i
        if me.sum() < 50:
            continue
        Xe = X[me]
        h = len(Xe) // 2
        byep[nm] = {'n': int(me.sum()), 'T1': test_t1(rng, Xe, B=20_000),
                    'T2_halves': test_t2(rng, Xe[:h], Xe[h:], B=20_000),
                    'T4': test_t4(rng, Xe, B=2_000, extras=False)}
        byep[nm]['T1'].pop('freq_pct')
    ho['by_epoch'] = byep
    res['holdout_and_epochs'] = ho
    print('holdout', ho['H1_T1_holdout']['p_mc'], ho['H1_H2_persistence_discovery_vs_holdout']['p_mc'],
          ho['H3_E3discovery_vs_E4holdout']['p_perm'], ho['H4_T4_holdout']['p_perm'], flush=True)
    print('by epoch', {k: (v['T1']['p_mc'], v['T2_halves']['p_mc'], v['T4']['p_perm']) for k, v in byep.items()}, flush=True)

    # ---------------- walk-forward Joker number (descriptive)
    rng = np.random.default_rng(SEED0 + 10)
    wf = {'WF_all_holdout': walk_forward(rng, X, dates, hold),
          'WF_epoch_holdout': walk_forward(rng, X, dates, hold, epoch_start=epoch_start_of)}
    burn = np.zeros(n, bool); burn[500:] = True
    wf['WF_all_full_after_500'] = walk_forward(rng, X, dates, burn)
    # in-sample (optimistic) upper bound: product of best-digit shares on the full history vs its null
    f = counts(X) / n
    ins = float(np.prod(f.max(1)))
    C = mc_counts(rng, n, (20_000, 6)) / n
    null_ins = np.prod(C.max(-1), -1)
    wf['in_sample_best_digits_P6_ratio'] = ins / 1e-6
    wf['in_sample_best_digits_P6_ratio_null_mean'] = float(null_ins.mean() / 1e-6)
    wf['in_sample_best_digits_P6_p_mc'] = pval(null_ins, ins)
    wf['in_sample_best_number'] = ''.join(str(int(x)) for x in f.argmax(1))
    res['walk_forward'] = wf
    for k, v in wf.items():
        if isinstance(v, dict):
            print(k, v['N_eval'], round(v['hit_rate'], 4), v['p_one_sided_vs_0.1'], round(v['implied_P6_ratio_to_1e-6'], 3),
                  v['implied_P6_ratio_CI95'], {t: (x['at_least_obs'], round(x['at_least_exp'], 2)) for t, x in v['trailing'].items()}, flush=True)
    print('in-sample', wf['in_sample_best_number'], wf['in_sample_best_digits_P6_ratio'], wf['in_sample_best_digits_P6_ratio_null_mean'], wf['in_sample_best_digits_P6_p_mc'])
    prim = {'H1_per_drum_bias_T1': res['H1']['p_mc'], 'H2_persistence_T2': res['H2']['p_mc'],
            'H3_epochs_T3': res['H3']['p_perm'], 'H4_neighbour_dependence_T4': res['H4']['p_perm']}
    res['summary'] = {'primary_raw_p_for_Holm': prim, 'any_primary_p<0.01': any(v < 0.01 for v in prim.values()),
                      'holdout_p': {'H1_T1': ho['H1_T1_holdout']['p_mc'],
                                    'H1/H2_persistence_disc_vs_hold': ho['H1_H2_persistence_discovery_vs_holdout']['p_mc'],
                                    'H3_E3disc_vs_E4hold': ho['H3_E3discovery_vs_E4holdout']['p_perm'],
                                    'H4_T4': ho['H4_T4_holdout']['p_perm']},
                      'walk_forward_P6_ratio_holdout': {k: [wf[k]['implied_P6_ratio_to_1e-6']] + wf[k]['implied_P6_ratio_CI95']
                                                        for k in ('WF_all_holdout', 'WF_epoch_holdout', 'WF_all_full_after_500')}}
    res['runtime_s'] = round(time.time() - t0, 1)
    json.dump(res, open(OUT, 'w'), indent=1, ensure_ascii=False)
    print('saved', OUT, res['runtime_s'], 's')


if __name__ == '__main__':
    main()
