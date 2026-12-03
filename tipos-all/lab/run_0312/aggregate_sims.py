"""Aggregate agents/D*.json: number frequencies over all sims, chi-square vs uniform (Monte-Carlo p), chaos summary, two disjoint fields."""
import json, glob, os, random
from collections import Counter
HERE = os.path.dirname(os.path.abspath(__file__))
sims = []; chaos = []
for f in sorted(glob.glob(os.path.join(HERE, 'agents', 'D*.json')), key=lambda x: int(os.path.basename(x)[1:-5]) if os.path.basename(x)[1:-5].isdigit() else 99):
    j = json.load(open(f)); sims += [(j['id'], s) for s in j['sims']]
    c = j.get('chaos_check') or {}
    if c: chaos.append((j['id'], c.get('base'), c.get('perturbed')))
n = len(sims); cm = Counter(x for _, s in sims for x in s['main']); ce = Counter(s['extra'] for _, s in sims)
exp = 6 * n / 27
chi = sum((cm.get(i, 0) - exp) ** 2 / exp for i in range(1, 28))
R = random.Random(1); ge = 0
for _ in range(20000):
    c = Counter(x for _ in range(n) for x in R.sample(range(1, 28), 6)); ge += sum((c.get(i, 0) - exp) ** 2 / exp for i in range(1, 28)) >= chi
rank = sorted(range(1, 28), key=lambda i: (-cm.get(i, 0), i))
erank = sorted(range(1, 8), key=lambda i: (-ce.get(i, 0), i))
print(f'sims {n} from {len({a for a, _ in sims})} agents; expected per number {exp:.1f}')
print('main counts:', [(i, cm.get(i, 0)) for i in rank])
print('extra counts:', [(i, ce.get(i, 0)) for i in erank])
print(f'chi2 = {chi:.1f} (df 26), Monte-Carlo p = {(ge + 1) / 20001:.3f}')
changed = sum(1 for _, b, p in chaos if b and p and (b.get('main') != p.get('main')))
print(f'chaos checks: {len(chaos)}, changed by 1e-9 m perturbation: {changed}')
F1, F2 = sorted(rank[:6]), sorted(rank[6:12])
print('field 1', F1, '+', erank[0], '| field 2', F2, '+', erank[1])
json.dump({'n_sims': n, 'main_counts': {i: cm.get(i, 0) for i in range(1, 28)}, 'extra_counts': {i: ce.get(i, 0) for i in range(1, 8)},
           'chi2': chi, 'p_uniform': (ge + 1) / 20001, 'chaos': chaos, 'field1': [F1, erank[0]], 'field2': [F2, erank[1]]},
          open(os.path.join(HERE, 'aggregate_sims.json'), 'w'), indent=1)
