"""Red team A: E5_F3 leak tests, single-pass reproduction, temporal stability vs plain frequency rules.
Run: python3 -I lab/run_3011/redteam_a_e5.py   (numpy only, seeds fixed). Writes redteam_a.json."""
import sys, os, json, copy, time
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'agents'))
import numpy as np
import E5
from redteam_common import seg_stats, SEGMENTS, tolist, exact_p_upper
t0 = time.time()
def log(*a): print(f'[{time.time()-t0:6.1f}s]', *a, flush=True)
d = json.load(open(os.path.join(HERE, 'data', 'ev172.json'))); T = len(d); START = 30
dates = [x['date'] for x in d]
games, _, _ = E5.other_games(); E5.GB0, E5.RN0, _ = E5.pretrain(games, 1.0); log('pretrained')
def clear(): E5.S_CACHE.clear(); E5.CTW_STATE.clear()
out = {}

# 1) sequential (harness-order) run on real data, warm state like evaluate()
clear(); preds = {}
for t in range(START, T): preds[t] = E5.F3(d[:t], d[t]['date'])
hits = np.array([len(set(preds[t]['main']) & set(d[t]['main'])) for t in range(START, T)])
out['reproduced_mean_hits'] = float(hits.mean()); out['reproduced_p_main'] = exact_p_upper(hits)
log('sequential run', hits.mean())
# today's ticket from all 172 draws
pred_today = E5.F3(d, '2026-11-30'); out['F3_today'] = pred_today
out['F3_today_weights_top'] = sorted(((n, float(w)) for n, w in zip(E5.EXPERTS, E5.LAST_W['main'])), key=lambda x: -x[1])[:10]

# 2) perturbation test: replace draws >= tc with random, rerun sequentially from a FRESH state,
#    predictions for t <= tc must be identical (state/caches cannot carry future info)
rng = np.random.default_rng(301130); pert = []
for tc in (45, 88, 131, 160):
    fake = copy.deepcopy(d)
    for u in range(tc, T):
        m = rng.choice(27, 6, replace=False) + 1
        fake[u]['main'] = sorted(int(x) for x in m); fake[u]['order'] = [int(x) for x in m]; fake[u]['pb'] = int(rng.integers(1, 8))
    clear(); same = True
    for t in range(START, tc + 1):
        same &= (E5.F3(fake[:t], d[t]['date']) == preds[t])
    # warm-state variant: after a full pass over the FAKE future, recompute selected real prefixes
    for t in range(tc + 1, T): E5.F3(fake[:t], fake[t]['date'])
    warm_same = all(E5.F3(d[:t], d[t]['date']) == preds[t] for t in sorted(set([START, tc // 2 + 15, tc])))
    pert.append({'cut': tc, 'cut_date': dates[tc], 'identical_t_le_cut_fresh': bool(same), 'identical_after_fake_warm_cache': bool(warm_same)})
    log('perturb', pert[-1])
out['perturbation_tests'] = pert

# 3) single-pass expert matrix on the full history (row s uses X[:s] and date[s]) -> per-expert hits
clear()
Xm, om = E5.ev_main(d); Fm = E5.build_features(Xm, om, 6)
S = E5.expert_pass(Xm, om, Fm, 6, dates + ['2026-11-30'], 'main')
tk = E5.tiekey(27)
tick = np.argsort(-(S[:T] + tk), axis=-1, kind='stable')[:, :, :6]
H = np.take_along_axis(np.broadcast_to(Xm[:, None, :], (T, E5.E, 27)), tick, axis=2).sum(2)  # (T, E)
# single-pass Hedge must reproduce the sequential predictions
sp_same = True; sp_hits = []
for t in range(START, T):
    vm, wm, Lm = E5.hedge(S[:t + 1], Xm[:t], 6, E5.ETA_M)
    tk6 = sorted(int(i) + 1 for i in E5.topk(vm, 6)); sp_same &= (tk6 == preds[t]['main'])
out['single_pass_equals_sequential'] = bool(sp_same)

# extra plain rules: hot_30, last-N for several N (no snooping), all-history top-6 (E6_F1-like)
def hotN(W):
    h = []
    for t in range(START, T):
        c = Xm[max(0, t - W):t].sum(0) if W else Xm[:t].sum(0)
        h.append(int(Xm[t, E5.topk(c, 6)].sum()))
    return np.array(h)
rules = {'E5_F3_hedge': hits, 'hot_all(top6 all-history)': hotN(0)}
for W in (5, 10, 20, 30, 52, 80):
    rules[f'hot_last{W}'] = hotN(W)
rules['mixed_formula_0.5/0.35/0.15'] = H[START:, E5.EXPERTS.index('mixed_formula')]
rules['ewma_h30'] = H[START:, E5.EXPERTS.index('ewma_h30')]
rules['cold_all'] = H[START:, E5.EXPERTS.index('cold_all')]
# Hedge restricted to the library WITHOUT the frequency family (does anything else carry signal?)
freq_family = ['hot_all', 'hot_52', 'hot_20', 'hot_10', 'hot_5', 'mixed_formula', 'ewma_h3', 'ewma_h10', 'ewma_h30',
               'logreg_ev', 'gbdt_zero', 'ranknet_zero', 'ctw', 'markov', 'order_weighted', 'cold_all', 'cold_20', 'cold_10']
keep = [j for j, n in enumerate(E5.EXPERTS) if n not in freq_family]
def hedge_sub(cols, eta):
    h = []
    for t in range(START, T):
        Ssub = S[:t + 1, cols]; R0 = 5
        tick2 = np.argsort(-(Ssub[R0:t] + tk), axis=-1, kind='stable')[:, :, :6]
        hh = np.take_along_axis(np.broadcast_to(Xm[R0:t, None, :], (t - R0, len(cols), 27)), tick2, axis=2).sum(2)
        L = (1 - hh / 6).sum(0); lw = -eta * L; w = np.exp(lw - lw.max()); w /= w.sum()
        vote = np.zeros(27)
        for k, j in enumerate(cols): vote[E5.topk(S[t, j], 6)] += w[k]
        h.append(int(Xm[t, E5.topk(vote, 6)].sum()))
    return np.array(h)
rules['hedge_without_frequency_family'] = hedge_sub(keep, np.sqrt(8 * np.log(len(keep)) / 167))
only_hot = [E5.EXPERTS.index(n) for n in ['hot_all', 'hot_52', 'hot_20', 'mixed_formula', 'ewma_h30', 'ewma_h10']]
rules['hedge_only_6_hot_experts'] = hedge_sub(only_hot, np.sqrt(8 * np.log(6) / 167))
log('rules done')

ev_dates = dates[START:]
def segs(h):
    res = {}
    for name, lo, hi in SEGMENTS:
        idx = [i for i, x in enumerate(ev_dates) if lo <= x <= hi]
        res[name] = seg_stats(h[idx])
    return res
out['segments'] = {k: segs(v) for k, v in rules.items()}
# per-expert full-period and segment summary for the 10 highest-weight experts and all frequency experts
expert_seg = {}
for j, n in enumerate(E5.EXPERTS):
    expert_seg[n] = {s: {'mean': v['mean'], 'p': v['p_exact_upper'], 'n': v['n']} for s, v in segs(H[START:, j]).items()}
out['experts_by_segment'] = expert_seg
# best single expert in hindsight over 36 and its p (selection effect illustration)
allp = {n: expert_seg[n]['ALL_t>=30']['p'] for n in E5.EXPERTS}
out['best_expert_hindsight'] = sorted(allp.items(), key=lambda x: x[1])[:6]
# F3 per-draw hits with dates (last 20)
out['F3_last20'] = [{'date': dates[t], 'ticket': preds[t]['main'], 'drawn': d[t]['main'], 'hits': int(hits[t - START])} for t in range(T - 20, T)]
# rolling 36-draw mean of F3 hits
roll = [float(hits[i:i + 36].mean()) for i in range(0, len(hits) - 35, 6)]
out['F3_rolling36_mean_every6'] = [{'from': ev_dates[i * 6], 'mean': r} for i, r in enumerate(roll)]
out['runtime_s'] = time.time() - t0
json.dump(tolist(out), open(os.path.join(HERE, 'redteam_a.json'), 'w'), ensure_ascii=False, indent=1)
for k, v in out['segments'].items():
    print(f'{k:34}', ' | '.join(f"{s[:6]} n{x['n']} m{x['mean']:.3f} p{x['p_exact_upper']:.4f}" for s, x in v.items()))
log('done', out['perturbation_tests'], out['single_pass_equals_sequential'], out['F3_today'])
