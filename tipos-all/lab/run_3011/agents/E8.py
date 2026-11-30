"""E8 — COMBINATORICS / NUMBER THEORY. Shape statistics of 6-sets vs their exact combinatorial distribution.
F1: mode of the max-entropy shape model (max likelihood ratio vs uniform baseline), extra = mod-7 transition.
F2: residue-class balance/persistence between consecutive draws (mod 3,4,5,7), beta learned walk-forward.
F3: top-6 inclusion probabilities under the same max-entropy shape model (Bayes-optimal for hits).
Plus descriptive tests: every shape statistic vs its exact distribution (Monte Carlo null), consecutive residue balance.
Run: python3 -I /home/user/Mobil/tipos-all/lab/run_3011/agents/E8.py   (prereg: agents/E8_prereg.md)
"""
import sys, json, itertools, time
import numpy as np
sys.path.insert(0, '/home/user/Mobil/tipos-all/lab/run_3011')
from harness3 import evaluate, load

OUT = '/home/user/Mobil/tipos-all/lab/run_3011/agents/E8.json'
A = 30.0                 # smoothing pseudo-draws toward exact baseline
MAX_SWEEPS, TOL = 50, 1e-5
MODS = (3, 4, 5, 7)
DECADES = [(1, 9), (10, 19), (20, 27)]
ERA = '2024-10-01'

# ---------------------------------------------------------------- enumeration of all C(27,6) sets
C = np.array(list(itertools.combinations(range(1, 28), 6)), dtype=np.int16)    # (296010, 6) sorted
NC = len(C)
IDX = {tuple(int(v) for v in row): i for i, row in enumerate(C)}
G = np.diff(C, axis=1)                                                          # gaps (NC, 5)

def mid_decile_bins(vals):
    """bin(v) = floor(10 * (F0(v) - P0(v)/2)) under the exact baseline pmf of vals; returns compact bin ids."""
    u, inv, cnt = np.unique(vals, return_inverse=True, return_counts=True)
    p0 = cnt / cnt.sum(); F0 = np.cumsum(p0)
    b = np.floor(10 * (F0 - p0 / 2)).astype(int)
    _, bc = np.unique(b, return_inverse=True)
    return bc[inv]

def compact(vals):
    _, inv = np.unique(vals, return_inverse=True)
    return inv

stat_names, cols = [], []
def add(name, v):
    stat_names.append(name); cols.append(compact(v))
add('sum_bin', mid_decile_bins(C.sum(1)))
add('range_bin', mid_decile_bins(C[:, 5] - C[:, 0]))
add('odd', (C % 2 == 1).sum(1))
for lo, hi in DECADES:
    add(f'dec_{lo}_{hi}', ((C >= lo) & (C <= hi)).sum(1))
add('maxgap_bin', mid_decile_bins(G.max(1)))
add('consec_pairs', (G == 1).sum(1))
CLS = {}                                   # class counts per modulus (NC, m)
for m in MODS:
    cc = np.stack([(C % m == r).sum(1) for r in range(m)], 1)
    CLS[m] = cc
    for r in range(m):
        add(f'mod{m}_r{r}', cc[:, r])
S = np.stack(cols, 1).astype(np.int64)    # (NC, 27)
K = S.shape[1]
NCAT = [int(S[:, k].max()) + 1 for k in range(K)]
P0 = [np.bincount(S[:, k], minlength=NCAT[k]) / NC for k in range(K)]
assert all((p > 0).all() for p in P0)

NM = {m: np.array([sum(1 for x in range(1, 28) if x % m == r) for r in range(m)], float) for m in MODS}

def draw_index(draw):
    return IDX[tuple(sorted(int(x) for x in draw['main']))]

# ---------------------------------------------------------------- max-entropy shape model (IPF)
_cache = {}
def fit_model(past):
    key = (len(past), past[-1]['date'] if past else '')
    if key in _cache:
        return _cache[key]
    N = len(past)
    ii = np.array([draw_index(d) for d in past], dtype=np.int64)
    Sp = S[ii]
    q = [(np.bincount(Sp[:, k], minlength=NCAT[k]) + A * P0[k]) / (N + A) for k in range(K)]
    logq = [np.log(x) for x in q]
    theta = [np.zeros(NCAT[k]) for k in range(K)]
    logw = np.zeros(NC)
    sweeps, last_dev = 0, None
    for sw in range(MAX_SWEEPS):
        dev = 0.0
        for k in range(K):
            p = np.exp(logw - logw.max()); p /= p.sum()
            pk = np.bincount(S[:, k], weights=p, minlength=NCAT[k])
            delta = logq[k] - np.log(pk)
            dev = max(dev, float(np.abs(delta).max()))
            theta[k] += delta
            logw += delta[S[:, k]]
        sweeps, last_dev = sw + 1, dev
        if dev < TOL:
            break
    p = np.exp(logw - logw.max()); p /= p.sum()
    pi = np.zeros(28)
    for j in range(6):
        pi += np.bincount(C[:, j], weights=p, minlength=28)
    best = np.flatnonzero(logw >= logw.max() - 1e-12)
    res = {'best': best, 'lr_best': float(p[best[0]] * NC), 'pi': pi[1:], 'sweeps': sweeps, 'dev': last_dev}
    _cache[key] = res
    return res

def seeded_pick(rng, cand):
    cand = np.asarray(cand)
    return cand[0] if len(cand) == 1 else cand[int(rng.integers(len(cand)))]

def top6(score, rng, tol):
    """top-6 numbers (1..27) by score; ties at the cut broken by seeded choice."""
    order = np.argsort(-score, kind='stable')
    cut = score[order[5]]
    sure = [int(i) for i in range(27) if score[i] > cut + tol]
    tied = [i for i in range(27) if abs(score[i] - cut) <= tol]
    need = 6 - len(sure)
    pick = list(rng.choice(tied, size=need, replace=False)) if need < len(tied) else tied
    return sorted(int(i) + 1 for i in sure + [int(x) for x in pick])

def extra_transition(past, rng):
    era = [d for d in past if d['date'] >= ERA]
    cnt = np.zeros(7)
    for a, b in zip(era[:-1], era[1:]):
        cnt[(b['pb'] - a['pb']) % 7] += 1
    dstar = int(seeded_pick(rng, np.flatnonzero(cnt == cnt.max())))
    return ((past[-1]['pb'] - 1 + dstar) % 7) + 1

# ---------------------------------------------------------------- formulas
def F1(past, date):
    t = len(past); rng = np.random.default_rng(30110000 + 10 * t + 1)
    i = int(seeded_pick(rng, fit_model(past)['best']))
    return {'main': [int(x) for x in C[i]], 'extra': int(extra_transition(past, rng))}

def excess(draw, m):
    c = np.bincount(np.array(draw['main']) % m, minlength=m).astype(float)
    return c - 6 * NM[m] / 27

def F2(past, date):
    t = len(past); rng = np.random.default_rng(30110000 + 10 * t + 2)
    score = np.zeros(27)
    xs = np.arange(1, 28)
    for m in MODS:
        E = np.array([excess(d, m) for d in past])
        num = float((E[1:] * E[:-1]).sum()); den = float((E[:-1] ** 2).sum())
        beta = num / den if den > 0 else 0.0
        pred = beta * E[-1]
        score += pred[xs % m] / NM[m][xs % m]
    return {'main': top6(score, rng, 1e-12), 'extra': None}

def F3(past, date):
    t = len(past); rng = np.random.default_rng(30110000 + 10 * t + 3)
    pi = fit_model(past)['pi']
    return {'main': top6(pi, rng, 1e-15), 'extra': None}

DEFS = {
    'F1': ('Max-entropy shape model: IPF-fit P(T) ∝ exp(Σθ_k(s_k(T))) over all C(27,6) sets to 27 shape marginals '
           '(sum/range/max-gap decile bins, #odd, decade counts, #consecutive pairs, class counts mod 3,4,5,7) of past draws, '
           'smoothed toward exact baseline with A=30 pseudo-draws; main = argmax P(T)/P0(T). Extra = pb_last + modal '
           '(pb_s−pb_{s−1}) mod 7 over past pairs dated ≥2024-10-01.'),
    'F2': ('Residue-class balance between consecutive draws: for m∈{3,4,5,7}, class excess e=c−6n_m(r)/27; walk-forward '
           'β_m = Σe_s·e_{s−1}/Σe_{s−1}²; score(x)=Σ_m β_m e_{last,m}(x mod m)/n_m(x mod m); main = top-6 scores. No extra.'),
    'F3': ('Bayes-optimal version of F1: same max-entropy shape model, inclusion probability π(x)=Σ_T P(T)1[x∈T]; '
           'main = top-6 π. No extra.'),
}

# ---------------------------------------------------------------- descriptive tests
def shape_tests(d, R=20000, seed=3011):
    rng = np.random.default_rng(seed)
    n = len(d)
    obs_idx = np.array([draw_index(x) for x in d])
    sim_idx = rng.integers(0, NC, size=(R, n))
    tests = {}
    def g_cells(cat):
        cat = compact(cat); k = int(cat.max()) + 1
        p0 = np.bincount(cat, minlength=k) / NC
        return cat, k, p0
    def g_stat(counts, E):
        with np.errstate(divide='ignore', invalid='ignore'):
            t = np.where(counts > 0, counts * np.log(counts / E), 0.0)
        return 2 * t.sum(-1)
    cat_stats = {
        'sum (10 decile bins)': S[:, stat_names.index('sum_bin')],
        'range t6-t1 (bins)': S[:, stat_names.index('range_bin')],
        'max gap (bins)': S[:, stat_names.index('maxgap_bin')],
        'min gap': G.min(1),
        'odd count': S[:, stat_names.index('odd')],
        'decade composition (joint)': sum(((C >= lo) & (C <= hi)).sum(1) * 7 ** j for j, (lo, hi) in enumerate(DECADES)),
        'consecutive pairs': S[:, stat_names.index('consec_pairs')],
    }
    for m in MODS:
        cat_stats[f'mod {m}: occupied classes'] = (CLS[m] > 0).sum(1)
    for name, v in cat_stats.items():
        cat, k, p0 = g_cells(v)
        E = n * p0
        o = np.bincount(cat[obs_idx], minlength=k)
        gs = np.empty(R)
        for a in range(0, R, 5000):
            ci = cat[sim_idx[a:a + 5000]]
            cnt = np.zeros((ci.shape[0], k))
            np.add.at(cnt, (np.repeat(np.arange(ci.shape[0]), n), ci.ravel()), 1)
            gs[a:a + 5000] = g_stat(cnt, E)
        tests[name] = {'stat': float(g_stat(o.astype(float), E)), 'sim': gs, 'obs': o.tolist(),
                       'exp': [round(float(x), 2) for x in E]}
    for m in MODS:
        E = n * 6 * NM[m] / 27
        o = CLS[m][obs_idx].sum(0).astype(float)
        gs = np.empty(R)
        for a in range(0, R, 5000):
            tot = CLS[m][sim_idx[a:a + 5000]].sum(1)
            gs[a:a + 5000] = (((tot - E) ** 2) / E).sum(1)
        tests[f'mod {m}: class totals (chi2)'] = {'stat': float((((o - E) ** 2) / E).sum()), 'sim': gs,
                                                  'obs': o.astype(int).tolist(), 'exp': [round(float(x), 2) for x in E]}
    names = list(tests)
    simM = np.stack([tests[k]['sim'] for k in names], 1)
    p_obs = np.array([(1 + (tests[k]['sim'] >= tests[k]['stat']).sum()) / (R + 1) for k in names])
    # family min-p calibration
    ranks = np.empty_like(simM)
    for j in range(simM.shape[1]):
        s = np.sort(simM[:, j])
        ranks[:, j] = (R - np.searchsorted(s, simM[:, j], side='left')) / R
    minp_sim = ranks.min(1)
    p_family = float((1 + (minp_sim <= p_obs.min()).sum()) / (R + 1))
    out = {k: {'stat': round(tests[k]['stat'], 3), 'p_mc': float(p_obs[i]), 'obs': tests[k]['obs'],
               'exp': tests[k]['exp']} for i, k in enumerate(names)}
    # consecutive residue balance
    bal = {}
    for m in MODS:
        Em = CLS[m] - 6 * NM[m] / 27
        e = Em[obs_idx]
        cobs = float((e[1:] * e[:-1]).sum())
        cs = np.empty(R)
        for a in range(0, R, 2000):
            es = Em[sim_idx[a:a + 2000]]
            cs[a:a + 2000] = (es[:, 1:] * es[:, :-1]).sum((1, 2))
        p2 = float(min(1.0, 2 * min((1 + (cs >= cobs).sum()) / (R + 1), (1 + (cs <= cobs).sum()) / (R + 1))))
        corr = cobs / float((e[:-1] ** 2).sum())
        bal[f'mod {m}'] = {'C': round(cobs, 3), 'null_mean': round(float(cs.mean()), 3), 'null_sd': round(float(cs.std()), 3),
                           'z': round((cobs - float(cs.mean())) / float(cs.std()), 3), 'beta_all': round(corr, 4), 'p_two_sided': p2}
    era = [x for x in d if x['date'] >= ERA]
    dd = np.array([(b['pb'] - a['pb']) % 7 for a, b in zip(era[:-1], era[1:])])
    o = np.bincount(dd, minlength=7).astype(float); npair = len(dd); E = np.full(7, npair / 7)
    gobs = float(g_stat(o, E))
    sims = rng.multinomial(npair, np.full(7, 1 / 7), size=R).astype(float)
    gsim = g_stat(sims, E)
    bal['extra (pb_s - pb_{s-1}) mod 7'] = {'obs': o.astype(int).tolist(), 'n_pairs': npair, 'G': round(gobs, 3),
                                            'p_mc': float((1 + (gsim >= gobs).sum()) / (R + 1))}
    allp = [(k, v['p_mc']) for k, v in out.items()] + [(k, v.get('p_two_sided', v.get('p_mc'))) for k, v in bal.items()]
    ps = np.array([p for _, p in allp]); order = np.argsort(ps); m = len(ps)
    holm = np.empty(m); run = 0.0
    for r, j in enumerate(order):
        run = max(run, min(1.0, (m - r) * ps[j])); holm[j] = run
    return {'shape_vs_exact': out, 'shape_family_minp_calibrated': p_family,
            'consecutive_balance': bal,
            'holm_over_all_descriptive_tests': {k: round(float(h), 4) for (k, _), h in zip(allp, holm)},
            'min_raw_p': {'test': allp[int(order[0])][0], 'p': float(ps[order[0]]), 'holm': float(holm[order[0]])}}

# ---------------------------------------------------------------- run
def main():
    t0 = time.time()
    d = load()
    res = []
    for name, f in (('F1', F1), ('F2', F2), ('F3', F3)):
        rec = []
        def g(past, date, f=f):
            out = f(past, date); rec.append(len(set(out['main']) & set(d[len(past)]['main']))); return out
        r = evaluate(g, f'E8_{name}')
        r['definition'] = DEFS[name]
        hits = np.array(rec); h = len(hits) // 2   # robustness by halves (descriptive)
        r['mean_hits_first_half'] = float(hits[:h].mean()); r['mean_hits_second_half'] = float(hits[h:].mean())
        res.append(r)
        print(name, {k: r[k] for k in ('mean_hits', 'p_main', 'extra_correct', 'extra_n', 'p_extra', 'hist')},
              round(time.time() - t0, 1), 's', flush=True)
    # model diagnostics on all 172 draws
    mdl = fit_model(d)
    p1 = F1(d, '2026-11-30'); p2 = F2(d, '2026-11-30'); p3 = F3(d, '2026-11-30')
    pi = mdl['pi']
    diag = {'ipf_sweeps': mdl['sweeps'], 'ipf_max_dev': mdl['dev'],
            'max_pi_over_6_27': float(pi.max() / (6 / 27)), 'min_pi_over_6_27': float(pi.min() / (6 / 27)),
            'model_expected_hits_F3_set': float(sum(pi[x - 1] for x in p3['main'])),
            'model_LR_of_F1_set': mdl['lr_best'], 'n_tied_F1': int(len(mdl['best']))}
    tests = shape_tests(d)
    print(json.dumps(tests['min_raw_p']), tests['shape_family_minp_calibrated'], flush=True)
    J = {'id': 'E8', 'science': 'COMBINATORICS / NUMBER THEORY',
         'formulas': res,
         'prediction_30_11': {'main': p1['main'], 'extra': p1['extra'], 'formula': 'F1'},
         'other_predictions_30_11': {'F2': p2, 'F3': p3},
         'model_diagnostics_all172': diag,
         'descriptive_tests': tests}
    json.dump(J, open(OUT, 'w'), ensure_ascii=False, indent=1, default=lambda o: o.item() if hasattr(o, 'item') else str(o))
    print('pred F1', p1, 'F2', p2, 'F3', p3, diag, round(time.time() - t0, 1), 's')

if __name__ == '__main__':
    main()
