"""Red team D: is there a persistent ball bias? Frequency correlation between eras, permutation p (fixed seed).
Run: python3 -I lab/run_3011/redteam_d_freq.py -> redteam_d.json"""
import sys, os, json
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from redteam_common import tolist
d = json.load(open(os.path.join(HERE, 'data', 'ev172.json')))
X = np.zeros((len(d), 27))
for u, x in enumerate(d): X[u, np.array(x['main']) - 1] = 1
dates = np.array([x['date'] for x in d])
rng = np.random.default_rng(3011)
def corr_test(m1, m2, R=20000):
    f1 = X[m1].sum(0); f2 = X[m2].sum(0); c = float(np.corrcoef(f1, f2)[0, 1]); n1, n2 = m1.sum(), m2.sum(); sims = []
    for _ in range(R // 10):
        g1 = np.zeros(27); g2 = np.zeros(27)
        for _ in range(n1): g1[rng.choice(27, 6, replace=False)] += 1
        for _ in range(n2): g2[rng.choice(27, 6, replace=False)] += 1
        sims.append(np.corrcoef(g1, g2)[0, 1])
    sims = np.array(sims)
    return {'n1': int(n1), 'n2': int(n2), 'corr': c, 'p_upper_MC': float((1 + (sims >= c).sum()) / (1 + len(sims))),
            'top6_era1': (np.argsort(-f1, kind='stable')[:6] + 1).tolist(), 'top6_era2': (np.argsort(-f2, kind='stable')[:6] + 1).tolist()}
out = {'pre_2025-11_vs_post': corr_test(dates < '2025-11-01', dates >= '2025-11-01'),
       'pre_2026-04_vs_MonThu_era': corr_test(dates < '2026-04-01', dates >= '2026-04-01'),
       'b_vs_c': corr_test((dates >= '2025-11-01') & (dates < '2026-07-30'), dates >= '2026-07-30')}
f = X.sum(0); out['all_history_freq_top'] = sorted(((int(i + 1), int(f[i])) for i in range(27)), key=lambda x: -x[1])[:8]
out['formula_ticket_freq'] = {n: int(f[n - 1]) for n in (7, 11, 16, 19, 20, 26)}
out['expected_per_number'] = len(d) * 6 / 27
json.dump(tolist(out), open(os.path.join(HERE, 'redteam_d.json'), 'w'), indent=1)
print(json.dumps(tolist(out), indent=1))
