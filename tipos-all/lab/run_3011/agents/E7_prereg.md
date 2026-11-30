# E7 pre-registration: SYSTEMS ANALYSIS / CROSS-GAME SIGNALS (previous-day studio carry-over)

Written: Mon Nov 30 01:48:24 UTC 2026 — before any evaluation, before downloading Loto 5 z 35,
before looking at any cross-game statistic on Extra výplata (EV).

## Idea
All TIPOS number games are drawn in the same studio with electro-pneumatic ball machines.
Hypothesis ("shared drum / operator / session carry-over"): something physical or procedural that
persists between sessions (ball set wear, machine state, loading routine of the operator) makes
the ball NUMBERS that came out in the most recent sessions of OTHER games more likely to come out
in tonight's EV draw. Direction is fixed a priori as POSITIVE carry-over (ticket = recently drawn
numbers of other games), so the harness's one-sided p_main ("more hits than chance") is the test.
Mapping between games is the identity on ball numbers: another game's number x is used for EV
only if 1 <= x <= 27 (main) and 1 <= x <= 7 (extra). Numbers outside the range are skipped.

## Data and the strictly-before rule
- For an EV draw on date D only other-game draws with date < D (string compare of ISO dates)
  are used. Same-day draws (VAN at 18:00, L535 Wed/Fri/Sun 18:00, EM Tue/Sat) are never used.
- VAN (Všetko alebo nič, 11 of 22, daily): data/van415.json (2025-10-06..2026-11-27) plus VAN
  draws 2026-11-28 and 2026-11-29 downloaded today (only needed for the 30.11 prediction).
- EM (Euromilióny, 7 of 33 + extra 1..6, Tue/Sat): data/em.json plus EM draw 2026-11-28 downloaded
  today (only for the 30.11 prediction).
- L535 (Loto 5 z 35, 5 of 35, Wed/Fri/Sun): downloaded today from tipos.sk
  (POST Millennium.CiselneLoterie/Loto5z35/GetZrebovania with Rok, Mesiac; GetForDate with
  datumZrebovania), years 2024-2026; raw responses saved in the scratchpad dir e7/.
  Field used: drawing order of the 5 main numbers.
- Downloads are cross-checked against the data files where they overlap.
- "order" = drawing order (first ball first). The EV `past` argument is not used by F1-F3 except
  len(past) for the fallback seed.

## Formulas (all parameters fixed here; nothing is tuned on EV)

### F1 (PRIMARY): VAN previous-3-days weighted carry-over
Let V1, V2, V3 be the VAN draws on the three most recent VAN dates < D (V1 newest; in practice
D-1, D-2, D-3). Weights w = 3, 2, 1. For x in 1..22: score(x) = sum_j w_j * [x in Vj].
pos_j(x) = index of x in Vj's drawing order (0 = first ball), 99 if absent.
Rank x in 1..22 by key (-score, pos1, pos2, pos3, x) ascending.
- main = first 6 numbers of that ranking.
- extra = first number of the same ranking restricted to 1..7.
- If fewer than 3 VAN draws exist before D, use those that exist (weights 3, 2 in order).
- If no VAN draw exists before D (all EV draws dated <= 2025-10-06): fallback
  rng = numpy.random.default_rng([3011, 7, len(past)]); main = rng.choice(1..27, 6, no replacement),
  extra = rng.integers(1, 8). (Fallback is noise by construction; it keeps p calibrated, dilutes power.)

### F2: Euromilióny previous draw (Tue for Thursday EV, Sat for Monday EV)
EM draws with date < D, newest first. Walk through them; within a draw follow the drawing order;
append x to the ticket if x <= 27 and not already in it; stop at 6 numbers.
- extra = EM extra number (1..6) of the newest EM draw with date < D.

### F3: Loto 5 z 35 previous draw (Sunday for Monday EV, Wednesday for Thursday EV, i.e. D-1)
Same construction as F2 on L535 draws with date < D, newest first, drawing order, x <= 27, until 6.
- extra = first x <= 7 met in the same walk (newest draw first, drawing order); if none in the last
  60 L535 draws, extra = 1.

## Evaluation
- Only via lab/run_3011/harness3.py evaluate(f, name) with default start (draw 30, n = 142).
- Primary: p_main of F1. Secondary: p_main of F2, F3; p_extra of all three. Raw p, no correction.
- Pre-registered diagnostics (reported, not new formulas, not for selection):
  (a) F1 on the VAN-covered subset only (evaluate with start = first EV index whose date > first VAN
      date); (b) for every formula: mean hits in the first and second half of the 142 evaluated draws.
- prediction_30_11 = F1 applied to all 172 EV draws with date 2026-11-30 (VAN 27.11, 28.11, 29.11).
