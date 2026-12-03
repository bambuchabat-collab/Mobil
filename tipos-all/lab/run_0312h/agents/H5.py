"""H5: nonlinear / multivariate serial dependence in TIPOS draws.
Plan: agents/H5_prereg.md.  Run:  python3 -I H5.py H1|H2|H3|H4  (parallel), then  python3 -I H5.py merge
Null: random time-shuffle of whole draws (Loto I and II share one permutation).
"""
import json, math, os, sys, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
SEED0 = 20261203
B_FULL, B_SEG = 1999, 999
LAGS = (1, 2, 3, 4, 5)
ORDER_START = '2003-01-01'           # 1999-2002 orders of Loto I/II/5z35 are sorted records
TIPOS = ['Loto1', 'Loto2', 'Loto5z35', 'Euromiliony', 'ExtraVyplata', 'VsetkoAleboNic']
CONTROL = 'Eurojackpot'
ALL = TIPOS + [CONTROL]
FMT = {'Loto1': 49, 'Loto2': 49, 'Loto5z35': 35, 'Euromiliony': 33, 'ExtraVyplata': 27,
       'VsetkoAleboNic': 22, 'Eurojackpot': 50}
PERM_IDX = {'Loto1': 0, 'Loto2': 0, 'Loto5z35': 2, 'Euromiliony': 3, 'ExtraVyplata': 4,
            'VsetkoAleboNic': 5, 'Eurojackpot': 6}   # Loto II reuses Loto I permutations
HYP_NUM = {'H1': 1, 'H2': 2, 'H3': 3, 'H4': 4}
SEG_NUM = {'full': 0, 'first80': 1, 'last20': 2}


def load():
    out = {}
    for g in ('Loto', 'Loto5z35', 'Euromiliony', 'ExtraVyplata', 'VsetkoAleboNic', 'Eurojackpot'):
        d = json.load(open(os.path.join(DATA, g + '.json')))
        cut = d[int(math.floor(0.8 * len(d)))]['date']          # holdout boundary (full history)
        if g == 'Loto':
            for name, get in (('Loto1', lambda r: r['order']), ('Loto2', lambda r: r['draw2']['order2'])):
                out[name] = dict(dates=[r['date'] for r in d], orders=[list(get(r)) for r in d], cut=cut)
        else:
            out[g] = dict(dates=[r['date'] for r in d], orders=[list(r['order']) for r in d], cut=cut)
    for s, v in out.items():
        v['N'] = FMT[s]; v['m'] = len(v['orders'][0])
        assert all(len(o) == v['m'] and len(set(o)) == v['m'] and 1 <= min(o) and max(o) <= v['N'] for o in v['orders'])
    return out


def select(v, hyp, seg):
    """indices of draws used for hypothesis hyp and segment seg."""
    dates = v['dates']
    idx = np.arange(len(dates))
    if hyp != 'H1':
        idx = idx[np.array([dt >= ORDER_START for dt in dates])]
    if seg == 'first80':
        idx = idx[np.array([dates[i] < v['cut'] for i in idx])]
    elif seg == 'last20':
        idx = idx[np.array([dates[i] >= v['cut'] for i in idx])]
    return idx


def indicators(orders, N):
    X = np.zeros((len(orders), N))
    for t, o in enumerate(orders):
        X[t, np.array(o) - 1] = 1.0
    return X


def posmat(orders, N):
    P = np.zeros((len(orders), N), dtype=np.int64)
    for t, o in enumerate(orders):
        P[t, np.array(o) - 1] = np.arange(1, len(o) + 1)
    return P


# ---------------- H1 / H2: lagged dCov / HSIC with the V-statistic identity ----------------
class LagDep:
    """M: symmetric n x n matrix (distances for dCov, kernel for HSIC).
    For a permutation pi, the series is x_{pi(0)},...,x_{pi(n-1)}; for lag k
    A = Mp[k:,k:], B = Mp[:-k,:-k];  V2(A,B) = S1 + gA gB / p^4 - 2 <rA,rB>/p^3."""

    def __init__(self, M):
        self.M = M; self.row = M.sum(1); self.sqrow = (M * M).sum(1)

    def stats(self, pi):
        Mp = self.M.take(pi, 0).take(pi, 1)
        row, sqrow = self.row[pi], self.sqrow[pi]
        n = len(pi); res = []
        for k in LAGS:
            p = n - k
            rA = row[k:] - Mp[k:, :k].sum(1); rB = row[:p] - Mp[:p, p:].sum(1)
            qA = (sqrow[k:] - (Mp[k:, :k] ** 2).sum(1)).sum(); qB = (sqrow[:p] - (Mp[:p, p:] ** 2).sum(1)).sum()
            gA, gB = rA.sum(), rB.sum()
            cross = np.einsum('ij,ij->', Mp[k:, k:], Mp[:p, :p])
            vab = cross / p**2 + gA * gB / p**4 - 2 * rA.dot(rB) / p**3
            vaa = qA / p**2 + gA**2 / p**4 - 2 * rA.dot(rA) / p**3
            vbb = qB / p**2 + gB**2 / p**4 - 2 * rB.dot(rB) / p**3
            res.append(vab / math.sqrt(vaa * vbb) if vaa > 0 and vbb > 0 else 0.0)
        return np.array(res)


def h1_matrix(orders, N):
    X = indicators(orders, N); m = X[0].sum()
    O = X @ X.T
    return np.sqrt(np.maximum(2.0 * (m - O), 0.0))


def h2_matrix(orders, N):
    m = len(orders[0]); Z = np.zeros((len(orders), N))
    for t, o in enumerate(orders):
        Z[t, np.array(o) - 1] = (m - np.arange(m)) / m
    G = Z @ Z.T; d = np.diag(G)
    D2 = np.maximum(d[:, None] + d[None, :] - 2 * G, 0.0)
    iu = np.triu_indices(len(orders), 1)
    sig2 = np.median(D2[iu])
    return np.exp(-D2 / (2 * sig2))


# ---------------- H3: permutation entropy ----------------
def kendall_within(o):
    o = np.asarray(o); m = len(o)
    i, j = np.triu_indices(m, 1)
    return np.sign(o[j] - o[i]).sum() / (m * (m - 1) / 2)


PE_COMP = [(3, d) for d in LAGS] + [(4, 1)]


def pe_deficit(x, m, d):
    L = len(x) - (m - 1) * d
    W = np.stack([x[i * d: i * d + L] for i in range(m)], 1)
    a = np.argsort(W, axis=1, kind='stable')
    code = (a * (m ** np.arange(m))).sum(1)
    c = np.bincount(code); c = c[c > 0] / L
    return math.log(math.factorial(m)) + (c * np.log(c)).sum()


class PE:
    def __init__(self, orders):
        self.b1 = np.array([o[0] for o in orders], float)
        self.tau = np.array([kendall_within(o) for o in orders])

    def stats(self, pi):
        out = []
        for x in (self.b1[pi], self.tau[pi]):
            out += [pe_deficit(x, m, d) for (m, d) in PE_COMP]
        return np.array(out)


# ---------------- H4: copula CvM, position in t vs order in t-k ----------------
class Cop:
    def __init__(self, orders, N):
        self.P = posmat(orders, N); self.m = len(orders[0])

    def table(self, Pp, k):
        m = self.m; U = Pp[k:]; V = Pp[:-k]; mask = U > 0
        u = U[mask]; v = V[mask].copy(); v[v == 0] = m + 1
        return np.bincount((u - 1) * (m + 1) + (v - 1), minlength=m * (m + 1)).reshape(m, m + 1)

    @staticmethod
    def cvm(h):
        n = h.sum(); f = h / n
        H = f.cumsum(0).cumsum(1); F = f.sum(1).cumsum(); G = f.sum(0).cumsum()
        return n * (((H - F[:, None] * G[None, :]) ** 2) * f).sum()

    def stats(self, pi):
        Pp = self.P[pi]
        return np.array([self.cvm(self.table(Pp, k)) for k in LAGS])

    def describe(self, k=1):
        h = self.table(self.P, k); m = self.m
        rep = h[:, :m]; non = h[:, m]
        pos = np.arange(1, m + 1)
        mean_rep = (rep.sum(1) * pos).sum() / max(rep.sum(), 1)
        mean_non = (non * pos).sum() / max(non.sum(), 1)
        # Kendall tau-b on the repeat table
        C = D = 0.0
        for a in range(m):
            for b in range(m):
                C += rep[a, b] * rep[a + 1:, b + 1:].sum(); D += rep[a, b] * rep[a + 1:, :b].sum()
        nr = rep.sum(); n0 = nr * (nr - 1) / 2
        tx = (rep.sum(1) * (rep.sum(1) - 1) / 2).sum(); ty = (rep.sum(0) * (rep.sum(0) - 1) / 2).sum()
        tau = (C - D) / math.sqrt((n0 - tx) * (n0 - ty)) if (n0 - tx) > 0 and (n0 - ty) > 0 else float('nan')
        return dict(lag=k, n_repeat_pairs=int(nr), mean_pos_repeat=mean_rep, mean_pos_nonrepeat=mean_non,
                    expected_mean_pos=(m + 1) / 2, kendall_tau_repeat_positions=tau)


# ---------------- driver ----------------
def build(hyp, orders, N):
    if hyp == 'H1': return LagDep(h1_matrix(orders, N))
    if hyp == 'H2': return LagDep(h2_matrix(orders, N))
    if hyp == 'H3': return PE(orders)
    return Cop(orders, N)


def run_series(hyp, obj, n, seed, B):
    rng = np.random.default_rng(seed)
    perms = [rng.permutation(n) for _ in range(B)]
    obs = obj.stats(np.arange(n))
    null = np.array([obj.stats(p) for p in perms])
    if hyp in ('H1', 'H2'):
        S, Sn = obs.sum(), null.sum(1)
    else:  # sum of null-standardized components
        mu, sd = null.mean(0), null.std(0, ddof=1); sd[sd == 0] = 1
        S, Sn = ((obs - mu) / sd).sum(), ((null - mu) / sd).sum(1)
    p = (1 + (Sn >= S).sum()) / (B + 1)
    Z = (S - Sn.mean()) / Sn.std(ddof=1)
    return dict(n=int(n), B=B, seed=seed, S=float(S), S_null_mean=float(Sn.mean()), S_null_sd=float(Sn.std(ddof=1)),
                Z=float(Z), p=float(p), comp_obs=obs.tolist(), comp_null_mean=null.mean(0).tolist(),
                comp_null_sd=null.std(0, ddof=1).tolist(),
                comp_p=[float((1 + (null[:, c] >= obs[c]).sum()) / (B + 1)) for c in range(len(obs))]), Sn


def run_hyp(hyp):
    data = load(); res = {}; nulls = {}
    for seg in ('full', 'first80', 'last20'):
        B = B_FULL if seg == 'full' else B_SEG
        res[seg] = {}; nulls[seg] = {}
        for s in ALL:
            v = data[s]; idx = select(v, hyp, seg)
            orders = [v['orders'][i] for i in idx]
            t0 = time.time()
            obj = build(hyp, orders, v['N'])
            seed = SEED0 + 1000 * HYP_NUM[hyp] + 10 * PERM_IDX[s] + SEG_NUM[seg]
            r, Sn = run_series(hyp, obj, len(idx), seed, B)
            r['date_from'] = v['dates'][idx[0]]; r['date_to'] = v['dates'][idx[-1]]
            if hyp == 'H4':
                r['describe_lag1'] = obj.describe(1)
            res[seg][s] = r; nulls[seg][s] = Sn
            print(hyp, seg, s, 'n=%d S=%.5g Z=%.2f p=%.4f (%.0fs)' % (r['n'], r['S'], r['Z'], r['p'], time.time() - t0), flush=True)
        # pooled over the 6 TIPOS series (replicate b of each series)
        Zs = np.array([(nulls[seg][s] - res[seg][s]['S_null_mean']) / res[seg][s]['S_null_sd'] for s in TIPOS])
        T = sum(res[seg][s]['Z'] for s in TIPOS); Tn = Zs.sum(0)
        res[seg]['pooled_TIPOS'] = dict(T=float(T), p=float((1 + (Tn >= T).sum()) / (B + 1)),
                                        T_null_sd=float(Tn.std(ddof=1)))
        print(hyp, seg, 'POOLED T=%.2f p=%.4f' % (T, res[seg]['pooled_TIPOS']['p']), flush=True)
    json.dump(res, open(os.path.join(HERE, 'H5_part_%s.json' % hyp), 'w'), indent=1)


def merge():
    out = dict(agent='H5', topic='nonlinear / multivariate serial dependence', prereg='agents/H5_prereg.md',
               null='random time-shuffle of whole draws; Loto I/II share permutation', lags=list(LAGS),
               B_full=B_FULL, B_segments=B_SEG, hypotheses={})
    desc = dict(H1='ADCF: sum_k dCor^2(x_t, x_{t-k}) on 0/1 indicator vectors, k=1..5',
                H2='HSIC (Gaussian, median bandwidth) on order-weighted vectors, sum of normalized HSIC k=1..5',
                H3='Permutation-entropy deficit of first-ball and within-draw Kendall-tau series; (m=3,d=1..5),(m=4,d=1)',
                H4='Copula CvM: position of ball in t vs its position in t-k (m+1 if absent), k=1..5')
    for h in ('H1', 'H2', 'H3', 'H4'):
        part = json.load(open(os.path.join(HERE, 'H5_part_%s.json' % h)))
        out['hypotheses'][h] = dict(description=desc[h], primary_p_pooled_TIPOS_full=part['full']['pooled_TIPOS']['p'],
                                    results=part)
    extra = os.path.join(HERE, 'H5_followup.json')
    if os.path.exists(extra):
        out['followup'] = json.load(open(extra))
    json.dump(out, open(os.path.join(HERE, 'H5.json'), 'w'), indent=1)
    for h in ('H1', 'H2', 'H3', 'H4'):
        r = out['hypotheses'][h]['results']
        print(h, 'pooled p full/first80/last20 = %.4f / %.4f / %.4f' % tuple(r[s]['pooled_TIPOS']['p'] for s in ('full', 'first80', 'last20')),
              '| per series full p:', ' '.join('%s=%.3f' % (s, r['full'][s]['p']) for s in ALL))


if __name__ == '__main__':
    if sys.argv[1] == 'merge':
        merge()
    elif sys.argv[1] == 'selftest':
        rng = np.random.default_rng(1)
        X = rng.normal(size=(60, 3)); D = np.sqrt(((X[:, None] - X[None]) ** 2).sum(-1))
        obj = LagDep(D); pi = rng.permutation(60); got = obj.stats(pi)
        Xp = X[pi]
        def dc(a, b):
            A = np.sqrt(((a[:, None] - a[None]) ** 2).sum(-1)); Bm = np.sqrt(((b[:, None] - b[None]) ** 2).sum(-1))
            A = A - A.mean(0) - A.mean(1)[:, None] + A.mean(); Bm = Bm - Bm.mean(0) - Bm.mean(1)[:, None] + Bm.mean()
            return (A * Bm).mean() / math.sqrt((A * A).mean() * (Bm * Bm).mean())
        ref = [dc(Xp[k:], Xp[:-k]) for k in LAGS]
        print(np.max(np.abs(got - np.array(ref))))
    else:
        run_hyp(sys.argv[1])
