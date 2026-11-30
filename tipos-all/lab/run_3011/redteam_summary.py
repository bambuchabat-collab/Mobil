"""Collect red-team results (redteam_a/b/c/d.json) into redteam.json. Run: python3 -I lab/run_3011/redteam_summary.py"""
import json, os
H = os.path.dirname(os.path.abspath(__file__))
L = lambda n: json.load(open(os.path.join(H, n)))
A, B, C, D = L('redteam_a.json'), L('redteam_b.json'), L('redteam_c.json'), L('redteam_d.json')
seg = lambda r: {k: {'n': v['n'], 'mean': round(v['mean'], 3), 'p': round(v['p_exact_upper'], 4)} for k, v in A['segments'][r].items()}
out = {
 'E5_F3_verdict': 'WEAKENED',
 'E5_F3_reasons': [
  'No look-ahead: 4 perturbation cuts (future replaced by random, fresh and warm caches) give identical predictions; single-pass = sequential; mean 1.634 reproduced.',
  'Data snooping: the hot-number family was discovered on these same draws. Commit 32d0224 (4.11.2026, 165 draws to 2026-11-02, backtest from 2024-10-21 = the same start as harness3 t=30) found hot_last52 p=0.0023, hot_all p=0.008; the 0.5/0.35/0.15 (all/52/20) mixed formula was built next day; FINDINGS §2 told E5 it worked in 2024-25. 135 of the 142 tested draws were already mined. Final Hedge weight is on exactly these experts (mixed 0.13, ewma30 0.12, hot52 0.10, hot_all 0.08). Without the frequency family the Hedge is at chance (1.338, p=0.49).',
  'Temporal decay: <2025-11 mean 1.815 p=1e-4; 2025-11..2026-07 1.623 p=0.014; 2026-07-30..11-26 1.371 p=0.43; 7 draws never seen by any earlier analysis 1.43 p=0.46. Plain hot_all: 1.778 / 1.547 / 1.200 (p 0.0003 / 0.053 / 0.83).',
  'No replication with the identical procedure: Euromilióny 1212 draws mean 1.452 vs 1.485 (p=0.88), VAN 385 draws 5.418 vs 5.5 (p=0.91); hot_all/hot_52/mixed there p>=0.29.',
  'Frequency profile not stable across eras: corr(pre-2025-11, post) = 0.25 (MC p 0.09), corr(2025-11..2026-07, last 35) = -0.11; top-6 sets disjoint except 19.',
  'Holm over the 30 formulas of this session ignores the >45 earlier EV formulas and the post-hoc choice of the family; honest status: an exploratory effect of 2024-25 that is not confirmed out of sample.'],
 'segments': {k: seg(k) for k in ('E5_F3_hedge', 'hot_all(top6 all-history)', 'hot_last10', 'hot_last20', 'hot_last30', 'hot_last52',
                                  'mixed_formula_0.5/0.35/0.15', 'ewma_h30', 'hedge_without_frequency_family', 'hedge_only_6_hot_experts')},
 'leak_tests': {'perturbation': A['perturbation_tests'], 'single_pass_equals_sequential': A['single_pass_equals_sequential']},
 'replication': {g: {'draws_eval': B[g]['draws'] - 30, 'hedge_mean': B[g]['hedge']['eta_as_EV_sqrt(8lnE/167)']['all']['mean'],
                     'expected': B[g]['hedge']['eta_as_EV_sqrt(8lnE/167)']['all']['expected'],
                     'p': B[g]['hedge']['eta_as_EV_sqrt(8lnE/167)']['all']['p_exact_upper'],
                     'p_eta_horizon': B[g]['hedge']['eta_horizon_T']['all']['p_exact_upper'],
                     'plain_rules_p': {k: v['all']['p_exact_upper'] for k, v in B[g]['plain_rules'].items()}} for g in ('EM_7of33', 'VAN_11of22')},
 'frequency_stability': D,
 'extra_repeat_verdict': 'PAST ONLY (not usable now): 2024-11-04..2025-10-27 17/51 = 33% vs 14.3%, p=4.8e-4; 2025-11..2026-07 11/53 = 21%, p=0.13; last 35 draws 4/35 = 11%, p=0.76; post-2025-11 15/88, p=0.27. Also Oct 2024 draws were probably still 1..4 (no pb>4 before 2024-11-04; P=0.0065 under 1..7), which inflates the harness count from 2024-10-01.',
 'extra_repeat': {'since_2024-10-01': C['extra_repeat_since_2024-10-01'], 'since_first_pb_gt4': C['extra_repeat_since_first_pb_gt4'], 'range_check': C['extra_range_check']},
 'ticket_today': {
  'popularity_factor_tiers3to5_vs_random_field_fair': {k: round(C['popularity'][k]['factor_vs_random_field_fair'], 3) for k in ('formula_E5_F3', 'formula_main_with_extra6', 'unpop_1', 'unpop_2')},
  'model_check': {'my_pair_factor': C['popularity']['model_check_recommended_pair_mean_factor'], 'run2311_reported': C['popularity']['model_check_run2311_reported']},
  'P_prize_baseline': C['baseline_P_prize'],
  'formula_P_prize_if_effect_as_last35': {k: round(C['formula_effect_scenarios']['c_2026-07-30..2026-11-26'][k]['P_prize'], 4) for k in ('point', 'ci_lo', 'ci_hi')},
  'formula_P_prize_if_effect_as_post_2025-11': {k: round(C['formula_effect_scenarios']['post_2025-11-01_all'][k]['P_prize'], 4) for k in ('point', 'ci_lo', 'ci_hi')},
  'breakeven_vs_unpop_1': C['breakeven_vs_unpop_1'],
  'two_field_P_any_prize_fair': C['two_field_P_any_prize_fair'],
  'recommendation': 'KEEP 1 2 14 15 20 21 + 6 and 10 16 18 19 23 24 + 7',
  'why': 'Most recent out-of-sample estimate of the formula: P(prize) 10.9% (95% CI 5.3-18.9%) vs 10.09% - indistinguishable from chance. The formula field holds the two most popular numbers 7 and 11: prize factor 0.99 vs 1.14 for 1 2 14 15 20 21 + 6 (about -13%), so it only pays off if the true edge is >= +0.05 hits per draw (P(prize) >= 11.1-11.3%), which the last 35 draws do not support. Mixing a formula field with an unpopular one lowers P(any prize) from 20.05% to 19.54% (shares 20) or 18.70% (shares 16, 19).'},
}
json.dump(out, open(os.path.join(H, 'redteam.json'), 'w'), ensure_ascii=False, indent=1)
print('ok')
