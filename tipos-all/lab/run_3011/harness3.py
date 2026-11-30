"""Walk-forward harness for Extra výplata PREDICTION formulas (30.11.2026).
A formula is f(past, date) -> dict {'main': 6 numbers in 1..27, 'extra': int 1..7 or None}
  past = EV draws strictly before the evaluated one (oldest first; fields date, day, main, order, pb, bets, tiers)
  date = the evaluated draw's date (known in advance).
evaluate(f, name) walks forward from draw START and returns exact one-sided p-values for MORE hits than chance:
  p_main  (primary): sum of main hits over draws, null = hypergeometric(27, 6, 6) per draw, exact convolution;
  p_extra (secondary): # of correct extra numbers over draws dated >= 2024-10-01 (extra drawn from 1..7), null Binomial(1/7).
Usage: import sys; sys.path.insert(0, '/home/user/Mobil/tipos-all/lab/run_3011'); from harness3 import evaluate, load
"""
import json, os
import numpy as np
from math import comb
HERE = os.path.dirname(os.path.abspath(__file__))
START = 30
def load(): return json.load(open(os.path.join(HERE, 'data', 'ev172.json')))
PMF = np.array([comb(6, k) * comb(21, 6 - k) for k in range(7)], float) / comb(27, 6)
def evaluate(f, name, start=START):
    d = load(); hits = []; ex_n = ex_ok = 0
    for t in range(start, len(d)):
        out = f(d[:t], d[t]['date']); m = set(int(x) for x in out['main'])
        assert len(m) == 6 and all(1 <= x <= 27 for x in m), (name, t, m)
        hits.append(len(m & set(d[t]['main'])))
        e = out.get('extra')
        if e is not None and d[t]['date'] >= '2024-10-01':
            ex_n += 1; ex_ok += int(int(e) == d[t]['pb'])
    hits = np.array(hits); n = len(hits); S = int(hits.sum())
    s = np.array([1.0])
    for _ in range(n): s = np.convolve(s, PMF)
    p_main = float(s[S:].sum())
    p_extra = None
    if ex_n:
        k = np.arange(ex_n + 1); b = np.array([comb(ex_n, int(i)) for i in k], float) * (1/7) ** k * (6/7) ** (ex_n - k)
        p_extra = float(b[ex_ok:].sum())
    return {'rule': name, 'n': n, 'mean_hits': S / n, 'expected': 6 * 6 / 27, 'p_main': p_main,
            'hits_ge3': int((hits >= 3).sum()), 'expected_ge3': n * float(PMF[3:].sum()),
            'extra_n': ex_n, 'extra_correct': ex_ok, 'p_extra': p_extra, 'hist': np.bincount(hits, minlength=7).tolist()}
