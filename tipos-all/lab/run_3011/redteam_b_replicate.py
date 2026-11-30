"""Red team B: replicate the E5_F3 procedure (online Hedge, same library, same eta formula, rounds from 5,
walk-forward from draw 30) on Euromilióny (7 of 33) and Všetko alebo nič (11 of 22).
gbdt_zero / ranknet_zero are DROPPED here: they were pretrained on the full EM+VAN histories (in-sample for these games).
Run: python3 -I lab/run_3011/redteam_b_replicate.py  -> redteam_b.json"""
import sys, os, json, time, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(HERE, 'agents'))
import numpy as np
import E5
from redteam_common import seg_stats, tolist, exact_p_upper
t0 = time.time()
def log(*a): print(f'[{time.time()-t0:6.1f}s]', *a, flush=True)
class Dummy:
    def binize(self, f): return f
    def margin(self, B): return np.zeros(len(B))
E5.GB0 = Dummy(); E5.RN0 = None; E5.rn_score = lambda w, F: np.zeros(F.shape[:-1])
DROP = ['gbdt_zero', 'ranknet_zero']
cols = [j for j, n in enumerate(E5.EXPERTS) if n not in DROP]
START = 30

def run_game(name, draws, N, K):
    X, o = E5.seq_from(draws, 'main', N, K, 'order'); T = len(X); dates = [x['date'] for x in draws]
    F = E5.build_features(X, o, K)
    S = E5.expert_pass(X, o, F, K, dates + ['2099-01-01'], name)[:, cols]
    E = len(cols); tk = E5.tiekey(N)
    tick = np.argsort(-(S[:T] + tk), axis=-1, kind='stable')[:, :, :K]
    H = np.take_along_axis(np.broadcast_to(X[:, None, :], (T, E, N)), tick, axis=2).sum(2)   # (T, E) expert hits
    res = {}
    for label, eta in (('eta_as_EV_sqrt(8lnE/167)', math.sqrt(8 * math.log(E) / 167)),
                       ('eta_horizon_T', math.sqrt(8 * math.log(E) / T))):
        L = np.zeros(E); h = []; R0 = 5
        for t in range(T):
            if t >= START:
                lw = -eta * L; w = np.exp(lw - lw.max()); w /= w.sum()
                vote = np.zeros(N)
                for k in range(E): vote[tick[t, k]] += w[k]
                h.append(int(X[t, E5.topk(vote, K)].sum()))
            if t >= R0: L += 1 - H[t] / K
        h = np.array(h)
        thirds = np.array_split(np.arange(len(h)), 3)
        res[label] = {'all': seg_stats(h, N, K), 'thirds': [dict(seg_stats(h[i], N, K), **{'from': dates[START + i[0]], 'to': dates[START + i[-1]]}) for i in thirds],
                      'by_year': {y: seg_stats(h[[i for i in range(len(h)) if dates[START + i].startswith(y)]], N, K)
                                  for y in sorted(set(x[:4] for x in dates[START:]))}}
    # plain frequency rules for reference
    ref = {}
    for nm in ('hot_all', 'hot_52', 'hot_20', 'mixed_formula', 'ewma_h30', 'cold_all'):
        j = [E5.EXPERTS[c] for c in cols].index(nm); hh = H[START:, j]
        thirds = np.array_split(np.arange(len(hh)), 3)
        ref[nm] = {'all': seg_stats(hh, N, K), 'thirds_p': [seg_stats(hh[i], N, K)['p_exact_upper'] for i in thirds]}
    # best expert in hindsight
    allp = sorted(((E5.EXPERTS[c], exact_p_upper(H[START:, k], N, K)) for k, c in enumerate(cols)), key=lambda x: x[1])[:5]
    log(name, {k: (v['all']['mean'], v['all']['expected'], v['all']['p_exact_upper']) for k, v in res.items()})
    return {'N': N, 'K': K, 'draws': T, 'from': dates[0], 'to': dates[-1], 'eval_from': dates[START], 'experts_used': E,
            'hedge': res, 'plain_rules': ref, 'best_single_expert_hindsight': allp}

out = {}
em = json.load(open(os.path.join(HERE, 'data', 'em.json')))
van = json.load(open(os.path.join(HERE, 'data', 'van415.json')))
out['VAN_11of22'] = run_game('VAN', van, 22, 11)
out['EM_7of33'] = run_game('EM', em, max(max(x['main']) for x in em), 7)
out['runtime_s'] = time.time() - t0
json.dump(tolist(out), open(os.path.join(HERE, 'redteam_b.json'), 'w'), ensure_ascii=False, indent=1)
log('done')
