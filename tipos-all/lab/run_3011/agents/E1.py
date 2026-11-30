"""E1 — physics of the ball machine (mixing dynamics, ball-set effects).
F1 trajectory-of-order transfer model (fit on EM+VAN), F2 calendar-time ball-wear drift, F3 drum-neighbour smoothed loading field.
Usage:  python3 -I E1.py tune   -> fits F1 on EM+VAN, tunes F2/F3 on EM+VAN, writes agents/E1_tune.json (no EV used)
        python3 -I E1.py eval   -> runs harness3.evaluate on EV for F1..F3 with frozen params, writes agents/E1.json
See E1_prereg.md for the pre-registered definitions."""
import sys, os, json, datetime
from math import comb, sqrt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)
sys.path.insert(0, RUN)
np.random.seed(0)

SIG = 0.06  # Gaussian proximity width in normalised coordinate u
TUNE_PATH = os.path.join(HERE, 'E1_tune.json')


def day(s):
    return datetime.date.fromisoformat(s[:10]).toordinal()


def topk(score, k):
    """indices (0-based) of top-k scores; ties -> lower number"""
    idx = sorted(range(len(score)), key=lambda i: (-float(score[i]), i))
    return sorted(idx[:k])


def load_other():
    em = json.load(open(os.path.join(RUN, 'data', 'em.json')))
    van = json.load(open(os.path.join(RUN, 'data', 'van415.json')))
    return {'EM': (em, 33, 7), 'VAN': (van, 22, 11)}


# ---------------------------------------------------------------- F1 features
def g(d):
    return np.exp(-d * d / (2 * SIG * SIG))


def f1_features(N, k, o_prev, prev2):
    """feature matrix (N, 7) for candidates x = 1..N given previous draw order o_prev and draw t-2 set prev2"""
    x = np.arange(1, N + 1)
    u = (x - 1) / (N - 1)
    o = list(o_prev); kk = len(o); h = (kk + 1) // 2
    uo = lambda y: (y - 1) / (N - 1)
    F = np.zeros((N, 7))
    early = set(o[:h]); late = set(o[h:])
    F[:, 0] = [1.0 if v in early else 0.0 for v in x]
    F[:, 1] = [1.0 if v in late else 0.0 for v in x]
    F[:, 2] = g(u - uo(o[0])) * (x != o[0])
    F[:, 3] = g(u - uo(o[-1])) * (x != o[-1])
    uh = min(1.0, max(0.0, 2 * uo(o[-1]) - uo(o[-2])))
    F[:, 4] = g(u - uh)
    s = np.zeros(N)
    for y in o:
        s += g(u - uo(y)) * (x != y)
    F[:, 5] = s / kk
    p2 = set(prev2)
    F[:, 6] = [1.0 if v in p2 else 0.0 for v in x]
    return F


def fit_f1():
    games = load_other()
    Xs, ys, gid = [], [], []
    for gi, (name, (d, N, k)) in enumerate(games.items()):
        for t in range(2, len(d)):
            o = d[t - 1]['order']
            if list(o) == sorted(d[t - 1]['main']):
                continue  # sorted-record artefact: order not informative
            F = f1_features(N, k, o, d[t - 2]['main'])
            y = np.isin(np.arange(1, N + 1), d[t]['main']).astype(float)
            Xs.append(F); ys.append(y); gid.append(np.full(N, gi))
    F = np.vstack(Xs); y = np.concatenate(ys); gid = np.concatenate(gid)
    G = np.zeros((len(y), 2)); G[np.arange(len(y)), gid] = 1.0
    X = np.hstack([G, F]); p_ = X.shape[1]
    w = np.zeros(p_)
    # init intercepts at base-rate logits
    for gi in range(2):
        m = y[gid == gi].mean(); w[gi] = np.log(m / (1 - m))
    lam = np.zeros(p_); lam[2:] = 1e-6
    for it in range(50):
        eta = X @ w; p = 1 / (1 + np.exp(-eta)); W = p * (1 - p)
        H = X.T @ (X * W[:, None]) + np.diag(lam)
        gr = X.T @ (y - p) - lam * w
        step = np.linalg.solve(H, gr); w += step
        if np.max(np.abs(step)) < 1e-10:
            break
    eta = X @ w; p = 1 / (1 + np.exp(-eta)); W = p * (1 - p)
    H = X.T @ (X * W[:, None]) + np.diag(lam)
    se = np.sqrt(np.diag(np.linalg.inv(H)))
    # extra-number transfer from EM extras (1..6)
    em = games['EM'][0]
    ex = [r['extra'] for r in em]
    cnt = {'same': 0, 'adj': 0, 'far': 0}
    for a, b in zip(ex[:-1], ex[1:]):
        dd = abs(a - b); cnt['same' if dd == 0 else 'adj' if dd == 1 else 'far'] += 1
    n = len(ex) - 1
    expd = {'same': 6 / 36, 'adj': 10 / 36, 'far': 20 / 36}
    lift = {c: cnt[c] / n / expd[c] for c in cnt}
    cstar = max(lift, key=lambda c: lift[c])
    return {'alpha': w[:2].tolist(), 'beta': w[2:].tolist(), 'se_beta': se[2:].tolist(), 'z_beta': (w[2:] / se[2:]).tolist(),
            'iters': it + 1, 'n_rows': int(len(y)), 'extra_lift': lift, 'extra_counts': cnt, 'extra_cat': cstar}


# ---------------------------------------------------------------- F2 / F3 scores (game-agnostic)
def f2_score(dates, M, T, H):
    """dates: (t,) ordinal days of past draws; M: (t, N) indicator matrix; T: target ordinal day.
    Local-linear WLS with half-life H days; returns level a at T for each column."""
    z = dates - T
    w = 2.0 ** (z / H)
    Sw = w.sum(); Swz = (w * z).sum(); Swzz = (w * z * z).sum()
    SwI = w @ M; SwzI = (w * z) @ M
    den = Sw * Swzz - Swz * Swz
    if den <= 1e-9 * max(1.0, Sw * Swzz):
        return SwI / Sw
    return (Swzz * SwI - Swz * SwzI) / den


def kernel_mat(N, h):
    x = np.arange(N)
    K = np.exp(-(x[:, None] - x[None, :]) ** 2 / (2 * h * h))
    return K / K.sum(1, keepdims=True)


def rank_weights(order, N, k, mode):
    c = np.zeros(N)
    kk = len(order)
    for r, y in enumerate(order, 1):
        c[y - 1] += 1.0 if mode == 'flat' else 2.0 * (kk - r + 1) / (kk + 1)
    return c


# ---------------------------------------------------------------- tuning on EM + VAN
def hyp_moments(N, k):
    mu = k * k / N
    var = k * (k / N) * ((N - k) / N) * ((N - k) / (N - 1))
    return mu, var


def walk_z(d, N, k, pick, start=30):
    S = 0; n = 0
    for t in range(start, len(d)):
        sel = pick(t)
        S += len(set(int(i) + 1 for i in sel) & set(d[t]['main'])); n += 1
    mu, var = hyp_moments(N, k)
    return (S - n * mu) / sqrt(n * var), S / n, mu


def tune():
    games = load_other()
    res = {'F1': fit_f1()}
    # F2 grid
    f2 = []
    for H in [60, 120, 240, 480, 960]:
        for s in [1, -1]:
            zs = {}
            for name, (d, N, k) in games.items():
                dates = np.array([day(r['date']) for r in d], float)
                M = np.array([np.isin(np.arange(1, N + 1), r['main']) for r in d], float)
                pick = lambda t, d=d, dates=dates, M=M, N=N, k=k: topk(s * f2_score(dates[:t], M[:t], dates[t], H), k)
                zs[name] = walk_z(d, N, k, pick)
            Z = (zs['EM'][0] + zs['VAN'][0]) / sqrt(2)
            f2.append({'H': H, 's': s, 'z_EM': zs['EM'][0], 'z_VAN': zs['VAN'][0], 'Z': Z,
                       'mean_EM': zs['EM'][1], 'mean_VAN': zs['VAN'][1]})
    res['F2_grid'] = f2
    b2 = max(f2, key=lambda r: r['Z']); res['F2'] = {'H': b2['H'], 's': b2['s']}
    # F3 grid
    f3 = []
    for hn in [1, 2, 3]:
        for mode in ['flat', 'early']:
            for s in [1, -1]:
                zs = {}
                for name, (d, N, k) in games.items():
                    K = kernel_mat(N, hn / 27 * N)
                    C = np.cumsum(np.vstack([np.zeros(N)] + [rank_weights(r['order'], N, k, mode) for r in d]), 0)
                    pick = lambda t, C=C, K=K, k=k: topk(s * (K @ C[t]), k)
                    zs[name] = walk_z(d, N, k, pick)
                Z = (zs['EM'][0] + zs['VAN'][0]) / sqrt(2)
                f3.append({'h_norm': hn, 'mode': mode, 's': s, 'z_EM': zs['EM'][0], 'z_VAN': zs['VAN'][0], 'Z': Z,
                           'mean_EM': zs['EM'][1], 'mean_VAN': zs['VAN'][1]})
    res['F3_grid'] = f3
    b3 = max(f3, key=lambda r: r['Z']); res['F3'] = {'h_norm': b3['h_norm'], 'mode': b3['mode'], 's': b3['s']}
    json.dump(res, open(TUNE_PATH, 'w'), indent=1)
    return res


# ---------------------------------------------------------------- EV formulas (frozen params)
def make_formulas(P):
    beta = np.array(P['F1']['beta']); cat = P['F1']['extra_cat']
    H2, s2 = P['F2']['H'], P['F2']['s']
    hn3, m3, s3 = P['F3']['h_norm'], P['F3']['mode'], P['F3']['s']
    K27 = kernel_mat(27, hn3); K7 = kernel_mat(7, hn3 / 27 * 7)

    def F1(past, date):
        F = f1_features(27, 6, past[-1]['order'], past[-2]['main'])
        main = [i + 1 for i in topk(F @ beta, 6)]
        p = past[-1]['pb']
        if cat == 'same': e = p
        elif cat == 'adj': e = p + 1 if p < 7 else 6
        else: e = 7 if p <= 4 else 1
        return {'main': main, 'extra': int(e)}

    def F2(past, date):
        dates = np.array([day(r['date']) for r in past], float)
        M = np.array([np.isin(np.arange(1, 28), r['main']) for r in past], float)
        T = float(day(date))
        main = [i + 1 for i in topk(s2 * f2_score(dates, M, T, H2), 6)]
        pe = [r for r in past if r['date'] >= '2024-09-01']
        e = None
        if len(pe) >= 3:
            de = np.array([day(r['date']) for r in pe], float)
            Me = np.array([[1.0 if r['pb'] == v else 0.0 for v in range(1, 8)] for r in pe])
            e = topk(s2 * f2_score(de, Me, T, H2), 1)[0] + 1
        return {'main': main, 'extra': e}

    def F3(past, date):
        c = np.zeros(27)
        for r in past:
            c += rank_weights(r['order'], 27, 6, m3)
        main = [i + 1 for i in topk(s3 * (K27 @ c), 6)]
        pe = [r for r in past if r['date'] >= '2024-09-01']
        e = None
        if len(pe) >= 3:
            ce = np.zeros(7)
            for r in pe: ce[r['pb'] - 1] += 1
            e = topk(s3 * (K7 @ ce), 1)[0] + 1
        return {'main': main, 'extra': e}

    return F1, F2, F3


def py(o):
    if isinstance(o, dict): return {k: py(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [py(v) for v in o]
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    return o


def posthoc(d, start=30):
    """descriptive only: F1-extra rule (= repeat last pb) by halves and calendar year; exact Binomial(1/7) upper tails"""
    def tail(k, n, p=1 / 7):
        return float(sum(comb(n, i) * (p ** i) * ((1 - p) ** (n - i)) for i in range(k, n + 1)))
    rep = [(d[t]['date'], int(d[t]['pb'] == d[t - 1]['pb'])) for t in range(start, len(d))]
    n = len(rep); h = n // 2
    a = sum(x for _, x in rep[:h]); b = sum(x for _, x in rep[h:])
    out = {'extra_repeat_first_half': [a, h, tail(a, h)], 'extra_repeat_second_half': [b, n - h, tail(b, n - h)],
           'split_date': rep[h][0]}
    for y in ['2024', '2025', '2026']:
        r = [x for dt, x in rep if dt[:4] == y]; out['extra_repeat_' + y] = [sum(r), len(r)]
    return out


def run_eval():
    from harness3 import evaluate, load
    P = json.load(open(TUNE_PATH))
    F1, F2, F3 = make_formulas(P)
    b = P['F1']['beta']
    defs = {
        'F1': ('Trajectory-of-order transfer: logit over 7 cross-draw features in normalised drum coordinate (early/late repeat of '
               'draw t-1, Gaussian sigma=0.06 proximity to first ball, last ball, linear trajectory extrapolation 2u(o_k)-u(o_k-1), '
               'mean proximity to previous set, repeat of t-2); beta fit by IRLS on all EM+VAN draws, frozen: '
               + ', '.join('%.4f' % v for v in b) + '; top-6 by score. Extra: EM consecutive-extra lift category "%s" applied to last pb.'
               % P['F1']['extra_cat']),
        'F2': ('Calendar-time ball-wear drift: per-number local-linear WLS of indicator on date, weights 2^(-(T-tau)/H), level at T; '
               'H=%d d, sign %+d chosen on EM+VAN walk-forward (grid 5x2); top-6. Extra: same on pb 1..7 (draws >= 2024-09-01).'
               % (P['F2']['H'], P['F2']['s'])),
        'F3': ('Drum-neighbour loading field: Nadaraya-Watson Gaussian smoothing over number index (h=%d balls of 27) of %s-weighted '
               'all-history counts, sign %+d, chosen on EM+VAN walk-forward (grid 3x2x2); top-6. Extra: same smoothing on pb 1..7.'
               % (P['F3']['h_norm'], P['F3']['mode'], P['F3']['s'])),
    }
    out = []
    for name, f in [('F1', F1), ('F2', F2), ('F3', F3)]:
        r = evaluate(f, 'E1_' + name); r['definition'] = defs[name]; out.append(py(r))
        print(name, {k: r[k] for k in ['mean_hits', 'p_main', 'extra_correct', 'extra_n', 'p_extra', 'hist']})
    d = load()
    pr = F1(d, '2026-11-30')
    others = {'F2': py(F2(d, '2026-11-30')), 'F3': py(F3(d, '2026-11-30'))}
    res = {'id': 'E1', 'science': 'physics of the ball machine: mixing dynamics and ball-set effects (order trajectory transfer '
                                   'from EM/VAN, ball-wear drift, drum-neighbour loading field)',
           'formulas': out,
           'prediction_30_11': {'main': [int(x) for x in pr['main']], 'extra': int(pr['extra']), 'formula': 'F1'},
           'other_predictions_30_11': others,
           'posthoc_not_preregistered': posthoc(d)}
    json.dump(py(res), open(os.path.join(HERE, 'E1.json'), 'w'), indent=1, ensure_ascii=False)
    print('prediction F1:', pr, 'others:', others)


if __name__ == '__main__':
    if sys.argv[1:] == ['tune']:
        r = tune()
        print(json.dumps({k: r[k] for k in ['F1', 'F2', 'F3']}, indent=1))
        print('F2 grid:'); [print(x) for x in r['F2_grid']]
        print('F3 grid:'); [print(x) for x in r['F3_grid']]
    elif sys.argv[1:] == ['eval']:
        run_eval()
