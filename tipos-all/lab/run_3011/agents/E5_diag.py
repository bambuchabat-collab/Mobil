"""E5 post-hoc diagnostics (run AFTER E5.py; formulas unchanged). Adds 'posthoc_diagnostics' to agents/E5.json:
leak tests for F3 (fresh state, garbage future), null calibration of F3 on 30 synthetic uniform datasets,
per-expert / per-period / per-weekday breakdown, extra-number repeat rate. Run: python3 -I agents/E5_diag.py"""
import sys, os, json, copy
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.dirname(HERE))
import numpy as np
import E5, harness3
real = harness3.load(); d = real
games, _, _ = E5.other_games(); E5.GB0, E5.RN0, _ = E5.pretrain(games, 1.0)
def clear(): E5.S_CACHE.clear(); E5.CTW_STATE.clear()
out = {}
# 1) F3 walk-forward hits, fresh state + garbage-future identity
clear(); hits = []; preds = {}
for t in range(30, len(d)):
    o = E5.F3(d[:t], d[t]['date']); preds[t] = o; hits.append(len(set(o['main']) & set(d[t]['main'])))
hits = np.array(hits); ev = np.arange(30, len(d)); dates = [x['date'] for x in d]; days = [x['day'] for x in d]
rng = np.random.default_rng(7); ok = True
for t in (30, 55, 90, 131, 171):
    clear(); fake = copy.deepcopy(d)
    for u in range(t, len(fake)):
        m = rng.choice(27, 6, replace=False) + 1; fake[u]['main'] = sorted(int(x) for x in m); fake[u]['order'] = [int(x) for x in m]; fake[u]['pb'] = int(rng.integers(1, 8))
    ok &= (E5.F3(fake[:t], d[t]['date']) == preds[t])
out['F3_fresh_state_and_garbage_future_identical'] = bool(ok)
sd1 = np.sqrt(6 * (6 / 27) * (21 / 27) * (21 / 26)); z = lambda h: float((np.mean(h) - 4 / 3) / (sd1 / np.sqrt(len(h))))
q = np.array_split(np.arange(len(ev)), 4)
mon = np.array([days[t] == 'Pondelok' for t in ev])
out['F3_by_half'] = [float(hits[:71].mean()), float(hits[71:].mean())]
out['F3_by_quarter'] = [{'from': dates[ev[i[0]]], 'n': int(len(i)), 'mean_hits': float(hits[i].mean()), 'z': z(hits[i])} for i in q]
out['F3_monday'] = {'n': int(mon.sum()), 'mean_hits': float(hits[mon].mean()), 'z': z(hits[mon])}
out['F3_thursday'] = {'n': int((~mon).sum()), 'mean_hits': float(hits[~mon].mean()), 'z': z(hits[~mon])}
# 2) per-expert walk-forward (library members, NOT formulas)
Xm, om = E5.ev_main(d); Fm = E5.build_features(Xm, om, 6); T = len(d)
S = E5.expert_pass(Xm, om, Fm, 6, dates + ['2026-11-30'], 'main')
tick = np.argsort(-(S[:T] + E5.tiekey(27)), axis=-1, kind='stable')[:, :, :6]
H = np.take_along_axis(np.broadcast_to(Xm[:, None, :], (T, E5.E, 27)), tick, axis=2).sum(2)
out['experts_t_ge_30'] = {E5.EXPERTS[j]: {'mean_hits': float(H[ev, j].mean()), 'z': z(H[ev, j]),
    'by_year': {y: float(H[[t for t in ev if dates[t].startswith(y)], j].mean()) for y in ('2024', '2025', '2026')}}
    for j in np.argsort(-H[ev].mean(0))}
# 3) frequency bias and extra repeat
X = Xm; f = X.sum(0); Ef = T * 6 / 27; chi = float(((f - Ef) ** 2 / Ef).sum()); r2 = np.random.default_rng(99); sims = []
for _ in range(2000):
    ff = np.zeros(27)
    for u in range(T): ff[r2.choice(27, 6, replace=False)] += 1
    sims.append(((ff - Ef) ** 2 / Ef).sum())
out['ev_freq_chi2'] = {'chi2': chi, 'mc_p': float((np.array(sims) >= chi).mean()), 'corr_half1_half2': float(np.corrcoef(X[:86].sum(0), X[86:].sum(0))[0, 1])}
s = [x for x in d if x['date'] >= '2024-10-01']; rep = [s[i]['pb'] == s[i - 1]['pb'] for i in range(1, len(s))]; hf = len(s) // 2
out['extra_repeat_last'] = {'n': len(rep), 'repeats': int(sum(rep)), 'rate': float(np.mean(rep)), 'null': 1 / 7,
    'rate_first_half': float(np.mean(rep[:hf - 1])), 'rate_second_half': float(np.mean(rep[hf - 1:]))}
# 4) null calibration of F3 on synthetic uniform draws (real dates)
rs = np.random.default_rng(2024); pm = []
for rep_ in range(30):
    syn = copy.deepcopy(real)
    for dr in syn:
        m = rs.choice(27, 6, replace=False) + 1; dr['main'] = sorted(int(x) for x in m); dr['order'] = [int(x) for x in m]
        dr['pb'] = int(rs.integers(1, 5 if dr['date'] < '2024-09-01' else 8))
    harness3.load = lambda syn=syn: syn; clear()
    r = harness3.evaluate(E5.F3, 'null'); pm.append([r['p_main'], r['p_extra'], r['mean_hits']])
harness3.load = lambda: real
pm = np.array(pm)
out['F3_null_calibration_30_synthetic'] = {'p_main_sorted': np.sort(pm[:, 0]).tolist(), 'frac_p_main_lt_05': float((pm[:, 0] < .05).mean()),
    'frac_p_extra_lt_05': float((pm[:, 1] < .05).mean()), 'mean_hits': float(pm[:, 2].mean())}
J = json.load(open(os.path.join(HERE, 'E5.json'))); J['posthoc_diagnostics'] = E5.tolist(out)
json.dump(J, open(os.path.join(HERE, 'E5.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps({k: v for k, v in out.items() if k != 'experts_t_ge_30'}, indent=1))
