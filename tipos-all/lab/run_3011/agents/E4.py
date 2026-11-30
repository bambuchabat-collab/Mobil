"""E4 — signal processing / time series. Pre-registered in E4_prereg.md.
F1: IO-HMM (K=2 latent machine/ball-set states, weekday-driven transitions), MAP-EM.
F2: multivariate Bayesian online change-point detection (Adams & MacKay), common change of all propensities.
F3: multichannel SSA (lag-embedded dynamic factor model) recurrent forecast.
Run: python3 -I E4.py
"""
import sys, json, datetime
import numpy as np
sys.path.insert(0, '/home/user/Mobil/tipos-all/lab/run_3011')
from harness3 import evaluate, load

N, KD = 27, 6
P0 = KD / N
REGIME = '2024-10-01'


def to_x(past):
    X = np.zeros((len(past), N))
    for j, d in enumerate(past):
        for v in d['main']:
            X[j, v - 1] = 1.0
    return X


def to_e(past):
    """extra as 0..6 for regime draws, -1 otherwise (missing)."""
    return np.array([(d['pb'] - 1) if d['date'] >= REGIME else -1 for d in past], int)


def weekday_code(date):
    return 1 if datetime.date.fromisoformat(date).weekday() == 3 else 0  # 0 = Monday, 1 = Thursday


def top6(score):
    order = sorted(range(N), key=lambda i: (-score[i], i))
    return sorted(int(i) + 1 for i in order[:KD])


def argmax_extra(q):
    return int(min(range(7), key=lambda e: (-q[e], e))) + 1


# ---------------------------------------------------------------- F1: IO-HMM
K = 2
C_MAIN, C_EX = 30.0, 2.0
KAPPA = np.array([[10.0, 1.0], [1.0, 10.0]])
PI0 = np.array([0.5, 0.5])


def hmm_mstep(X, E, D, g, xi):
    gs = g.sum(0)
    p = (g.T @ X + C_MAIN * P0) / (gs[:, None] + C_MAIN)
    q = np.zeros((K, 7))
    m = E >= 0
    for e in range(7):
        q[:, e] = g[m & (E == e)].sum(0)
    q = (q + C_EX) / (q.sum(1, keepdims=True) + 7 * C_EX)
    A = np.zeros((2, K, K))
    for d in (0, 1):
        sel = (D[1:] == d)
        cnt = xi[sel].sum(0) if sel.any() else np.zeros((K, K))
        A[d] = (cnt + KAPPA) / (cnt.sum(1, keepdims=True) + KAPPA.sum(1, keepdims=True))
    return p, q, A


def hmm_loglik_emis(X, E, p, q):
    ll = X @ np.log(p).T + (1 - X) @ np.log(1 - p).T  # (T, K)
    m = E >= 0
    ll[m] += np.log(q[:, E[m]]).T
    return ll


def hmm_estep(X, E, D, p, q, A):
    T = len(X)
    ll = hmm_loglik_emis(X, E, p, q)
    off = ll.max(1, keepdims=True)
    B = np.exp(ll - off)
    alpha = np.zeros((T, K)); c = np.zeros(T)
    a = PI0 * B[0]; c[0] = a.sum(); alpha[0] = a / c[0]
    for j in range(1, T):
        a = (alpha[j - 1] @ A[D[j]]) * B[j]; c[j] = a.sum(); alpha[j] = a / c[j]
    beta = np.ones((T, K))
    for j in range(T - 2, -1, -1):
        b = A[D[j + 1]] @ (B[j + 1] * beta[j + 1]); beta[j] = b / c[j + 1]
    g = alpha * beta; g /= g.sum(1, keepdims=True)
    xi = np.zeros((max(T - 1, 0), K, K))
    for j in range(1, T):
        z = alpha[j - 1][:, None] * A[D[j]] * (B[j] * beta[j])[None, :]
        xi[j - 1] = z / z.sum()
    loglik = float(np.log(c).sum() + off.sum())
    return g, xi, alpha, loglik


def hmm_logprior(p, q, A):
    lp = (C_MAIN * P0 * np.log(p) + C_MAIN * (1 - P0) * np.log(1 - p)).sum()
    lp += (C_EX * np.log(q)).sum()
    lp += sum((KAPPA * np.log(A[d])).sum() for d in (0, 1))
    return float(lp)


def hmm_fit(X, E, D, restarts=5, iters=100, tol=1e-8):
    best = None
    for seed in range(restarts):
        rng = np.random.default_rng(seed)
        g = rng.dirichlet(np.ones(K), size=len(X))
        xi = np.array([np.outer(g[j - 1], g[j]) for j in range(1, len(X))]).reshape(-1, K, K)
        p, q, A = hmm_mstep(X, E, D, g, xi)
        prev = -np.inf
        for _ in range(iters):
            g, xi, alpha, ll = hmm_estep(X, E, D, p, q, A)
            lpost = ll + hmm_logprior(p, q, A)
            p, q, A = hmm_mstep(X, E, D, g, xi)
            if np.isfinite(prev) and abs(lpost - prev) < tol * abs(lpost):
                break
            prev = lpost
        g, xi, alpha, ll = hmm_estep(X, E, D, p, q, A)
        lpost = ll + hmm_logprior(p, q, A)
        if best is None or lpost > best['lpost']:
            best = dict(lpost=lpost, ll=ll, p=p, q=q, A=A, alpha=alpha, g=g, seed=seed)
    return best


def F1(past, date):
    X, E = to_x(past), to_e(past)
    D = np.array([weekday_code(d['date']) for d in past], int)
    fit = hmm_fit(X, E, D)
    pred = fit['alpha'][-1] @ fit['A'][weekday_code(date)]
    score = pred @ fit['p']
    qe = pred @ fit['q']
    return {'main': top6(score), 'extra': argmax_extra(qe)}


# ---------------------------------------------------------------- F2: BOCPD
H = 1.0 / 52
C_BO = 27.0
A_BO, B_BO = C_BO * P0, C_BO * (1 - P0)


def bocpd_runs(X, E):
    """Adams-MacKay recursion; returns run-length posterior w (len T+1) and cumulative sums."""
    T = len(X)
    Cx = np.vstack([np.zeros(N), np.cumsum(X, 0)])
    Eo = np.zeros((T, 7)); m = E >= 0; Eo[np.where(m)[0], E[m]] = 1.0
    Ce = np.vstack([np.zeros(7), np.cumsum(Eo, 0)])
    logw = np.array([0.0])  # before first draw: r = 0 with prob 1
    for j in range(T):
        r = np.arange(j + 1)  # run lengths currently possible: 0..j
        n = Cx[j] - Cx[j - r]  # counts of last r draws (rows), shape (j+1, 27)
        mm = r[:, None].astype(float)
        p1 = (A_BO + n) / (C_BO + mm)
        lp = (X[j] * np.log(p1) + (1 - X[j]) * np.log(1 - p1)).sum(1)
        if E[j] >= 0:
            ne = Ce[j] - Ce[j - r]
            lp = lp + np.log((1 + ne[:, E[j]]) / (7 + ne.sum(1)))
        base = logw + lp
        grow = base + np.log(1 - H)
        mx = base.max(); chg = mx + np.log(np.exp(base - mx).sum()) + np.log(H)
        logw = np.concatenate([[chg], grow])
        logw -= logw.max(); logw -= np.log(np.exp(logw).sum())
    return np.exp(logw), Cx, Ce


def F2(past, date):
    X, E = to_x(past), to_e(past)
    T = len(X)
    w, Cx, Ce = bocpd_runs(X, E)
    r = np.arange(T + 1)
    n = Cx[T] - Cx[T - r]
    score = w @ ((A_BO + n) / (C_BO + r[:, None]))
    ne = Ce[T] - Ce[T - r]
    qe = w @ ((1 + ne) / (7 + ne.sum(1, keepdims=True)))
    return {'main': top6(score), 'extra': argmax_extra(qe)}


# ---------------------------------------------------------------- F3: MSSA
R_SSA = 3


def mssa_forecast(Y, L, r):
    T, M = Y.shape
    Kk = T - L + 1
    Hs = [np.array([Y[k:k + Kk, i] for k in range(L)]) for i in range(M)]  # each L x Kk
    Z = np.hstack(Hs)
    vals, vecs = np.linalg.eigh(Z @ Z.T)
    U = vecs[:, np.argsort(vals)[::-1][:r]]
    piv = U[-1, :]; nu2 = float((piv ** 2).sum())
    Rv = (U[:-1, :] @ piv) / (1 - nu2) if nu2 < 1 - 1e-9 else np.zeros(L - 1)
    out = np.zeros(M)
    for i in range(M):
        P = U @ (U.T @ Hs[i])
        rec = np.zeros(T); cnt = np.zeros(T)
        for k in range(L):
            rec[k:k + Kk] += P[k]; cnt[k:k + Kk] += 1
        rec /= cnt
        out[i] = Rv @ rec[T - L + 1:]
    return out, nu2


def F3(past, date):
    X = to_x(past)
    T = len(X)
    xbar = X.mean(0)
    L = min(26, T // 3)
    yhat, _ = mssa_forecast(X - xbar, L, R_SSA)
    return {'main': top6(xbar + yhat), 'extra': None}


# ---------------------------------------------------------------- diagnostics
def recorded(f, d):
    hits = []
    for t in range(30, len(d)):
        out = f(d[:t], d[t]['date'])
        hits.append(len(set(out['main']) & set(d[t]['main'])))
    return np.array(hits)


def diag_weekday(d, B=20000, seed=2026):
    sub = [x for x in d if x['date'] >= '2026-04-01']
    X = to_x(sub)
    thu = np.array([weekday_code(x['date']) for x in sub], int)
    tot = X.sum(0); n = len(sub)

    def stat(lab):
        nt = lab.sum(); O = X[lab == 1].sum(0); Ex = nt * tot / n
        return float(((O - Ex) ** 2 / Ex).sum())
    s0 = stat(thu)
    rng = np.random.default_rng(seed)
    ge = sum(stat(rng.permutation(thu)) >= s0 for _ in range(B))
    return {'draws': n, 'thursdays': int(thu.sum()), 'stat': s0, 'perm_p': (1 + ge) / (1 + B)}


def py(o):
    if isinstance(o, dict): return {k: py(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [py(v) for v in o]
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    if isinstance(o, np.ndarray): return py(o.tolist())
    return o


DEFS = {
    'F1': "IO-HMM, K=2 latent machine/ball-set states; emissions: 27 independent Bernoulli p_ki (MAP Beta, 30 pseudo-draws at 6/27) + extra categorical q_k (Dirichlet 2, regime draws >=2024-10-01); transitions A^(Mon), A^(Thu) by weekday of the arriving draw, sticky Dirichlet prior diag 10/off 1; pi0=(.5,.5); MAP-EM, 5 restarts seeds 0..4 (Dirichlet(1,1) responsibilities), <=100 iters, tol 1e-8 rel.; best log-posterior. Forecast P(s_t)=alpha_{t-1} A^(weekday(date)); score_i=sum_l P(s_t=l) p_li, top 6; extra=argmax sum_l P(s_t=l) q_l(e).",
    'F2': "Multivariate BOCPD (Adams-MacKay), hazard 1/52, common change of all 27 propensities + extra; within segment Beta(6,21) per number, Dirichlet(1..1) extra (regime draws). score_i=sum_r w_r (6+n_i^(r))/(27+m^(r)), top 6; extra=argmax sum_r w_r (1+n_e^(r))/(7+m_e^(r)).",
    'F3': "MSSA (lag-embedded 27-channel dynamic factor model): centered indicators, window L=min(26,floor(t/3)), stacked Hankel trajectory, r=3 leading eigenvectors, diagonal-averaged reconstruction, LRF one-step forecast R=(1/(1-nu^2)) sum pi_j U_j^nabla; score_i = mean_i + forecast_i, top 6; extra None.",
}

if __name__ == '__main__':
    d = load()
    fs = {'F1': F1, 'F2': F2, 'F3': F3}
    res = []
    halves = {}
    for name, f in fs.items():
        r = evaluate(f, 'E4_' + name)
        r['formula'] = name
        r['definition'] = DEFS[name]
        h = recorded(f, d)
        assert int(h.sum()) == int(round(r['mean_hits'] * r['n']))
        halves[name] = {'first71_mean': float(h[:71].mean()), 'last71_mean': float(h[71:].mean())}
        r['halves'] = halves[name]
        res.append(r)
        print(name, json.dumps(py(r))[:400], flush=True)

    # predictions for 30.11.2026 (Monday) on all 172 draws
    pred = {name: f(d, '2026-11-30') for name, f in fs.items()}

    # descriptive full-data HMM
    X, E = to_x(d), to_e(d)
    D = np.array([weekday_code(x['date']) for x in d], int)
    fit = hmm_fit(X, E, D)
    g = fit['g']
    p1 = (X.sum(0) + C_MAIN * P0) / (len(X) + C_MAIN)
    ll1 = float((X @ np.log(p1) + (1 - X) @ np.log(1 - p1)).sum())
    me = E >= 0
    q1 = (np.bincount(E[me], minlength=7) + C_EX) / (me.sum() + 7 * C_EX)
    ll1 += float(np.log(q1[E[me]]).sum())  # same emission families as K=2 (main + extra), comparable
    hmm_desc = {'loglik_K2': fit['ll'], 'loglik_K1_bernoulli_MAP': ll1,
                'mean_state1_prob_Mon': float(g[D == 0, 0].mean()), 'mean_state1_prob_Thu': float(g[D == 1, 0].mean()),
                'A_Mon': fit['A'][0], 'A_Thu': fit['A'][1],
                'p_spread_between_states_maxabs': float(np.abs(fit['p'][0] - fit['p'][1]).max())}
    w, _, _ = bocpd_runs(X, E)
    bocpd_desc = {'MAP_run_length': int(np.argmax(w)), 'P_run_le_26': float(w[:27].sum()),
                  'mean_run_length': float((np.arange(len(w)) * w).sum())}
    out = {'id': 'E4', 'science': 'signal processing / time series (IO-HMM, BOCPD, MSSA/DFM)',
           'formulas': res,
           'prediction_30_11': {'main': pred['F1']['main'], 'extra': pred['F1']['extra'], 'formula': 'F1'},
           'other_predictions_30_11': {'F2': pred['F2'], 'F3': pred['F3']},
           'diagnostics': {'D1_weekday_homogeneity': diag_weekday(d), 'hmm_full_data': hmm_desc,
                           'bocpd_full_data': bocpd_desc}}
    out = py(out)
    json.dump(out, open('/home/user/Mobil/tipos-all/lab/run_3011/agents/E4.json', 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(out['prediction_30_11']), json.dumps(out['other_predictions_30_11']))
    print(json.dumps(out['diagnostics'], indent=1))
