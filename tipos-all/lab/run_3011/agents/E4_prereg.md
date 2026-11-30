# E4 — pre-registration (signal processing / time series)

Written: 2026-11-30 01:48:05 UTC (`date -u`), BEFORE any calculation on the draw data.
Inspected so far only: file format (field names), number of records (172), first/last record,
counts of weekdays (140 Monday, 32 Thursday). No frequency, hit or model statistic has been computed.

Game: Extra výplata only (`data/ev172.json`). Evaluation only through `harness3.evaluate`
(walk-forward from draw 30, n = 142, exact p_main and p_extra). No parameter below is tuned on data —
all are fixed a priori here (none tuned even on the first 30 draws). Raw p-values are reported; no
multiplicity correction (the leader applies Holm over all formulas).

## Notation

`past` = draws strictly before the predicted one (oldest first), t = len(past).
x_i(j) = 1 if number i (1..27) is in draw j's `main`, else 0; x(j) in {0,1}^27, sum = 6. p0 = 6/27.
Extra regime: e(j) = `pb` of draw j is used ONLY if date(j) >= 2024-10-01 (surely the 1..7 drum,
same cut as the harness); otherwise the extra of draw j is treated as missing (likelihood factor 1).
Weekday of a draw from its `date` (Monday / Thursday). Ticket = 6 numbers with the highest score,
ties broken by the smaller number; extra = argmax over 1..7, ties -> smaller number.
All randomness: numpy `default_rng(seed)` with seeds fixed below. Deterministic otherwise.

## F1 — Input-output Hidden Markov model with 2 latent "machine / ball-set" states, weekday-driven transitions (primary)

Hypothesis: draws come from K = 2 hidden physical regimes (drum / ball set); Monday and Thursday
draws may use different equipment, so the switching probability depends on the weekday of the draw.
- States s_j in {1, 2}. Emission given state k: main = product of independent Bernoulli(p_ki), i = 1..27
  (with ML/MAP estimates sum_i p_ki = 6 exactly, so the product is a consistent approximation of the
  6-of-27 constraint); extra = categorical q_k over 1..7 (only for draws in the 1..7 regime).
- Transitions: A^(d)_{kl} = P(s_j = l | s_{j-1} = k, weekday(j) = d), d in {Mon, Thu} — two
  separate 2x2 matrices. Initial distribution pi_0 = (1/2, 1/2), fixed.
- MAP-EM (Baum–Welch with priors), fit on `past` only, refit at every step:
  p_ki = (sum_j g_jk x_i(j) + 30 * 6/27) / (sum_j g_jk + 30)        (Beta prior, 30 pseudo-draws);
  q_k(e) = (sum_{j in regime} g_jk [e(j) = e] + 2) / (sum_{j in regime} g_jk + 14)  (Dirichlet 2 each);
  A^(d)_{kl} = (sum_{j: weekday(j) = d} xi_j(k, l) + kappa_kl) / (row sum + sum_l kappa_kl),
  kappa_kk = 10, kappa_kl = 1 (k != l)  (sticky prior; a weekday never seen gives the prior rows).
  g = posterior state probabilities, xi = posterior pair probabilities (scaled forward–backward).
- 5 restarts, seeds 0..4: initial responsibilities g_jk ~ Dirichlet(1, 1) per draw, then M-step;
  at most 100 EM iterations, stop when the log-posterior gains < 1e-8 (relative); keep the restart
  with the highest final log-posterior (log-likelihood + log-priors).
- Forecast: alpha = filtered P(s_{t-1} | past); predictive P(s_t = l) = sum_k alpha_k A^(d_t)_{kl},
  d_t = weekday of the target `date` (known in advance).
  **score_i = sum_l P(s_t = l) p_li**; main = top 6; **extra = argmax_e sum_l P(s_t = l) q_l(e)**.

## F2 — Multivariate Bayesian online change-point detection (common change of all propensities)

Hypothesis: propensities are piecewise constant and change all together at unknown times
(ball-set replacement / machine service); only the current segment is informative.
- Adams & MacKay (2007) run-length recursion with constant hazard H = 1/52 (prior mean segment
  length one year of weekly draws). Run-length posterior w_r = P(r_{t-1} = r | past), r = 0..t-1
  (no truncation).
- Within a segment: theta_i ~ Beta(c p0, c (1 - p0)), c = 27 (i.e. Beta(6, 21)), independent over i;
  extra: Dirichlet(1, ..., 1) over 1..7, only regime draws counted.
  Predictive of a draw under run r with segment counts n_i (ones of number i), m (draws), n_e(e), m_e:
  prod_i [(c p0 + n_i)/(c + m)]^{x_i} [(c(1 - p0) + m - n_i)/(c + m)]^{1 - x_i} * (1 + n_e(e))/(7 + m_e).
- Recursion per past draw: growth w'_{r+1} ∝ w_r pred_r (1 - H); change w'_0 ∝ sum_r w_r pred_r H;
  normalise. Start: P(r = 0) = 1 before the first draw.
- Forecast for the target draw: **score_i = sum_r w_r (c p0 + n_i^(r)) / (c + m^(r))**
  (the new-segment term H * p0 is the same for all i and drops out); main = top 6;
  **extra = argmax_e sum_r w_r (1 + n_e^(r)(e)) / (7 + m_e^(r))**.

## F3 — Multichannel singular spectrum analysis (MSSA) recurrent forecast = lag-embedded dynamic factor model of the 27 indicators

Hypothesis: a few common slow/oscillatory components (factors) drive all 27 indicator series;
MSSA extracts them in the lag-embedded space and continues them by the linear recurrent formula.
- y_i(j) = x_i(j) - xbar_i, xbar_i = mean of x_i over `past`.
- Window L = min(26, floor(t / 3)) (t = 30 -> L = 10; L = 26 for t >= 78, half a year of weekly draws).
  K = t - L + 1. Trajectory matrix Z = [H_1 | ... | H_27] (L x 27K), H_i = Hankel L x K of y_i.
- SVD of Z; keep r = 3 leading left singular vectors U_1..U_3 (fixed a priori).
- Reconstruction: y~_i = diagonal averaging of U_r U_r^T H_i.
- Recurrent (LRF) forecast (Golyandina et al.): pi_j = last coordinate of U_j, U_j^nabla = first L-1
  coordinates, nu^2 = sum_j pi_j^2; R = (1/(1 - nu^2)) sum_j pi_j U_j^nabla (if nu^2 >= 1 - 1e-9:
  R = 0). yhat_i(t) = sum_{k=1}^{L-1} R_k y~_i(t - L + k).
- **score_i = xbar_i + yhat_i(t)**; main = top 6; extra = None (main-only formula).

## Diagnostic (not a formula, not part of the Holm family)

D1, the "Monday vs Thursday drum" question directly: on draws dated >= 2026-04-01 (when both days
exist), chi-square-type statistic sum_i (O_Thu,i - E_i)^2 / E_i comparing Thursday counts with the
pooled frequency, p-value by 20 000 permutations of the weekday labels (seed 2026). Also the full-data
F1 likelihood comparison is reported descriptively (posterior state probabilities by weekday).

## Outputs

`agents/E4.py` (run as `python3 -I`, numpy only), `agents/E4.json` per PROMPT_3011.md;
prediction_30_11 = F1 fitted on all 172 draws for date 2026-11-30 (Monday). F2/F3 predictions for 30.11
added as extra information only.
Honest-reporting rule: a formula "works" only if it survives Holm across all formulas (leader);
a single raw p around 0.05 is not evidence.
