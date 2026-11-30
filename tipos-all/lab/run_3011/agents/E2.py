"""E2 — information theory: joint (set-level) universal prediction for Extra výplata.
Pre-registration: agents/E2_prereg.md (written before any computation).
Every model is an exactly normalised distribution over all C(27,6) = 296 010 six-sets; model weights are
prequential (predictive-MDL) code lengths of the whole past sets. Run: python3 -I E2.py
"""
import sys, json, hashlib, itertools, time
import numpy as np
sys.path.insert(0, '/home/user/Mobil/tipos-all/lab/run_3011')
from harness3 import evaluate, load, PMF

np.random.seed(0)
LN2 = np.log(2.0)
COMBOS = np.array(list(itertools.combinations(range(27), 6)), dtype=np.int64)      # 296010 x 6 (0-based)
NSETS = len(COMBOS)
PIDX = np.array([COMBOS[:, a] * 27 + COMBOS[:, b] for a, b in itertools.combinations(range(6), 2)]).T  # x15
KS = np.arange(7)
ERA = '2024-09-01'      # extra number drawn from 1..7 since September 2024
W = 30                  # MDL description window for F3
MODELS = ['M0', 'M5', 'M1', 'M2', 'M3', 'M4']   # complexity order: 0, 1, 27, 54, 351, 729 parameters


def onehot(mains):
    X = np.zeros((len(mains), 27))
    for r, m in enumerate(mains):
        X[r, np.asarray(m) - 1] = 1.0
    return X


def logit(p):
    return np.log(p) - np.log1p(-p)


def solve_beta(target):
    """beta with E_beta[k] = target, base = hypergeometric overlap pmf of two 6-sets out of 27."""
    lo, hi = -5.0, 5.0
    for _ in range(80):
        b = 0.5 * (lo + hi); w = PMF * np.exp(b * KS); mu = (KS * w).sum() / w.sum()
        lo, hi = (b, hi) if mu < target else (lo, b)
    return 0.5 * (lo + hi)


def fit_models(X):
    """Fit M0..M5 on past one-hot matrix X (tau x 27). Returns {name: ('field'|'pair', params)}."""
    tau = len(X); out = {'M0': ('field', np.zeros(27))}
    # M5 pooled persistence (1 parameter)
    if tau >= 1:
        k = (X[:-1] * X[1:]).sum(1) if tau >= 2 else np.zeros(0)
        beta = solve_beta((k.sum() + 4.0 / 3.0) / (len(k) + 1.0))
        out['M5'] = ('field', beta * X[-1])
    else:
        out['M5'] = ('field', np.zeros(27))
    # M1 independent biases (KT)
    th = (X.sum(0) + 0.5) / (tau + 1.0)
    out['M1'] = ('field', logit(th))
    # M2 per-number lag-1 Markov (KT per state)
    if tau >= 1:
        P, N = X[:-1], X[1:]
        n11 = (P * N).sum(0); n1 = P.sum(0); n01 = ((1 - P) * N).sum(0); n0 = (1 - P).sum(0)
        th1 = (n11 + 0.5) / (n1 + 1.0); th0 = (n01 + 0.5) / (n0 + 1.0)
        s = X[-1]
        out['M2'] = ('field', s * logit(th1) + (1 - s) * logit(th0))
    else:
        out['M2'] = ('field', np.zeros(27))
    # M3 within-draw pair co-occurrence (pairwise Gibbs on sets)
    C = X.T @ X
    J = np.log((C + 0.5) / (tau * 30.0 / 702.0 + 0.5))
    J = np.triu(J, 1)
    out['M3'] = ('pair', J.ravel())
    # M4 cross-number lag-1 transitions
    if tau >= 1:
        P, N = X[:-1], X[1:]
        A = P.T @ N; r = P.sum(0)
        K = np.log((A + 0.5) / (r[:, None] * 6.0 / 27.0 + 0.5))
        out['M4'] = ('field', (X[-1] @ K) / 6.0)
    else:
        out['M4'] = ('field', np.zeros(27))
    return out


def energies(kind, par):
    return par[COMBOS].sum(1) if kind == 'field' else par[PIDX].sum(1)


def set_energy(kind, par, s0):
    s0 = np.sort(np.asarray(s0))
    if kind == 'field':
        return float(par[s0].sum())
    return float(sum(par[a * 27 + b] for a, b in itertools.combinations(s0, 2)))


def model_stats(kind, par):
    E = energies(kind, par); mx = E.max(); z = np.exp(E - mx); Z = z.sum()
    logZ = mx + np.log(Z); P = z / Z
    marg = np.bincount(COMBOS.ravel(), weights=np.repeat(P, 6), minlength=27)
    return logZ, marg


FIT = {}     # key (tau, hash of mains[:tau]) -> {model: (kind, par, logZ, marg)}


def key_of(mains, tau):
    return (tau, hashlib.sha1(np.ascontiguousarray(mains[:tau]).tobytes()).hexdigest())


def get_fit(mains, tau):
    k = key_of(mains, tau)
    if k not in FIT:
        fm = fit_models(onehot(mains[:tau])); d = {}
        for name, (kind, par) in fm.items():
            if name == 'M0':
                d[name] = (kind, par, np.log(NSETS), np.full(27, 6 / 27))
            else:
                lz, mg = model_stats(kind, par); d[name] = (kind, par, lz, mg)
        FIT[k] = d
    return FIT[k]


def logprob_bits(mains, tau):
    """log2 P_k(D_tau | D_<tau) for all models (D_tau = mains[tau], so needs tau < len(mains))."""
    f = get_fit(mains, tau); s0 = mains[tau] - 1
    return {m: (set_energy(kind, par, s0) - lz) / LN2 for m, (kind, par, lz, _) in f.items()}


LP = {}


def code_lengths(mains, t):
    """matrix tau x model of -log2 P_k(D_tau | D_<tau) for tau < t."""
    rows = []
    for tau in range(t):
        k = key_of(mains, tau + 1)
        if k not in LP:
            LP[k] = logprob_bits(mains, tau)
        rows.append([-LP[k][m] for m in MODELS])
    return np.array(rows).reshape(t, len(MODELS))


def top6(score):
    s = np.round(np.asarray(score, float), 12)
    order = np.lexsort((np.arange(27), -s))
    return sorted(int(i) + 1 for i in order[:6])


# ---------------- extra number (1..7) ----------------
def era_seq(past):
    return [int(d['pb']) for d in past if d['date'] >= ERA]


def extra_preds(y):
    """prequential predictive distributions of P0,P1,P2 at every position u=0..len(y) (len+1 rows)."""
    out = []; n = np.zeros(7); T = np.zeros((7, 7))
    for u in range(len(y) + 1):
        p0 = np.full(7, 1 / 7); p1 = (n + 0.5) / (n.sum() + 3.5)
        p2 = (T[y[u - 1] - 1] + 0.5) / (T[y[u - 1] - 1].sum() + 3.5) if u >= 1 else np.full(7, 1 / 7)
        out.append((p0, p1, p2))
        if u < len(y):
            n[y[u] - 1] += 1
            if u >= 1:
                T[y[u - 1] - 1, y[u] - 1] += 1
    return out


def argmax_b(p):
    p = np.round(p, 12); return int(np.flatnonzero(p == p.max())[0]) + 1


def extra_F1(y):
    pr = extra_preds(y)
    L = np.array([[-np.log2(pr[u][k][y[u] - 1]) for k in range(3)] for u in range(len(y))]).reshape(len(y), 3).sum(0)
    w = np.exp(-(L - L.min()) * LN2); w /= w.sum()
    return argmax_b(sum(w[k] * pr[-1][k] for k in range(3)))


def extra_F2(y):
    return argmax_b(extra_preds(y)[-1][2])


def extra_F3(y):
    pr = extra_preds(y); U = len(y)
    L = [sum(-np.log2(pr[u][k][y[u] - 1]) for u in range(max(0, U - W), U)) for k in (1, 2)]
    k = 1 if L[0] <= L[1] else 2
    return argmax_b(pr[-1][k])


# ---------------- formulas ----------------
def mains_of(past):
    return np.array([d['main'] for d in past], dtype=np.int64).reshape(len(past), 6)


def F1(past, date):
    mains = mains_of(past); t = len(mains)
    L = code_lengths(mains, t).sum(0)                     # bits per model
    lw = -(L - L.min()) * LN2; w = np.exp(lw); w /= w.sum()  # uniform prior 1/6 cancels
    fit = get_fit(mains, t)
    marg = sum(w[i] * fit[m][3] for i, m in enumerate(MODELS))
    return {'main': top6(marg), 'extra': extra_F1(era_seq(past))}


def F2(past, date):
    mains = mains_of(past); X = onehot(mains); t = len(X)
    if t < 2:
        return {'main': [1, 2, 3, 4, 5, 6], 'extra': extra_F2(era_seq(past))}
    P, N = X[:-1], X[1:]; m = float(t - 1)
    a = P.T @ N; r = P.sum(0)[:, None]; c = N.sum(0)[None, :]
    cells = [(a, r, c), (r - a, r, m - c), (c - a, m - r, c), (m - r - c + a, m - r, m - c)]
    I = np.zeros((27, 27))
    for nxy, nx, ny in cells:
        with np.errstate(divide='ignore', invalid='ignore'):
            term = np.where(nxy > 0, nxy / m * np.log2(nxy * m / (nx * ny)), 0.0)
        I += term
    g = (m * I > 0.5 * np.log2(m)).astype(float)
    pmi = np.log2(((a + 0.5) / (r + 1.0)) / ((c + 0.5) / (m + 1.0)))
    prev = X[-1].astype(bool)
    score = ((g + 0.001) * pmi)[prev].sum(0)
    return {'main': top6(score), 'extra': extra_F2(era_seq(past))}


F3_CHOICE = {}


def F3(past, date):
    mains = mains_of(past); t = len(mains)
    L = code_lengths(mains, t)[max(0, t - W):t].sum(0)
    cand = ['M5', 'M1', 'M2', 'M3', 'M4']
    Lc = [L[MODELS.index(m)] for m in cand]
    best = cand[int(np.argmin(Lc))]
    F3_CHOICE[t] = best
    fit = get_fit(mains, t)
    return {'main': top6(fit[best][3]), 'extra': extra_F3(era_seq(past))}


DEFS = {
    'F1': 'Joint Bayes mixture over all 296010 six-sets of 6 dependence structures (M0 uniform, M5 pooled persistence, '
          'M1 KT biases, M2 per-number lag-1 Markov, M3 within-draw pair Gibbs, M4 cross-number lag-1 transitions), '
          'weights 2^-L with L = exact prequential code length of past whole sets; pick top-6 mixture marginals. '
          'Extra: 2^-L mixture of uniform/KT-iid/KT-Markov on 1..7 since 2024-09, argmax.',
    'F2': 'Conditional entropy H(D_t|D_t-1) via mutual information of numbers: 27x27 2x2 tables (x_i at t-1, x_j at t), '
          'edge kept if m*MI_bits > 0.5*log2 m (MDL/BIC); score_j = sum_{i in D_t-1} (g_ij+0.001)*PMI_ij (KT-smoothed); top-6. '
          'Extra: argmax KT-Markov P(b | previous extra).',
    'F3': 'MDL structure choice: among M5,M1,M2,M3,M4 the one with the smallest prequential code length of the last 30 '
          'past whole sets; top-6 of its exact set-level marginals. Extra: KT-iid vs KT-Markov by code length on last 30, argmax.',
}


def jsonable(o):
    if isinstance(o, dict):
        return {k: jsonable(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [jsonable(v) for v in o]
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.floating):
        return float(o)
    return o


if __name__ == '__main__':
    t0 = time.time(); d = load()
    print('first pb>4:', next((x['date'] for x in d if x['pb'] > 4), None),
          '| last pb-era<4 date:', max(x['date'] for x in d if x['date'] < ERA))
    res = []
    for name, f in (('F1', F1), ('F2', F2), ('F3', F3)):
        r = evaluate(f, 'E2_' + name); r['definition'] = DEFS[name]; res.append(r)
        print(name, {k: r[k] for k in ('mean_hits', 'p_main', 'hits_ge3', 'expected_ge3', 'extra_correct', 'extra_n', 'p_extra', 'hist')},
              f'{time.time() - t0:.0f}s', flush=True)
    # diagnostics: code-length excess over uniform (bits), all draws and eval period
    mains = mains_of(d); CL = code_lengths(mains, len(d))
    exc_all = (CL - CL[:, [0]]).sum(0); exc_ev = (CL[30:] - CL[30:, [0]]).sum(0)
    # universal mixture code length (F1's predictive Q evaluated on the realised sets)
    mix = []
    for tau in range(len(d)):
        L = CL[:tau].sum(0); w = np.exp(-(L - L.min()) * LN2); w /= w.sum()
        mix.append(-np.log2((w * np.exp2(-CL[tau])).sum()))
    mix = np.array(mix)
    diag = {'code_excess_bits_all172': dict(zip(MODELS, exc_all.round(3).tolist())),
            'code_excess_bits_eval142': dict(zip(MODELS, exc_ev.round(3).tolist())),
            'mixture_excess_bits_all172': float(round(mix.sum() - CL[:, 0].sum(), 3)),
            'mixture_excess_bits_eval142': float(round(mix[30:].sum() - CL[30:, 0].sum(), 3)),
            'F3_choice_counts': {m: sum(1 for v in F3_CHOICE.values() if v == m) for m in MODELS[1:]},
            'final_F1_weights': None}
    L = CL.sum(0); w = np.exp(-(L - L.min()) * LN2); w /= w.sum()
    diag['final_F1_weights'] = dict(zip(MODELS, w.round(6).tolist()))
    print('diag', diag)
    pred = F1(d, '2026-11-30'); p2 = F2(d, '2026-11-30'); p3 = F3(d, '2026-11-30')
    print('pred F1', pred, 'F2', p2, 'F3', p3, 'F3 model', F3_CHOICE[len(d)])
    out = {'id': 'E2', 'science': 'information theory (joint set-level universal coding / MDL)',
           'formulas': res,
           'prediction_30_11': {'main': pred['main'], 'extra': pred['extra'], 'formula': 'F1'},
           'other_predictions_30_11': {'F2': p2, 'F3': p3, 'F3_model': F3_CHOICE[len(d)]},
           'diagnostics': diag}
    json.dump(jsonable(out), open('/home/user/Mobil/tipos-all/lab/run_3011/agents/E2.json', 'w'), ensure_ascii=False, indent=1)
    print(f'done {time.time() - t0:.0f}s')
