"""E6 — Bayesian statistics: horseshoe-sparse hierarchical propensities + Bayesian model averaging (fair vs biased).
Preregistration: agents/E6_prereg.md. Run: python3 -I agents/E6.py
F1: stationary horseshoe-BMA on inclusion counts; extra = BMA(uniform, hierarchical-alpha Dirichlet) posterior predictive.
F2: horseshoe-BMA on a Plackett-Luce sequential-draw likelihood (uses draw order), mean-field grid posterior; extra None.
F3: epoch-hierarchical horseshoe (global delta_i + epoch gamma_i^e); extra = hierarchical Dirichlet over epochs.
"""
import sys, json, os
import numpy as np
sys.path.insert(0, '/home/user/Mobil/tipos-all/lab/run_3011')
from harness3 import evaluate, load

HERE = os.path.dirname(os.path.abspath(__file__))
K = 27; P0 = 6 / 27
TAU0 = 0.1; TAU_GAMMA = 0.1

# ---------------- grids and horseshoe prior (fixed a priori) ----------------
DG = np.round(np.arange(-200, 201) * 0.01, 10); G0 = 200          # delta grid, DG[G0] == 0 exactly
LAM = np.logspace(-3, 3, 200)
w_lam = (2 / np.pi) / (1 + LAM ** 2) * LAM; w_lam /= w_lam.sum()    # half-Cauchy(0,1) on log grid
TAU = np.logspace(-3, np.log10(2), 40)


def hs_prior(scale_vals):
    """rows: p(delta_g | scale) = sum_lam w_lam * N_disc(delta_g; 0, (scale*lam)^2), each N_disc normalised on the grid."""
    out = np.zeros((len(scale_vals), len(DG)))
    for a, s in enumerate(scale_vals):
        sd = s * LAM[:, None]
        with np.errstate(divide='ignore', over='ignore', invalid='ignore'):
            z = np.exp(-0.5 * (DG[None, :] / sd) ** 2)
        z[:, G0] = 1.0
        z = np.nan_to_num(z)
        z /= z.sum(1, keepdims=True)
        out[a] = w_lam @ z
    return out


PRIOR_TD = hs_prior(TAU)                                     # (40, 401)
w_tau = 1 / (1 + (TAU / TAU0) ** 2) * TAU; w_tau /= w_tau.sum()  # half-Cauchy(0, tau0) on log grid
PRIOR_GAMMA = hs_prior([TAU_GAMMA])[0]                        # (401,)
with np.errstate(divide='ignore'):
    LOG_PT = np.log(PRIOR_TD); LOG_PG = np.log(PRIOR_GAMMA); LOG_WT = np.log(w_tau)
L0 = np.log(P0 / (1 - P0))


def expit(x): return 1 / (1 + np.exp(-x))


def lse(a, axis=None):
    m = np.max(a, axis=axis, keepdims=True); m = np.where(np.isfinite(m), m, 0)
    r = m + np.log(np.sum(np.exp(a - m), axis=axis, keepdims=True))
    return np.squeeze(r, axis=axis) if axis is not None else float(r.squeeze())


def tau_layer(ll):
    """ll: (K, G) log-lik ratio vs delta=0 per number on delta grid. Returns w1, tau posterior, per-number delta posterior (K, G)."""
    # log L_i(tau) = lse_g(log prior[tau,g] + ll[i,g])
    logL = lse(LOG_PT[None, :, :] + ll[:, None, :], axis=2)   # (K, T)
    s = LOG_WT + logL.sum(0)                                   # (T,)
    logML1 = lse(s); post_t = np.exp(s - logML1)
    w1 = float(expit(logML1 - 0.0))                            # prior odds 1, logML0 = 0 (reference)
    # per-number delta posterior: sum_tau post_t * prior[tau,g] exp(ll)/L_i(tau)
    a = LOG_PT[None, :, :] + ll[:, None, :] - logL[:, :, None]  # (K, T, G)
    post_d = np.einsum('t,ktg->kg', post_t, np.exp(a))
    return w1, post_t, post_d, logML1


def ticket(q):
    # highest q, ties -> smaller number; rounding removes 1e-17 float noise that otherwise broke exact ties arbitrarily
    idx = np.lexsort((np.arange(K), -np.round(np.asarray(q, float), 12)))[:6]
    return sorted(int(i) + 1 for i in idx)


def logrise(a, n):
    """log Gamma(a+n) - log Gamma(a), elementwise on a (array), integer n >= 0."""
    a = np.asarray(a, float); out = np.zeros_like(a)
    for m in range(int(n)): out = out + np.log(a + m)
    return out


# ---------------- extra number ----------------
ALPHAS = np.array([1, 3, 10, 30, 100, 300], float)


def extra_counts(past, lo, hi=None):
    n = np.zeros(7, int)
    for r in past:
        if r['date'] >= lo and (hi is None or r['date'] < hi) and 1 <= r['pb'] <= 7: n[r['pb'] - 1] += 1
    return n


def argmax_hi(p):  # ties -> larger number
    p = np.asarray(p); return int(np.flatnonzero(p == p.max())[-1]) + 1


def extra_F1(past, return_w=False):
    n = extra_counts(past, '2024-10-01'); N = int(n.sum())
    if N == 0: return (7, 0.0) if return_w else 7
    ldm = np.array([sum(logrise(np.array([a]), nk)[0] for nk in n) - logrise(np.array([7 * a]), N)[0] for a in ALPHAS])
    l0 = N * np.log(1 / 7)
    logML1 = lse(ldm - np.log(len(ALPHAS))); w1 = float(expit(logML1 - l0))
    pa = np.exp(ldm - lse(ldm))
    pred1 = sum(pa[j] * (ALPHAS[j] + n) / (7 * ALPHAS[j] + N) for j in range(len(ALPHAS)))
    p = (1 - w1) / 7 + w1 * pred1
    e = argmax_hi(p)
    return (e, w1) if return_w else e


_rng = np.random.default_rng(6)
PIBAR = _rng.dirichlet(10 * np.ones(7), size=20000)            # fixed MC sample, seed 6


def extra_F3(past, date, return_w=False):
    eps = [extra_counts(past, '2024-10-01', '2026-04-01'), extra_counts(past, '2026-04-01')]
    if sum(int(x.sum()) for x in eps) == 0: return (7, 0.0) if return_w else 7
    a = 20 * PIBAR
    lw = np.zeros(len(PIBAR)); l0 = 0.0
    for n in eps:
        N = int(n.sum())
        lw += sum(logrise(a[:, k], n[k]) for k in range(7)) - logrise(np.array([20.0]), N)[0]
        l0 += N * np.log(1 / 7)
    logML1 = lse(lw) - np.log(len(PIBAR)); w1 = float(expit(logML1 - l0))
    wt = np.exp(lw - lse(lw))
    ne = eps[1] if date >= '2026-04-01' else eps[0]; Ne = int(ne.sum())
    pred1 = wt @ ((a + ne[None, :]) / (20 + Ne))
    p = (1 - w1) / 7 + w1 * pred1
    e = argmax_hi(p)
    return (e, w1) if return_w else e


# ---------------- F1 ----------------
def counts(past, k=K):
    c = np.zeros(k, int)
    for r in past:
        for x in r['main']: c[x - 1] += 1
    return c


def binom_ll(c, n, p0=P0):
    """(K,G) log-lik ratio vs delta=0 for counts c over n draws, p = expit(logit(p0)+delta)."""
    l0 = np.log(p0 / (1 - p0)); p = expit(l0 + DG)
    c = np.asarray(c, float)[:, None]
    return c * (np.log(p) - np.log(p0))[None, :] + (n - c) * (np.log1p(-p) - np.log1p(-p0))[None, :]


def F1_core(past, p0=P0, key='main', k=K):
    c = np.zeros(k, int)
    for r in past:
        for x in r[key]: c[x - 1] += 1
    n = len(past)
    ll = binom_ll(c, n, p0)
    w1, post_t, post_d, _ = tau_layer(ll)
    q1 = post_d @ expit(np.log(p0 / (1 - p0)) + DG)
    q = (1 - w1) * p0 + w1 * q1
    return q, w1


def F1(past, date):
    q, _ = F1_core(past)
    return {'main': ticket(q), 'extra': extra_F1(past)}


# ---------------- F2: Plackett-Luce, mean-field grid ----------------
EXPD = np.exp(DG)


def F2_core(past, sweeps=4):
    orders = []
    for r in past:
        o = list(r['order'])
        if sorted(o) != sorted(r['main']) or o == sorted(r['main']): continue
        orders.append([x - 1 for x in o])
    T = len(orders)
    inpool = np.ones((T, 6, K), bool)
    drawn = np.zeros((T, K), bool)
    for t, o in enumerate(orders):
        for k in range(6):
            for j in o[:k]: inpool[t, k, j] = False
        drawn[t, o] = True
    cnt = drawn.sum(0)
    dbar = np.zeros(K)
    ll = np.zeros((K, len(DG)))
    w1 = 0.0; post_d = np.tile((np.arange(len(DG)) == G0).astype(float), (K, 1)); post_t = w_tau.copy()
    for _ in range(sweeps):
        for i in range(K):
            wbar = np.exp(dbar)
            S = (inpool * wbar[None, None, :]).sum(2)              # (T,6)
            M = inpool[:, :, i]
            A = (S - wbar[i])[M]                                     # pool sums without ball i, where i is in pool
            lli = cnt[i] * DG - np.log(A[:, None] + EXPD[None, :]).sum(0)
            ll[i] = lli - lli[G0]
            # conditional posterior of delta_i with tau posterior (eq. to leave-i-out tau weights)
            logL = lse(LOG_PT + ll[i][None, :], axis=1)                       # (T_tau,)
            logLall = lse(LOG_PT[None, :, :] + ll[:, None, :], axis=2)        # (K, T_tau)
            s = LOG_WT + logLall.sum(0); pt = np.exp(s - lse(s))
            pd = pt @ np.exp(LOG_PT + ll[i][None, :] - logL[:, None])
            dbar[i] = float(pd @ DG)
        w1, post_t, post_d, _ = tau_layer(ll)
        dbar = post_d @ DG
    Ew = post_d @ EXPD
    return Ew, w1, T


def F2(past, date):
    Ew, _, _ = F2_core(past)
    return {'main': ticket(Ew), 'extra': None}


# ---------------- F3: epoch hierarchy ----------------
EPOCHS = [(None, '2024-09-01'), ('2024-09-01', '2026-04-01'), ('2026-04-01', None)]
P_DH = expit(L0 + DG[:, None] + DG[None, :])                     # (G, H)
LOGP_DH = np.log(P_DH); LOG1P_DH = np.log1p(-P_DH)


def epoch_of(date):
    for e, (lo, hi) in enumerate(EPOCHS):
        if (lo is None or date >= lo) and (hi is None or date < hi): return e


def F3_core(past, date):
    E = len(EPOCHS); c = np.zeros((E, K), int); n = np.zeros(E, int)
    for r in past:
        e = epoch_of(r['date']); n[e] += 1
        for x in r['main']: c[e, x - 1] += 1
    es = epoch_of(date)
    ll = np.zeros((K, len(DG)))
    predcond = np.zeros((K, len(DG)))
    for i in range(K):
        tot = np.zeros(len(DG))
        for e in range(E):
            if n[e] == 0:
                if e == es: predcond[i] = (np.exp(LOG_PG)[None, :] * P_DH).sum(1)
                continue
            l = c[e, i] * LOGP_DH + (n[e] - c[e, i]) * LOG1P_DH + LOG_PG[None, :]   # (G,H)
            l0 = c[e, i] * np.log(P0) + (n[e] - c[e, i]) * np.log1p(-P0)
            le = lse(l, axis=1)
            tot += le - l0
            if e == es: predcond[i] = (np.exp(l - le[:, None]) * P_DH).sum(1)
        ll[i] = tot
    w1, post_t, post_d, _ = tau_layer(ll)
    q1 = (post_d * predcond).sum(1)
    q = (1 - w1) * P0 + w1 * q1
    return q, w1


def F3(past, date):
    q, _ = F3_core(past, date)
    return {'main': ticket(q), 'extra': extra_F3(past, date)}


DEFS = {
    'F1': 'Stationary horseshoe BMA on inclusion counts: c_i~Bin(n, expit(logit(6/27)+d_i)), d_i~N(0,tau^2 lam_i^2), lam~C+(0,1), '
          'tau~C+(0,0.1) on grid; M0 fair (d=0) vs M1 at 0.5/0.5; q_i = w0*6/27 + w1*E[p_i|D,M1]; ticket = top-6 q_i (ties->smaller). '
          'Extra: data date>=2024-10-01, BMA(uniform, Dirichlet(alpha), alpha in {1,3,10,30,100,300}) posterior predictive argmax (ties->larger).',
    'F2': 'Horseshoe BMA on Plackett-Luce sequential-draw likelihood (uses order): w_i=exp(d_i), same horseshoe prior; '
          'coordinate-wise mean-field grid posterior (4 sweeps, others at posterior mean); ticket = top-6 by E[w_i|D,M1] (ties->smaller); '
          'draws with invalid or sorted order excluded; extra None.',
    'F3': 'Epoch-hierarchical horseshoe: c_i^e~Bin(n^e, expit(logit(6/27)+d_i+g_i^e)), epochs <2024-09-01 / <2026-04-01 / >=2026-04-01; '
          'd_i horseshoe(tau~C+(0,0.1)), g_i^e horseshoe(tau_g=0.1); BMA vs fair; q_i for the target draw epoch; top-6 (ties->smaller). '
          'Extra: hierarchical Dirichlet over epochs [2024-10-01,2026-04-01) and >=2026-04-01, pibar~Dir(10), pi^e~Dir(20 pibar), '
          'MC 20000 (seed 6), BMA vs uniform, argmax (ties->larger).',
}


def py(o):
    if isinstance(o, dict): return {k: py(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [py(v) for v in o]
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    return o


if __name__ == '__main__':
    d = load(); TODAY = '2026-11-30'
    res = []
    for name, f in [('F1', F1), ('F2', F2), ('F3', F3)]:
        r = evaluate(f, 'E6_' + name); r['definition'] = DEFS[name]; res.append(py(r))
        print(json.dumps(py(r)), flush=True)
    # predictions on all 172 draws
    q1, w1_main = F1_core(d); e1, w1_extra = extra_F1(d, return_w=True)
    Ew2, w2, T2 = F2_core(d); q3, w3 = F3_core(d, TODAY); e3, w3x = extra_F3(d, TODAY, return_w=True)
    pred = {'main': ticket(q1), 'extra': e1, 'formula': 'F1'}
    diag = {
        'F1_P_biased_main': w1_main, 'F1_P_biased_extra': w1_extra,
        'F1_q_top': {int(i) + 1: round(float(q1[i]), 5) for i in np.argsort(-q1)[:8]},
        'F1_counts': counts(d).tolist(),
        'F2_P_biased': w2, 'F2_draws_used': T2, 'F2_ticket_30_11': ticket(Ew2),
        'F3_P_biased': w3, 'F3_ticket_30_11': ticket(q3), 'F3_extra_30_11': e3, 'F3_P_biased_extra': w3x,
    }
    # side check: same F1 model on sister games (not a formula, descriptive only)
    em = json.load(open('/home/user/Mobil/tipos-all/lab/run_3011/data/em.json'))
    van = json.load(open('/home/user/Mobil/tipos-all/lab/run_3011/data/van415.json'))
    _, wem = F1_core(em, p0=7 / 33, k=33); _, wvan = F1_core(van, p0=11 / 22, k=22)
    diag['P_biased_Euromiliony_1242'] = wem; diag['P_biased_VAN_415'] = wvan
    out = {'id': 'E6', 'science': 'Bayesian statistics (horseshoe-sparse hierarchical propensities, Bayesian model averaging fair vs biased, Dirichlet posterior predictive)',
           'formulas': res, 'prediction_30_11': pred, 'diagnostics': py(diag)}
    json.dump(py(out), open(os.path.join(HERE, 'E6.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps(py(pred)), json.dumps(py(diag)))
