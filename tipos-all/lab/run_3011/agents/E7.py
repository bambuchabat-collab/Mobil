"""E7 — SYSTEMS ANALYSIS / CROSS-GAME SIGNALS: previous-day studio carry-over into Extra výplata.
Pre-registration: agents/E7_prereg.md. Run: python3 -I agents/E7.py
Other-game draws are used only if their date < EV date (strictly; same-day draws never used).
Data: data/van415.json, data/em.json, agents/E7_data.json (Loto 5 z 35 2023-12..2026-11, VAN 28-29.11, EM 28.11;
downloaded from tipos.sk 30.11.2026, cross-checked with existing files: 0 mismatches)."""
import sys, os, json, bisect
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
sys.path.insert(0, LAB)
from harness3 import evaluate, load

X = json.load(open(os.path.join(HERE, 'E7_data.json')))
VAN = sorted(json.load(open(os.path.join(LAB, 'data', 'van415.json'))) + X['van_extra'], key=lambda r: r['date'])
EM = sorted(json.load(open(os.path.join(LAB, 'data', 'em.json'))) + X['em_extra'], key=lambda r: r['date'])
L535 = sorted(X['l535'], key=lambda r: r['date'])
for G in (VAN, EM, L535):
    ds = [r['date'] for r in G]; assert len(ds) == len(set(ds)), 'duplicate dates'
VD, ED, LD = [r['date'] for r in VAN], [r['date'] for r in EM], [r['date'] for r in L535]

def before(G, Gd, date, k):
    """the k most recent draws of game G with date < `date`, newest first"""
    i = bisect.bisect_left(Gd, date)
    return G[max(0, i - k):i][::-1]

def f1(past, date):
    W = before(VAN, VD, date, 3)
    if not W:
        rng = np.random.default_rng([3011, 7, len(past)])
        return {'main': [int(x) for x in rng.choice(np.arange(1, 28), 6, replace=False)], 'extra': int(rng.integers(1, 8))}
    w = [3, 2, 1][:len(W)]
    pos = [{x: i for i, x in enumerate(r['order'])} for r in W]
    def key(x):
        s = sum(wj for wj, p in zip(w, pos) if x in p)
        return (-s, *[p.get(x, 99) for p in pos], x)
    rank = sorted(range(1, 23), key=key)
    return {'main': rank[:6], 'extra': [x for x in rank if x <= 7][0]}

def walk(W, lim, n):
    out = []
    for r in W:
        for x in r['order']:
            if x <= lim and x not in out:
                out.append(x)
                if len(out) == n: return out
    return out

def f2(past, date):
    W = before(EM, ED, date, 60)
    return {'main': walk(W, 27, 6), 'extra': int(W[0]['extra'])}

def f3(past, date):
    W = before(L535, LD, date, 60)
    e = walk(W, 7, 1)
    return {'main': walk(W, 27, 6), 'extra': e[0] if e else 1}

DEF = {
 'F1': 'PRIMARY. VAN previous-3-days carry-over: V1..V3 = 3 most recent VAN draws dated < D (D-1, D-2, D-3), weights 3,2,1; '
       'score(x)=sum w_j*[x in Vj], x in 1..22; rank by (-score, drawing position in V1, V2, V3 (99 if absent), x); '
       'main = top 6, extra = top-ranked x<=7. No VAN before D (EV <= 2025-10-06): seeded random fallback default_rng([3011,7,len(past)]).',
 'F2': 'Euromiliony previous draw (Sat for Monday EV, Tue for Thursday EV): walk EM draws dated < D newest first in drawing order, '
       'take first 6 distinct numbers <= 27; extra = EM extra (1..6) of newest EM draw dated < D.',
 'F3': 'Loto 5 z 35 previous draw (D-1: Sun for Monday EV, Wed for Thursday EV): walk L535 draws dated < D newest first in drawing order, '
       'take first 6 distinct numbers <= 27; extra = first number <= 7 met in the same walk (1 if none).',
}

def hits_list(f, start=30):
    d = load()
    return [len(set(f(d[:t], d[t]['date'])['main']) & set(d[t]['main'])) for t in range(start, len(d))]

def clean(o):
    if isinstance(o, dict): return {k: clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [clean(v) for v in o]
    if isinstance(o, np.integer): return int(o)
    if isinstance(o, np.floating): return float(o)
    return o

if __name__ == '__main__':
    d = load()
    # leakage self-check: every other-game draw used for EV draw t is dated strictly before d[t]['date']
    for t in range(len(d)):
        D = d[t]['date']
        assert all(r['date'] < D for r in before(VAN, VD, D, 3) + before(EM, ED, D, 60) + before(L535, LD, D, 60))
    res = []
    for name, f in (('F1', f1), ('F2', f2), ('F3', f3)):
        r = evaluate(f, 'E7_' + name); r['definition'] = DEF[name]
        h = np.array(hits_list(f)); n = len(h)
        r['diag_half_means'] = [float(h[:n // 2].mean()), float(h[n // 2:].mean())]
        if name == 'F1':
            t0 = next(t for t in range(len(d)) if d[t]['date'] > VAN[0]['date'])
            sub = evaluate(f, 'E7_F1_covered', start=t0)
            r['diag_van_covered_subset'] = {k: sub[k] for k in ('n', 'mean_hits', 'p_main', 'extra_n', 'extra_correct', 'p_extra', 'hist')}
            r['diag_van_covered_subset']['first_date'] = d[t0]['date']
        res.append(r)
        print(name, {k: r[k] for k in ('n', 'mean_hits', 'p_main', 'hits_ge3', 'expected_ge3', 'extra_n', 'extra_correct', 'p_extra', 'hist')},
              'halves', r['diag_half_means'], r.get('diag_van_covered_subset', ''))
    D = '2026-11-30'
    preds = {n: f(d, D) for n, f in (('F1', f1), ('F2', f2), ('F3', f3))}
    print('inputs 30.11: VAN', [(r['date'], r['order']) for r in before(VAN, VD, D, 3)],
          'EM', before(EM, ED, D, 1)[0]['date'], 'L535', before(L535, LD, D, 1)[0]['date'])
    print('predictions 30.11', preds)
    out = {'id': 'E7', 'science': 'SYSTEMS ANALYSIS / CROSS-GAME SIGNALS (previous-day studio carry-over: VAN, Euromiliony, Loto 5 z 35 -> EV)',
           'formulas': res,
           'prediction_30_11': {'main': sorted(preds['F1']['main']), 'extra': preds['F1']['extra'], 'formula': 'F1'},
           'other_predictions_30_11': {k: {'main': sorted(v['main']), 'extra': v['extra']} for k, v in preds.items() if k != 'F1'},
           'inputs_30_11': {'VAN': [r['date'] for r in before(VAN, VD, D, 3)], 'EM': before(EM, ED, D, 1)[0]['date'],
                            'L535': before(L535, LD, D, 1)[0]['date']}}
    json.dump(clean(out), open(os.path.join(HERE, 'E7.json'), 'w'), ensure_ascii=False, indent=1)
