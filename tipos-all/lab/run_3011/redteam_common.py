"""Red-team helpers (run_3011): exact hypergeometric segment p-values, binomial p, Fisher-noncentral mapping."""
import json, os
import numpy as np
from math import comb, sqrt
HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, 'data')

def load(name): return json.load(open(os.path.join(DATA, name)))

def pmf_hits(N, K):
    return np.array([comb(K, k) * comb(N - K, K - k) for k in range(K + 1)], float) / comb(N, K)

def exact_p_upper(hits, N=27, K=6):
    """P(sum of n iid hypergeometric(N,K,K) >= observed sum)."""
    hits = np.asarray(hits, int); n = len(hits)
    if n == 0: return None
    P = pmf_hits(N, K); s = np.array([1.0])
    for _ in range(n): s = np.convolve(s, P)
    return float(s[int(hits.sum()):].sum())

def seg_stats(hits, N=27, K=6):
    hits = np.asarray(hits, int); n = len(hits)
    if n == 0: return {'n': 0}
    P = pmf_hits(N, K); mu = float((np.arange(K + 1) * P).sum()); var = float((np.arange(K + 1) ** 2 * P).sum() - mu ** 2)
    m = float(hits.mean()); se = sqrt(var / n)
    return {'n': n, 'mean': m, 'expected': mu, 'z': (m - mu) / se, 'ci95_mean': [m - 1.96 * se, m + 1.96 * se],
            'p_exact_upper': exact_p_upper(hits, N, K), 'ge3': int((hits >= 3).sum()), 'ge3_expected': n * float(P[3:].sum()) if K >= 3 else None}

def binom_p_upper(k, n, p):
    return float(sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1)))

def clopper_pearson(k, n, alpha=0.05):
    """exact CI by bisection on the binomial tails (no scipy)."""
    def cdf(x, p): return sum(comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(0, x + 1))
    def solve(f, lo=0.0, hi=1.0):
        for _ in range(60):
            mid = (lo + hi) / 2
            if f(mid): hi = mid
            else: lo = mid
        return (lo + hi) / 2
    lo = 0.0 if k == 0 else solve(lambda p: 1 - cdf(k - 1, p) >= alpha / 2)
    hi = 1.0 if k == n else solve(lambda p: cdf(k, p) <= alpha / 2)
    return [lo, hi]

def fisher_nc(omega, N=27, K=6):
    """Fisher noncentral hypergeometric: hits distribution if my K numbers have odds ratio omega."""
    w = np.array([comb(K, k) * comb(N - K, K - k) * omega ** k for k in range(K + 1)], float)
    return w / w.sum()

def omega_for_mean(m, N=27, K=6):
    lo, hi = 1e-3, 1e3
    for _ in range(200):
        mid = sqrt(lo * hi); mm = float((np.arange(K + 1) * fisher_nc(mid, N, K)).sum())
        if mm < m: lo = mid
        else: hi = mid
    return sqrt(lo * hi)

def tolist(o):
    if isinstance(o, dict): return {str(k): tolist(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [tolist(v) for v in o]
    if isinstance(o, np.generic): return o.item()
    if isinstance(o, np.ndarray): return tolist(o.tolist())
    return o

SEGMENTS = [('a_lt_2025-11-01', '0000', '2025-10-31'), ('b_2025-11-01..2026-07-29', '2025-11-01', '2026-07-29'),
            ('c_2026-07-30..2026-11-26', '2026-07-30', '2026-11-26'), ('d_from_2026-04_MonThu', '2026-04-01', '9999'),
            ('post_2025-11-01_all', '2025-11-01', '9999'), ('new_since_first_hot_analysis_ge_2026-11-03', '2026-11-03', '9999'),
            ('ALL_t>=30', '0000', '9999')]
