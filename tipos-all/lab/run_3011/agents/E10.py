"""E10 — behavioural economics / operator bias. See E10_prereg.md (pre-registered 2026-11-30T01:48:15Z).
Run: python3 -I /home/user/Mobil/tipos-all/lab/run_3011/agents/E10.py
"""
import sys, json, os
sys.path.insert(0, '/home/user/Mobil/tipos-all/lab/run_3011')
from harness3 import evaluate, load
import numpy as np
from math import comb
from itertools import combinations

LAM = 3.0
N0 = 2.0
SEED = 20261130
P3 = comb(6, 3) * comb(21, 3) / comb(27, 6)
OUT = '/home/user/Mobil/tipos-all/lab/run_3011/agents/E10.json'


def w(d, key):
    v = d['tiers'].get(key)
    return float(v[1]) if v else 0.0


def ylog(d):
    W3 = w(d, '3+0') + w(d, '3+1')
    return np.log(W3 / (d['bets'] * P3))


def adj(main):
    s = set(main)
    return sum(1 for k in s if k + 1 in s)


def ridge_beta(past):
    """Ridge on drawn-number indicators; regime intercepts + adjacency count unpenalised."""
    n = len(past)
    X = np.zeros((n, 27)); Z = np.zeros((n, 3)); y = np.zeros(n)
    for s, d in enumerate(past):
        for i in d['main']: X[s, i - 1] = 1.0
        new = d['date'] >= '2024-10-01'
        Z[s, 0] = 0.0 if new else 1.0
        Z[s, 1] = 1.0 if new else 0.0
        Z[s, 2] = adj(d['main'])
        y[s] = ylog(d)
    # drop empty regime column if needed
    keep = Z.sum(0) != 0
    Z = Z[:, keep]
    A = np.hstack([Z, X]); p = Z.shape[1]
    pen = np.zeros(A.shape[1]); pen[p:] = LAM
    coef = np.linalg.solve(A.T @ A + np.diag(pen) + 1e-9 * np.eye(A.shape[1]), A.T @ y)
    return coef[p:]


def extra_pop(past):
    num = np.zeros(8); cnt = np.zeros(8)
    for d in past:
        if d['date'] < '2024-10-01' or not (1 <= d['pb'] <= 7): continue
        a = sum(w(d, k) for k in ('3+1', '4+1', '5+1'))
        b = sum(w(d, k) for k in ('3+0', '4+0', '5+0'))
        if b <= 0: continue
        r = a / b; q = r / (1 + r)
        num[d['pb']] += q; cnt[d['pb']] += 1
    est = (num[1:] + N0 / 7) / (cnt[1:] + N0)
    return est  # index 0 -> extra 1


def least(past):
    b = ridge_beta(past); e = extra_pop(past)
    order = sorted(range(27), key=lambda i: (b[i], i))
    ex = sorted(range(7), key=lambda j: (e[j], j))[0] + 1
    return {'main': sorted(i + 1 for i in order[:6]), 'extra': ex}


def most(past):
    b = ridge_beta(past); e = extra_pop(past)
    order = sorted(range(27), key=lambda i: (-b[i], i))
    ex = sorted(range(7), key=lambda j: (-e[j], j))[0] + 1
    return {'main': sorted(i + 1 for i in order[:6]), 'extra': ex}


def R(d): return d['wins'] / d['deposits']


def ctrl_state(past):
    m = float(np.median([R(d) for d in past[-11:-1]]))
    return R(past[-1]) - m


def F1(past, date): return least(past)
def F2(past, date): return most(past)
def F3(past, date): return least(past) if ctrl_state(past) > 0 else most(past)


DEFS = {
    'F1': 'Operator minimises payouts: 6 numbers with lowest ridge popularity beta (ridge lam=3 of ln(W3/(bets*P3)) on drawn-number indicators, '
          'regime intercepts + adjacent-pair count unpenalised, past draws only); extra = least popular extra (share q=r/(1+r), r=(W3+1+W4+1+W5+1)/(W3+0+W4+0+W5+0), shrink n0=2 to 1/7).',
    'F2': 'Reverse: 6 numbers with highest ridge popularity beta; extra = most popular extra (same estimators as F1).',
    'F3': 'Payout controller: R=wins/deposits; if R(prev draw) > median R of the 10 draws before it -> F1 pick (least popular), else F2 pick (most popular).',
}


def diagnostics():
    d = load()
    rng = np.random.default_rng(SEED)
    pred, act, S, V, ctrl = [], [], [], [], []
    for t in range(30, len(d)):
        b = ridge_beta(d[:t])
        drawn = d[t]['main']
        sb = sum(b[i - 1] for i in drawn)
        # out-of-sample check of popularity model (excluding unknown intercept -> use correlation)
        pred.append(sb); act.append(ylog(d[t]) - (0.0))
        # exact null mean/var of sum of 6 betas drawn uniformly without replacement
        mu = b.mean(); var_b = b.var()  # population var
        mean6 = 6 * mu
        var6 = 6 * var_b * (27 - 6) / (27 - 1)
        S.append(sb - mean6); V.append(var6)
        ctrl.append(ctrl_state(d[:t]))
    pred = np.array(pred); act = np.array(act); S = np.array(S); V = np.array(V); ctrl = np.array(ctrl)
    # adjust actual y for regime/adjacency effect is unnecessary for corr since all t>=30 are new regime; adjacency small
    oos_corr = float(np.corrcoef(pred, act)[0, 1])
    z = float(S.sum() / np.sqrt(V.sum()))
    # one-sided normal p for z<0 (H1) and z>0 (reverse), via erf
    from math import erf, sqrt
    Phi = lambda x: 0.5 * (1 + erf(x / sqrt(2)))
    def rank(a):
        o = np.argsort(a, kind='stable'); r = np.empty(len(a)); r[o] = np.arange(len(a)); return r
    def spear(a, b_): return float(np.corrcoef(rank(a), rank(b_))[0, 1])
    rho = spear(ctrl, S)
    perm = np.array([spear(rng.permutation(ctrl), S) for _ in range(10000)])
    p_perm = float((np.abs(perm) >= abs(rho) - 1e-12).mean())
    # mean S split by controller state
    hi = S[ctrl > 0].mean(); lo = S[ctrl <= 0].mean()
    return {'oos_corr_popularity_pred_vs_lnW3ratio': oos_corr,
            'H1_drawn_popularity_z': z, 'p_drawn_less_popular_onesided': Phi(z), 'p_drawn_more_popular_onesided': 1 - Phi(z),
            'controller_spearman_prevR_vs_nextS': rho, 'controller_perm_p_twosided': p_perm,
            'mean_S_after_high_R': float(hi), 'mean_S_after_low_R': float(lo),
            'n_high': int((ctrl > 0).sum()), 'n_low': int((ctrl <= 0).sum())}


def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    return o


if __name__ == '__main__':
    res = []
    for name, f in (('F1', F1), ('F2', F2), ('F3', F3)):
        r = evaluate(f, 'E10_' + name); r['definition'] = DEFS[name]; res.append(r)
        print(name, r['mean_hits'], r['p_main'], r['extra_correct'], r['extra_n'], r['p_extra'], r['hist'])
    d = load()
    p1 = F1(d, '2026-11-30')
    diag = diagnostics()
    print('diag', diag)
    b = ridge_beta(d)
    pop_rank = sorted(range(1, 28), key=lambda i: (b[i - 1], i))
    out = {'id': 'E10', 'science': 'Behavioural economics / operator bias (pari-mutuel popularity from tiers)',
           'formulas': res,
           'prediction_30_11': {'main': p1['main'], 'extra': p1['extra'], 'formula': 'F1'},
           'aux': {'F2_30_11': F2(d, '2026-11-30'), 'F3_30_11': F3(d, '2026-11-30'),
                   'popularity_least_to_most_all172': pop_rank,
                   'beta_all172': {str(i): float(b[i - 1]) for i in range(1, 28)},
                   'extra_pop_all172': {str(j + 1): float(v) for j, v in enumerate(extra_pop(d))},
                   'controller_state_30_11': ctrl_state(d),
                   'diagnostics_not_in_holm': diag}}
    json.dump(clean(out), open(OUT, 'w'), ensure_ascii=False, indent=1)
    print('pred F1', p1, 'F2', out['aux']['F2_30_11'], 'F3', out['aux']['F3_30_11'])
    print('pop order', pop_rank)
