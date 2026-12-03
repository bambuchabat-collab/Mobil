"""H3: ball-set fingerprints (LOTO set I vs set II, Loto 5 z 35). Plan: agents/H3_prereg.md.
Run: python3 -I agents/H3.py   (numpy only, fixed seeds)."""
import json, os, math, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
SEED = 20261203
NPERM = 10000
t0 = time.time()

def p_upper(null, obs):
    null = np.asarray(null)
    return float((1 + np.sum(null >= obs - 1e-12)) / (1 + len(null)))

def summ(null, obs):
    null = np.asarray(null)
    sd = float(null.std())
    return {'obs': float(obs), 'null_mean': float(null.mean()), 'null_sd': sd,
            'z': float((obs - null.mean()) / sd) if sd > 0 else None, 'p': p_upper(null, obs), 'n_null': int(len(null))}

def zrows(c):
    """centre + unit-normalise along last axis (so dot product = Pearson r)."""
    c = c - c.mean(-1, keepdims=True)
    n = np.linalg.norm(c, axis=-1, keepdims=True)
    n[n == 0] = 1
    return c / n

def onehot_groups(labels, ng):
    G = np.zeros((ng, len(labels)))
    ok = labels >= 0
    G[labels[ok], np.nonzero(ok)[0]] = 1
    return G

# ---------------------------------------------------------------- data
loto = json.load(open(os.path.join(DATA, 'Loto.json')))
T = len(loto)
dates = np.array([r['date'] for r in loto])
XI = np.zeros((T, 49)); XII = np.zeros((T, 49)); MI = np.zeros((T, 49)); MII = np.zeros((T, 49))
for t, r in enumerate(loto):
    d2 = r['draw2']
    XI[t, [x - 1 for x in r['main'] + [r['extra']]]] = 1
    XII[t, [x - 1 for x in d2['main2'] + [d2['extra2']]]] = 1
    MI[t, [x - 1 for x in r['main']]] = 1
    MII[t, [x - 1 for x in d2['main2']]] = 1
assert (XI.sum(1) == 7).all() and (XII.sum(1) == 7).all()
DIF = XI - XII

l5 = json.load(open(os.path.join(DATA, 'Loto5z35.json')))
T5 = len(l5)
dates5 = np.array([r['date'] for r in l5])
X5 = np.zeros((T5, 35))
for t, r in enumerate(l5):
    X5[t, [x - 1 for x in r['main']]] = 1
assert (X5.sum(1) == 5).all()

EPOCH_EDGES = ['2009-01-01', '2014-10-15', '2020-09-21', '2024-10-02']
WINDOW = ('2024-10-02', '2025-05-01')  # excluded transition window
EPOCH_NAMES = ['E0 ..2008', 'E1 2009..2014-10', 'E2 2014-10..2020-09', 'E3 2020-09..2024-10', 'E4 2025-05..']

def epoch_labels(dts):
    lab = np.searchsorted(np.array(EPOCH_EDGES), dts, side='right')  # 0..4 (4 = from 2024-10-02)
    lab = lab.astype(int)
    inwin = (dts >= WINDOW[0]) & (dts < WINDOW[1])
    lab[inwin] = -1
    return lab

out = {'agent': 'H3', 'topic': 'ball-set fingerprints', 'prereg': 'agents/H3_prereg.md', 'seed': SEED,
       'data': {'Loto': {'evenings': T, 'first': dates[0], 'last': dates[-1]},
                'Loto5z35': {'draws': T5, 'first': dates5[0], 'last': dates5[-1]}}}

# ================================================================ H1
rng = np.random.default_rng(SEED + 1)

def block_G(n, B):
    lab = np.zeros(n, int)
    for b, idx in enumerate(np.array_split(np.arange(n), B)):
        lab[idx] = b
    return onehot_groups(lab, B)

def delta_within_cross(cI, cII, adjacent_only=False):
    """cI, cII: (..., B, n). returns (Delta, W, C)."""
    zI, zII = zrows(cI), zrows(cII)
    RII = np.einsum('...bk,...ck->...bc', zI, zI)
    R22 = np.einsum('...bk,...ck->...bc', zII, zII)
    RX = np.einsum('...bk,...ck->...bc', zI, zII)
    B = cI.shape[-2]
    i, j = np.triu_indices(B, 1)
    if adjacent_only:
        m = (j - i) == 1; i, j = i[m], j[m]
    W = 0.5 * (RII[..., i, j] + R22[..., i, j]).mean(-1)
    C = 0.5 * (RX[..., i, j] + RX[..., j, i]).mean(-1)
    return W - C, W, C

G8, G2 = block_G(T, 8), block_G(T, 2)
obs8 = delta_within_cross(G8 @ XI, G8 @ XII)
obs2 = delta_within_cross(G2 @ XI, G2 @ XII)
obs8a = delta_within_cross(G8 @ XI, G8 @ XII, adjacent_only=True)
Qobs = float((DIF.sum(0) ** 2).sum())
null8, null2, null8a, nullQ = [], [], [], []
BATCH = 500
for _ in range(NPERM // BATCH):
    s = (rng.random((BATCH, T)) < 0.5).astype(float)  # 1 = swap labels I/II in that evening
    for G, store, adj in ((G8, null8, False), (G2, null2, False), (G8, null8a, True)):
        SD = (s[:, None, :] * G[None]) @ DIF  # (P,B,49)
        cI = (G @ XI)[None] - SD
        cII = (G @ XII)[None] + SD
        store.extend(delta_within_cross(cI, cII, adjacent_only=adj)[0].tolist())
    sign = 1 - 2 * s
    nullQ.extend(((sign @ DIF) ** 2).sum(1).tolist())
null8 = np.array(null8)
h1 = {'primary_Delta1_B8_allpairs': summ(null8, obs8[0]), 'W_within': float(obs8[1]), 'C_cross': float(obs8[2]),
      'secondary': {'Delta_splithalf_B2': {**summ(null2, obs2[0]), 'W': float(obs2[1]), 'C': float(obs2[2])},
                    'Delta_adjacent_B8': {**summ(null8a, obs8a[0]), 'W': float(obs8a[1]), 'C': float(obs8a[2])},
                    'Q_overall_I_vs_II_freq_difference': summ(nullQ, Qobs)}}
# W alone vs time shuffle (within-set persistence)
rngW = np.random.default_rng(SEED + 11)
Wnull = []
for _ in range(2000 // 250):
    perms = np.argsort(rngW.random((250, T)), 1)
    Gp = np.transpose(G8[:, perms], (1, 0, 2))
    Wnull.extend(delta_within_cross(Gp @ XI, Gp @ XII)[1].tolist())
h1['secondary']['W_within_vs_time_shuffle'] = summ(Wnull, obs8[1])

# positive control: planted set-specific weights, power at the real-data 1% critical value
crit = float(np.quantile(null8, 0.99))
rngP = np.random.default_rng(SEED + 12)
pc = {}
for sig in (0.03, 0.05):
    vals, incl_sd = [], []
    for rep in range(100):
        w = np.exp(sig * rngP.standard_normal((2, 49)))
        keysI = np.log(w[0]) + rngP.gumbel(size=(T, 49))
        keysII = np.log(w[1]) + rngP.gumbel(size=(T, 49))
        sI = np.zeros((T, 49)); sII = np.zeros((T, 49))
        np.put_along_axis(sI, np.argpartition(-keysI, 7, 1)[:, :7], 1, 1)
        np.put_along_axis(sII, np.argpartition(-keysII, 7, 1)[:, :7], 1, 1)
        vals.append(float(delta_within_cross(G8 @ sI, G8 @ sII)[0]))
    vals = np.array(vals)
    pc[f'weight_relSD_{sig}'] = {'mean_Delta1': float(vals.mean()), 'power_at_p<0.01': float((vals > crit).mean()), 'reps': 100}
h1['positive_control'] = {'crit_99': crit, **pc}

# conditional confirmations (prereg: only interpreted if primary p < 0.01; computed always, flagged)
ntr = int(math.floor(0.8 * T))
trI, trII = XI[:ntr].sum(0), XII[:ntr].sum(0)
def dhold(teI, teII):
    zt = zrows(np.stack([trI, trII]))
    ze = zrows(np.stack([teI, teII], -2))
    return 0.5 * (ze[..., 0, :] @ zt[0] + ze[..., 1, :] @ zt[1]) - 0.5 * (ze[..., 1, :] @ zt[0] + ze[..., 0, :] @ zt[1])
teI, teII, dte = XI[ntr:].sum(0), XII[ntr:].sum(0), DIF[ntr:]
dh_obs = float(dhold(teI, teII))
s = (rng.random((NPERM, T - ntr)) < 0.5).astype(float)
SDh = s @ dte
dh_null = dhold(teI[None] - SDh, teII[None] + SDh)
ep = epoch_labels(dates)
per_epoch = {}
for e in range(5):
    idx = np.nonzero(ep == e)[0]
    G = np.zeros((2, T)); h = np.array_split(idx, 2); G[0, h[0]] = 1; G[1, h[1]] = 1
    o = delta_within_cross(G @ XI, G @ XII)
    s2 = (np.random.default_rng(SEED + 100 + e).random((2000, T)) < 0.5).astype(float)
    SD = (s2[:, None, :] * G[None]) @ DIF
    nl = delta_within_cross((G @ XI)[None] - SD, (G @ XII)[None] + SD)[0]
    per_epoch[EPOCH_NAMES[e]] = {'evenings': int(len(idx)), **summ(nl, o[0])}
h1['conditional'] = {'triggered': h1['primary_Delta1_B8_allpairs']['p'] < 0.01,
                     'holdout_last20pct': {'test_evenings': int(T - ntr), 'from': dates[ntr], **summ(dh_null, dh_obs)},
                     'per_epoch_splithalf': per_epoch}
out['H1'] = h1
print('H1 done', round(time.time() - t0, 1), h1['primary_Delta1_B8_allpairs'])

# ================================================================ H2
rng = np.random.default_rng(SEED + 2)
keep = ep >= 0
Tk = int(keep.sum())
XIk, XIIk, DIFk, epk = XI[keep], XII[keep], DIF[keep], ep[keep]
glab = np.zeros(Tk, int)
for e in range(5):
    idx = np.nonzero(epk == e)[0]
    a, b = np.array_split(idx, 2)
    glab[a] = 2 * e; glab[b] = 2 * e + 1
G10 = onehot_groups(glab, 10)

def delta2_from_counts(c):
    """c: (..., 10, n) -> (Delta2 for this vector type, within per epoch (...,5), across per boundary (...,4))."""
    z = zrows(c)
    win = np.einsum('...ek,...ek->...e', z[..., 0::2, :], z[..., 1::2, :])          # r(e,a; e,b)
    acr = np.einsum('...ek,...ek->...e', z[..., 1:-1:2, :], z[..., 2::2, :])        # r(e,b; e+1,a)
    return win.mean(-1) - acr.mean(-1), win, acr

def h2_stats(cI, cII, cD):
    dI, wI, aI = delta2_from_counts(cI)
    dII, wII, aII = delta2_from_counts(cII)
    dD, wD, aD = delta2_from_counts(cD)
    D2 = 0.5 * (dI + dII)
    wm, am = 0.5 * (wI + wII), 0.5 * (aI + aII)
    per_b = 0.5 * (wm[..., :-1] + wm[..., 1:]) - am                                  # per boundary
    return D2, dD, per_b, wm, am

o = h2_stats(G10 @ XIk, G10 @ XIIk, G10 @ DIFk)
nD2, nDD, nPB = [], [], []
for _ in range(NPERM // BATCH):
    perms = np.argsort(rng.random((BATCH, Tk)), 1)
    Gp = np.transpose(G10[:, perms], (1, 0, 2))
    r_ = h2_stats(Gp @ XIk, Gp @ XIIk, Gp @ DIFk)
    nD2.extend(r_[0].tolist()); nDD.extend(r_[1].tolist()); nPB.append(r_[2])
nPB = np.concatenate(nPB)
# random-boundary null on the real time order
CI = np.vstack([np.zeros(49), np.cumsum(XIk, 0)]); CII = np.vstack([np.zeros(49), np.cumsum(XIIk, 0)])
def seg_counts(C, cuts):
    bounds = [0] + list(cuts) + [Tk]
    rows = []
    for a, b in zip(bounds[:-1], bounds[1:]):
        m = a + (b - a + 1) // 2  # same split as np.array_split into 2
        rows.append(C[m] - C[a]); rows.append(C[b] - C[m])
    return np.array(rows)
real_cuts = [int(np.searchsorted(epk, e)) for e in range(1, 5)]
assert np.allclose(seg_counts(CI, real_cuts), G10 @ XIk)
rb = []
MINLEN = 150
while len(rb) < NPERM:
    cuts = np.sort(rng.integers(MINLEN, Tk - MINLEN + 1, 4))
    if np.min(np.diff(np.concatenate([[0], cuts, [Tk]]))) < MINLEN:
        continue
    cI_, cII_ = seg_counts(CI, cuts), seg_counts(CII, cuts)
    rb.append(float(0.5 * (delta2_from_counts(cI_)[0] + delta2_from_counts(cII_)[0])))
h2 = {'epochs': {EPOCH_NAMES[e]: {'evenings': int((epk == e).sum()), 'first': str(dates[keep][epk == e][0]),
                                  'last': str(dates[keep][epk == e][-1])} for e in range(5)},
      'excluded_window_evenings': int((~keep).sum()),
      'primary_Delta2': summ(nD2, o[0]),
      'within_epoch_r_mean_of_sets': dict(zip(EPOCH_NAMES, map(float, o[3]))),
      'across_boundary_r_mean_of_sets': dict(zip(['2009', '2014-10', '2020-09', '2024/25'], map(float, o[4]))),
      'secondary': {'Delta2_random_boundaries_null': summ(rb, o[0]),
                    'Delta2_on_I_minus_II_difference': summ(nDD, o[1]),
                    'per_boundary': {nm: summ(nPB[:, k], o[2][k]) for k, nm in enumerate(['2009', '2014-10', '2020-09', '2024/25'])}}}
h2['conditional'] = {'triggered': h2['primary_Delta2']['p'] < 0.01,
                     'holdout_like_E4_vs_E3toE4': h2['secondary']['per_boundary']['2024/25']}
out['H2'] = h2
print('H2 done', round(time.time() - t0, 1), h2['primary_Delta2'])

# ================================================================ H3
rng = np.random.default_rng(SEED + 3)

def adj_stats(c):
    z = zrows(c)
    R = np.einsum('...bk,...ck->...bc', z, z)
    B = c.shape[-2]
    i, j = np.triu_indices(B, 1)
    adj = (j - i) == 1
    return R[..., i[adj], j[adj]].mean(-1), R[..., i[adj], j[adj]].mean(-1) - R[..., i[~adj], j[~adj]].mean(-1)

Gs = {B: block_G(T5, B) for B in (6, 11, 22)}
obs3 = {B: adj_stats(Gs[B] @ X5) for B in Gs}
n3 = {B: ([], []) for B in Gs}
X5i = X5.astype(np.int8)
def block_counts(Xp, B):
    starts = np.array([s[0] for s in np.array_split(np.arange(Xp.shape[-2]), B)])
    return np.add.reduceat(Xp, starts, axis=-2, dtype=np.int32).astype(float)
for _ in range(NPERM // BATCH):
    perms = np.argsort(rng.random((BATCH, T5)), 1)
    Xp = X5i[perms]  # (P,T5,35) int8
    for B in Gs:
        a, d = adj_stats(block_counts(Xp, B))
        n3[B][0].extend(a.tolist()); n3[B][1].extend(d.tolist())
# B=6 vs independent uniform draws (comparison with the old p = 0.72)
ind = []
sizes6 = [len(x) for x in np.array_split(np.arange(T5), 6)]
for _ in range(2000):
    c = np.zeros((6, 35))
    for b, n in enumerate(sizes6):
        sel = np.argpartition(rng.random((n, 35)), 5, 1)[:, :5]
        c[b] = np.bincount(sel.ravel(), minlength=35)
    ind.append(float(adj_stats(c)[0]))
# epoch version for Loto 5 z 35
ep5 = epoch_labels(dates5)
keep5 = ep5 >= 0
X5k, ep5k = X5[keep5], ep5[keep5]
g5 = np.zeros(len(X5k), int)
for e in range(5):
    a, b = np.array_split(np.nonzero(ep5k == e)[0], 2); g5[a] = 2 * e; g5[b] = 2 * e + 1
G5e = onehot_groups(g5, 10)
oe = delta2_from_counts(G5e @ X5k)
ne = []
for _ in range(NPERM // BATCH):
    perms = np.argsort(rng.random((BATCH, len(X5k))), 1)
    ne.extend(delta2_from_counts(np.transpose(G5e[:, perms], (1, 0, 2)) @ X5k)[0].tolist())
h3 = {'primary_S3_B11_adjacent_vs_time_shuffle': summ(n3[11][0], obs3[11][0]),
      'secondary': {'S3_B6': summ(n3[6][0], obs3[6][0]), 'S3_B22': summ(n3[22][0], obs3[22][0]),
                    'S3prime_B11_adjacent_minus_nonadjacent': summ(n3[11][1], obs3[11][1]),
                    'S3_B6_vs_independent_uniform_draws': summ(ind, obs3[6][0]),
                    'epoch_Delta_within_minus_across': {**summ(ne, oe[0]),
                                                        'within': dict(zip(EPOCH_NAMES, map(float, oe[1]))),
                                                        'across': dict(zip(['2009', '2014-10', '2020-09', '2024/25'], map(float, oe[2])))}}}
# conditional: holdout persistence + per-epoch S3 (computed always, flagged)
n5tr = int(math.floor(0.8 * T5)); L = T5 - n5tr
prev = X5[n5tr - L:n5tr].sum(0); zprev = zrows(prev)
ho = float(zrows(X5[n5tr:].sum(0)) @ zprev)
hn = []
for _ in range(2000):
    sel = np.argpartition(rng.random((L, 35)), 5, 1)[:, :5]
    hn.append(float(zrows(np.bincount(sel.ravel(), minlength=35).astype(float)) @ zprev))
pe = {}
for e in range(5):
    idx = np.nonzero(ep5 == e)[0]
    G = block_G(len(idx), 4); a0 = adj_stats(G @ X5[idx])[0]
    nl = []
    r_ = np.random.default_rng(SEED + 300 + e)
    for _ in range(2000 // 250):
        perms = np.argsort(r_.random((250, len(idx))), 1)
        nl.extend(adj_stats(block_counts(X5i[idx][perms], 4))[0].tolist())
    pe[EPOCH_NAMES[e]] = {'draws': int(len(idx)), **summ(nl, a0)}
h3['conditional'] = {'triggered': h3['primary_S3_B11_adjacent_vs_time_shuffle']['p'] < 0.01,
                     'holdout_r_last20_vs_prev20': {'draws': L, 'from': dates5[n5tr], **summ(hn, ho)},
                     'per_epoch_S3_B4': pe}
out['H3'] = h3
print('H3 done', round(time.time() - t0, 1), h3['primary_S3_B11_adjacent_vs_time_shuffle'])

# ================================================================ H4
def hyper_pmf(N, k, n):
    return np.array([math.comb(k, x) * math.comb(N - k, n - x) / math.comb(N, n) for x in range(min(k, n) + 1)])

def sum_tail(pmf, m, obs):
    dist = np.array([1.0])
    for _ in range(m):
        dist = np.convolve(dist, pmf)
    return float(dist[int(obs):].sum()), float(dist[:int(obs) + 1].sum())

def walk_forward(Xa, Xb, Ma, Mb, K, start, npick, rngj):
    """same-set and cross-set top-npick picks; returns hits arrays."""
    Ca = np.vstack([np.zeros(Xa.shape[1]), np.cumsum(Xa, 0)]); Cb = np.vstack([np.zeros(Xb.shape[1]), np.cumsum(Xb, 0)])
    ts = np.arange(start, len(Xa)); lo = np.maximum(0, ts - K)
    fa, fb = Ca[ts] - Ca[lo], Cb[ts] - Cb[lo]
    ja, jb = rngj.random(fa.shape) * 1e-3, rngj.random(fb.shape) * 1e-3
    pa = np.argpartition(-(fa + ja), npick, 1)[:, :npick]; pb = np.argpartition(-(fb + jb), npick, 1)[:, :npick]
    same = np.take_along_axis(Ma[ts], pa, 1).sum(1) + np.take_along_axis(Mb[ts], pb, 1).sum(1)
    cross = np.take_along_axis(Ma[ts], pb, 1).sum(1) + np.take_along_axis(Mb[ts], pa, 1).sum(1)
    return same, cross

K = 300
start = int(math.floor(0.8 * T))
pmf6 = hyper_pmf(49, 6, 6)
h4 = {'K': K, 'holdout_from': dates[start], 'holdout_evenings': T - start, 'predictions': 2 * (T - start),
      'expected_hits_per_prediction': 36 / 49}
same, cross = walk_forward(XI, XII, MI, MII, K, start, 6, np.random.default_rng(SEED + 4))
H = int(same.sum()); m = 2 * (T - start)
pt, plo = sum_tail(pmf6, m, H)
h4['primary_same_set_hits'] = {'H': H, 'expected': m * 36 / 49, 'hits_per_prediction': H / m,
                               'excess_pct': 100 * (H / (m * 36 / 49) - 1), 'p_exact_upper': pt, 'p_exact_lower': plo}
# same - cross with label-swap null
dobs = int(same.sum() - cross.sum())
rngS = np.random.default_rng(SEED + 41)
dn = []
for _ in range(2000):
    s = rngS.random(T) < 0.5
    A, Bx = np.where(s[:, None], XII, XI), np.where(s[:, None], XI, XII)
    MA, MB = np.where(s[:, None], MII, MI), np.where(s[:, None], MI, MII)
    sa, cr = walk_forward(A, Bx, MA, MB, K, start, 6, np.random.default_rng(SEED + 4))
    dn.append(float(sa.sum() - cr.sum()))
h4['secondary'] = {'same_minus_cross_hits': {**summ(dn, dobs), 'cross_hits': int(cross.sum())}}
for KK in (100, 1000):
    sa, _ = walk_forward(XI, XII, MI, MII, KK, start, 6, np.random.default_rng(SEED + 4))
    p_, _ = sum_tail(pmf6, m, int(sa.sum()))
    h4['secondary'][f'K{KK}_same_set_hits'] = {'H': int(sa.sum()), 'hits_per_prediction': float(sa.sum() / m), 'p_exact_upper': p_}
# Loto 5 z 35 analog (single set: same = own frequencies)
s5 = int(math.floor(0.8 * T5))
C5 = np.vstack([np.zeros(35), np.cumsum(X5, 0)])
ts = np.arange(s5, T5); f5 = C5[ts] - C5[np.maximum(0, ts - K)]
pk = np.argpartition(-(f5 + np.random.default_rng(SEED + 45).random(f5.shape) * 1e-3), 5, 1)[:, :5]
hit5 = np.take_along_axis(X5[ts], pk, 1).sum(1)
p5, _ = sum_tail(hyper_pmf(35, 5, 5), len(ts), int(hit5.sum()))
h4['secondary']['Loto5z35_K300_top5'] = {'draws': len(ts), 'from': dates5[s5], 'H': int(hit5.sum()),
                                         'expected': len(ts) * 25 / 35, 'hits_per_draw': float(hit5.mean()),
                                         'p_exact_upper': p5}
out['H4'] = h4
print('H4 done', round(time.time() - t0, 1), h4['primary_same_set_hits'])

out['raw_p_primary'] = {'H1_Delta1': out['H1']['primary_Delta1_B8_allpairs']['p'],
                        'H2_Delta2': out['H2']['primary_Delta2']['p'],
                        'H3_S3': out['H3']['primary_S3_B11_adjacent_vs_time_shuffle']['p'],
                        'H4_hits': out['H4']['primary_same_set_hits']['p_exact_upper']}
out['runtime_s'] = round(time.time() - t0, 1)
json.dump(out, open(os.path.join(HERE, 'H3.json'), 'w'), ensure_ascii=False, indent=1,
          default=lambda x: x.item() if hasattr(x, 'item') else str(x))
print(json.dumps(out['raw_p_primary']))
