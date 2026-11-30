"""Red team C: (4) extra-number repeat by segment, exact binomial p; (5) ticket for 30.11.2026:
chance of a prize (3+ main) and tiers 3-5 return factor, formula ticket vs unpopular pair.
Popularity model = run_2311 M2 (pooled player log-weights a_i, c3/c4/c5 = .357/.571/.786, consecutive-pair
coefficients, extra relative popularity 2026H2, normal-month pool shares). Run: python3 -I lab/run_3011/redteam_c_extra_money.py"""
import sys, os, json, itertools, math
HERE = os.path.dirname(os.path.abspath(__file__)); sys.path.insert(0, HERE)
import numpy as np
from redteam_common import binom_p_upper, clopper_pearson, SEGMENTS, tolist, pmf_hits, fisher_nc, omega_for_mean
d = json.load(open(os.path.join(HERE, 'data', 'ev172.json')))
out = {}
# ---------------- (4) extra repeat
first_gt4 = min(x['date'] for x in d if x['pb'] > 4)
pre = [x for x in d if '2024-09-01' <= x['date'] < first_gt4]
out['extra_range_check'] = {'first_draw_with_pb_gt_4': first_gt4, 'draws_2024-09-01_to_that': len(pre), 'pb_values': [x['pb'] for x in pre],
                            'P_all_le4_if_uniform_1to7': (4 / 7) ** len(pre)}
def repeat_table(since):
    s = [x for x in d if x['date'] >= since]
    rows = [(s[i]['date'], int(s[i]['pb'] == s[i - 1]['pb'])) for i in range(1, len(s))]
    res = {}
    for name, lo, hi in SEGMENTS:
        r = [v for dt, v in rows if lo <= dt <= hi]
        if not r: continue
        k, n = sum(r), len(r)
        res[name] = {'n': n, 'repeats': k, 'rate': k / n, 'null': 1 / 7, 'p_upper_exact': binom_p_upper(k, n, 1 / 7),
                     'ci95': clopper_pearson(k, n)}
    return res
out['extra_repeat_since_2024-10-01'] = repeat_table('2024-10-01')
out['extra_repeat_since_first_pb_gt4'] = repeat_table(first_gt4)
# repeat-last rule as a forecaster in the most recent segments (hit = previous extra repeats)
out['extra_last_draw'] = {'date': d[-1]['date'], 'pb': d[-1]['pb']}

# ---------------- (5) tickets
pop = json.load(open(os.path.join(HERE, '..', 'run_2311', 'popularity.json')))
a = np.zeros(28)
for r in pop['ranking']: a[r['number']] = r['a_pooled_player_logweight']
C = {3: 0.357, 4: 0.571, 5: 0.786}
G = {3: pop['pair_effect']['3match_Dside_coef_per_consecutive_pair']['est'], 4: pop['pair_effect']['4match_Dside_coef_per_consecutive_pair']['est'],
     5: pop['pair_effect']['5match_Dside_coef_per_consecutive_pair']['est']}
REL_EX = np.r_[0, pop['headline']['extra_rel_popularity_2026H2']]       # index 1..7
SHARE = REL_EX[1:] / REL_EX[1:].sum()
POOL = pop['money']['pool_shares_normal_month_2026']
def npairs(D): s = set(D); return sum(1 for i in s if i + 1 in s)
def inv_w(D, m): return math.exp(-C[m] * sum(a[i] for i in D) - G[m] * npairs(D))
ALL = list(itertools.combinations(range(1, 28), 6))
PHI_RAND = {m: float(np.mean([inv_w(D, m) for D in ALL])) for m in (3, 4, 5)}
def phi(T, m):
    T = list(T); comp = [i for i in range(1, 28) if i not in T]; v = []
    for A in itertools.combinations(T, m):
        for B in itertools.combinations(comp, 6 - m): v.append(inv_w(A + B, m))
    return float(np.mean(v))
def psi(e):   # extra factor for +1 and +0 tiers (relative co-winner count)
    p1 = 1 / REL_EX[e]
    p0 = float(np.mean([(6 / 7) / (1 - SHARE[x - 1]) for x in range(1, 8) if x != e]))
    return p1, p0
PSI_RAND = (float(np.mean([psi(e)[0] for e in range(1, 8)])), float(np.mean([psi(e)[1] for e in range(1, 8)])))
P0 = pmf_hits(27, 6)
def field_factor(T, e, omega=1.0):
    PT = fisher_nc(omega); num = den = 0.0; p1, p0 = psi(e)
    for m in (3, 4, 5):
        r = PT[m] / P0[m] * phi(T, m) / PHI_RAND[m]
        num += POOL[f'{m}+1'] * r * p1 / PSI_RAND[0] + POOL[f'{m}+0'] * r * p0 / PSI_RAND[1]
        den += POOL[f'{m}+1'] + POOL[f'{m}+0']
    return num / den
RET_RANDOM = pop['money']['EV_per_EUR_tiers3to5']['uniform_random_field']
fields = {'formula_E5_F3': ([7, 11, 16, 19, 20, 26], 1), 'unpop_1': ([1, 2, 14, 15, 20, 21], 6), 'unpop_2': ([10, 16, 18, 19, 23, 24], 7),
          'formula_main_with_extra6': ([7, 11, 16, 19, 20, 26], 6)}
pf = {}
for k, (T, e) in fields.items():
    f = field_factor(T, e)
    pf[k] = {'field': T, 'extra': e, 'main_pop_rel_pick': float(np.mean([1 + 0.81 * a[i] for i in T])), 'pairs': npairs(T),
             'phi_rel_by_tier': {m: phi(T, m) / PHI_RAND[m] for m in (3, 4, 5)},
             'factor_vs_random_field_fair': f, 'return_per_EUR_tiers3to5_fair': f * RET_RANDOM, 'P_prize_fair': float(P0[3:].sum())}
pf['model_check_recommended_pair_mean_factor'] = (pf['unpop_1']['factor_vs_random_field_fair'] + pf['unpop_2']['factor_vs_random_field_fair']) / 2
pf['model_check_run2311_reported'] = pop['optimiser']['top5_pairs'][0]['factor_vs_random_field']
out['popularity'] = pf

# effect scenarios for the formula ticket: mean hits -> Fisher omega -> P(>=3) and return factor
A = json.load(open(os.path.join(HERE, 'redteam_a.json')))
sg = A['segments']['E5_F3_hedge']
scen = {}
for name in ('c_2026-07-30..2026-11-26', 'post_2025-11-01_all', 'd_from_2026-04_MonThu', 'ALL_t>=30'):
    s = sg[name]; m = s['mean']; lo, hi = s['ci95_mean']
    row = {'n': s['n'], 'mean': m, 'ci95_mean': [lo, hi]}
    for lab, mm in (('point', m), ('ci_lo', max(lo, 0.6)), ('ci_hi', hi)):
        w = omega_for_mean(mm); PT = fisher_nc(w)
        row[lab] = {'mean': mm, 'omega': w, 'P_prize': float(PT[3:].sum()),
                    'return_factor_formula_field': field_factor(*fields['formula_E5_F3'], omega=w)}
    scen[name] = row
out['formula_effect_scenarios'] = scen
# break-even: mean hits the formula field must truly have so that its tiers 3-5 return equals the unpopular field 1
target = pf['unpop_1']['factor_vs_random_field_fair']; be = {}
for e in (1, 6):
    lo, hi = 1.3334, 2.0
    for _ in range(40):
        mid = (lo + hi) / 2
        if field_factor(fields['formula_E5_F3'][0], e, omega_for_mean(mid)) < target: lo = mid
        else: hi = mid
    w = omega_for_mean(hi); be[f'extra{e}'] = {'mean_hits_needed': hi, 'excess_hits': hi - 4 / 3, 'P_prize_at_breakeven': float(fisher_nc(w)[3:].sum())}
out['breakeven_vs_unpop_1'] = be
out['two_field_P_any_prize_fair'] = {'unpop_1+unpop_2 (disjoint)': 0.20051349616567007, 'unpop_1+formula (share 20)': 0.19544609979392588,
                                     'formula+unpop_2 (share 16,19)': 0.18701395223134354}
out['baseline_P_prize'] = float(P0[3:].sum())
json.dump(tolist(out), open(os.path.join(HERE, 'redteam_c.json'), 'w'), ensure_ascii=False, indent=1)
print(json.dumps(tolist({k: out[k] for k in ('extra_range_check', 'extra_repeat_since_2024-10-01', 'extra_repeat_since_first_pb_gt4')}), indent=0)[:4000])
print(json.dumps(tolist(pf), indent=0))
print(json.dumps(tolist(scen), indent=0))
