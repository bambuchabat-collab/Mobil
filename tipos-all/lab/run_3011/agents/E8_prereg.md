# E8 — prereg (COMBINATORICS / NUMBER THEORY)

Written: Mon Nov 30 01:48:54 UTC 2026 — before any calculation on the data (only the prompt, FINDINGS.md and harness3.py were read).

Idea: the "shape" of a 6-set (sum, spread, parity, decades, gaps, residues mod 3/4/5/7) has an EXACT combinatorial
distribution under a fair draw (all C(27,6) = 296 010 sets equally likely). If the machine produces shapes that
deviate from that baseline, a max-entropy model fitted to past shapes tilts the set space, and the most likely set
(or the numbers with highest inclusion probability) should beat chance. Second idea: residue-class excess carries
over (or is balanced) between consecutive draws.

All parameters are fixed here, a priori, no tuning on the evaluated draws. t = len(past). Ties always broken by
uniform random choice with `np.random.default_rng(30110000 + 10*t + k)`, k = formula number (1, 2, 3).

## Shape statistics (for a sorted 6-set t1<...<t6 from 1..27), 27 marginals
- s1 sum; s2 range t6-t1; s7 max gap max(t_{i+1}-t_i): each binned by mid-CDF deciles of its exact baseline pmf P0:
  bin(v) = floor(10 * (F0(v) - P0(v)/2)), F0 = baseline CDF including v.
- s3 number of odd numbers (0..6).
- s4-s6 counts in decades {1..9}, {10..19}, {20..27}.
- s8 number of consecutive pairs #{i : t_{i+1}-t_i = 1}.
- s9-s11 counts per residue class mod 3; s12-s15 mod 4; s16-s20 mod 5; s21-s27 mod 7 (classes r = 0..m-1).
Baseline P0_k = exact distribution of s_k over all 296 010 sets (full enumeration).

## F1 — max-likelihood-ratio shape set (prediction formula)
- Targets: q_k(v) = (n_k(v) + A * P0_k(v)) / (N + A), n_k = counts in the N past draws, A = 30 pseudo-draws.
- Model: P(T) ∝ exp(sum_k theta_k(s_k(T))) over all C(27,6) sets (max-entropy / I-projection of the uniform
  baseline onto the smoothed shape marginals). Fitted by IPF from theta = 0: sweep k = 1..27 in order,
  theta_k += log(q_k / p_k); at most 50 sweeps, stop when max |log(q/p)| < 1e-5.
- main = argmax_T log(P(T)/P0(T)) = argmax_T sum_k theta_k(s_k(T)) (ties within 1e-12 -> seeded choice).
- extra: residue transition of the extra drum. Use past draws with date >= 2024-10-01 (extra from 1..7);
  d_s = (pb_s - pb_{s-1}) mod 7 over consecutive pairs both in that era; d* = argmax count(d) (ties -> seeded);
  extra = ((pb_last - 1 + d*) mod 7) + 1, pb_last = extra of the last past draw.

## F2 — residue-class balance between consecutive draws
- For m in {3,4,5,7}: n_m(r) = #{x in 1..27 : x mod m = r}; excess e_{s,m}(r) = c_{s,m}(r) - 6 n_m(r)/27
  (c = count of draw s in class r).
- beta_m = sum_{s=1..t-1} sum_r e_{s,m}(r) e_{s-1,m}(r) / sum_{s=1..t-1} sum_r e_{s-1,m}(r)^2 (walk-forward,
  past pairs only; 0 if denominator 0). Negative = balance, positive = persistence; the sign is learned.
- score(x) = sum_m beta_m * e_{t-1,m}(x mod m) / n_m(x mod m); main = top-6 numbers by score (ties -> seeded).
- extra = None.

## F3 — Bayes-optimal version of F1
- Same fitted max-entropy shape model as F1. Inclusion probabilities pi(x) = sum_T P(T) 1[x in T].
- main = top-6 numbers by pi(x) (this maximises expected hits under the model); ties (|diff| < 1e-15) -> seeded.
- extra = None.

Evaluation: harness3.evaluate only (start 30, n = 142). Prediction for 30.11 = F1 on all 172 draws.

## Descriptive tests (not formulas; all 172 draws, exact baseline, Monte Carlo null R = 20 000 replicates of
172 iid uniform 6-sets, seed 3011)
1. Per statistic, G-statistic of the empirical distribution vs exact P0: sum (10 bins), range (bins), max gap (bins),
   min gap, odd count, decade composition (joint, 28 cells), consecutive pairs; for each m in {3,4,5,7}:
   (a) aggregated class totals sum_t c_{t,m}(r) vs 172*6*n_m(r)/27 (chi-square), (b) occupancy = number of distinct
   residue classes in a draw (G vs exact). MC p-value = (1 + #{G_sim >= G_obs}) / (R + 1).
   Global: family min-p calibrated on the same replicates.
2. Consecutive-draw residue balance: for m in {3,4,5,7}, C_m = sum_s sum_r e_{s,m}(r) e_{s-1,m}(r) over the 171
   consecutive pairs; two-sided MC p vs iid null. Plus extra drum: (pb_s - pb_{s-1}) mod 7 uniformity (G-test,
   pairs dated >= 2024-10-01, null uniform multinomial).
If no statistic deviates after Holm across these tests, say so plainly.
