# E9 pre-registration — CHRONOBIOLOGY / CALENDAR + DATE-SEEDED GENERATORS (Extra výplata)
Written: 2026-11-30T01:50:03Z (UTC, from `date -u`), BEFORE any formula computation on any draw.
Only data inspected so far: field names, draw 0 / last draw record, weekday counts (140 Pondelok, 32 Štvrtok;
draws 0..29 are all Mondays, 2024-03-25..2024-10-14). Prediction target: Mon 2026-11-30, draw index n = 172.

Notation: target draw t, past = draws[:t] (strictly earlier), n = len(past) = t (0-based draw index, known in advance),
D = target date (known in advance). hits(t) = |pred_main ∩ main_t|. Null P(hits >= 4) = 3277/296010 = 0.011071.
Selection window = draws 0..29 ONLY (for t in 0..29: f(draws[:t], D_t)). Evaluation = harness3.evaluate (draws 30..171).
Selection criterion (F1 and F2): lexicographic max of (A) #draws in 0..29 with hits >= 4, (B) total hits on 0..29,
(C) earliest config in enumeration order. Extra never used for selection.

## F1 (PRIMARY) — frozen best date-seeded non-Python generator
Hypothesis: the draw is the output of a common software PRNG (not Python/numpy, already tested) seeded by the date / draw index.
Generators (exact reference algorithms, implemented in pure Python):
 G1 GLIBC   glibc srand/rand TYPE_3 (r[0]=seed (0->1), r[i]=16807*r[i-1] mod 2^31-1 (Schrage, signed), 31..33 copy, discard 310, out = (r[i-31]+r[i-3]) mod 2^32 >> 1; RAND_MAX=2^31-1)
 G2 MSVC    x = x*214013+2531011 mod 2^32, out = (x>>16)&0x7FFF (RAND_MAX=32767)
 G3 ANSIC   K&R/ISO-C example: x = x*1103515245+12345 mod 2^32, out = (x>>16)&0x7FFF (RAND_MAX=32767)
 G4 MINSTD0 x = 16807*x mod 2^31-1 (seed 0 -> 1), out = x (range 1..2^31-2, treated as RAND_MAX+1 = 2^31-1)   [libstdc++ default_random_engine]
 G5 MINSTD  x = 48271*x mod 2^31-1 (seed 0 -> 1), as G4
 G6 MT32    MT19937 init_genrand(seed mod 2^32), tempered 32-bit output (C++ std::mt19937 / PHP mt_rand raw)
 G7 JAVA    java.util.Random(seed) (48-bit LCG 0x5DEECE66D), native nextInt(bound) incl. its rejection loop
 G8 DOTNET  .NET System.Random(seed) legacy Knuth subtractive (MSEED 161803398), native Next(1, bound+1) = (int)(Sample()*bound)+1
 G9 XS128P  JavaScript-like (V8) xorshift128+: s0 = fmix64(seed), s1 = fmix64(~s0) (MurmurHash3 finalizer), step (23,17,26), double = (s0>>12)/2^52, native floor(r*bound)+1
 G10 DELPHI RandSeed = RandSeed*134775813+1 mod 2^32, native Random(N) = (RandSeed*N)>>32
Bounded value in 1..m (m = 27 main, 7 extra):
 raw generators G1..G6: MOD = (v mod m)+1 ; SCALE = floor(v*m/(RAND_MAX+1))+1 (G6: /2^32)
 native generators G7..G10: NAT (their own bounded routine as above)
Selection procedure: REJ = draw bounded(27) repeatedly, skip duplicates, until 6 distinct; then extra = bounded(7).
 SHUF = Durstenfeld/Java-Collections shuffle of a=[1..27]: for i = 27 down to 2: j = bounded0(i) (0..i-1), swap a[i-1], a[j]; main = a[0..5]; then extra = bounded(7).
 (bounded0(i) = bounded(i)-1 with the same MOD/SCALE/NAT rule.)
Seeds (date-mode, generator re-seeded per draw): 15 formats
 YMD=YYYYMMDD, DMY=DDMMYYYY, YMD6=YYMMDD, DMY6=DDMMYY, YMDH=YYYYMMDD18, UDAY=days since 1970-01-01, JDN=UDAY+2440588,
 EXCEL=UDAY+25569, TS18=unix seconds of 18:00 Europe/Bratislava local (CET/CEST, EU DST rule), TS0=unix seconds 00:00 UTC,
 MS18=TS18*1000, IDX0=n, IDX1=n+1, YDDD=YYYY*1000+day_of_year, ISOW=isoyear*1000+isoweek*10+isoweekday.
 (Seeds wider than a generator's seed width are reduced as that API does: Java/V8 64-bit as is; 32-bit APIs mod 2^32; .NET int32 (mod 2^32 to signed, then abs).)
Stream-mode: generator seeded ONCE with constant C in {0, 1, 42, 1234, 12345, 2024, 20240325}; draws 0,1,2,... consume the stream sequentially
 (draw t = t-th consecutive block produced by the same selection procedure); prediction for draw t = block t.
Config count: raw 6 gens x 4 (MOD/SCALE x REJ/SHUF) + native 4 gens x 2 (REJ/SHUF) = 32 gen-procedures; x (15 date seeds + 7 stream constants) = 704 configs.
Enumeration order: generator G1..G10, then procedure (MOD-REJ, MOD-SHUF, SCALE-REJ, SCALE-SHUF | NAT-REJ, NAT-SHUF), then seeds (15 date formats in listed order, then 7 stream constants).
F1 = config maximising the criterion on draws 0..29; frozen; f returns its main set and its extra.
"More often than chance" check (descriptive): distribution over the 704 configs of #(hits>=4 in 0..29) vs Binomial(30, 0.011071) expectation;
family-wise p for the max = 1-(1-P_binom(X>=max))^704.

## F2 — frozen best draw-index arithmetic (sequence index mod 27)
Families (n = target index; base b = n or n+1 for sequence families):
 LIN(a,c): term_k = a*n + c*k (k=0,1,..), a in 1..26, c in {1,2,4,5,7,8,10,11,13}  (234 configs, base n only)
 SEQ(S, mult, base): term_k = S(mult*b + k), k=0,1,..; S in {FIB (F0=0,F1=1), LUC (2,1), TRIB (0,0,1), PRIME (p_0=2), SQ k^2, TRI k(k+1)/2,
   CUBE k^3, POW2 2^k, WEYL_phi, WEYL_sqrt2, WEYL_e, WEYL_pi}; mult in {1, 6, 7}; base in {n, n+1}  (72 configs)
 Integer families: number = (term mod 27)+1, skip duplicates until 6 distinct; extra = (next term) mod 7 + 1.
 WEYL(alpha): number = floor(27*frac(j*alpha))+1 for j = index; extra = floor(7*frac(j_next*alpha))+1.
 Safety: if <6 distinct after 3000 terms, fill with smallest unused numbers.
Enumeration order: LIN (a asc, c asc), then SEQ (S in listed order, mult 1,6,7, base n then n+1). 306 configs.
F2 = criterion maximiser on draws 0..29; frozen.

## F3 — Monday vs Thursday specific propensity (weekday-conditional frequency, no tuning)
Hypothesis (circaseptan): different machine/ball-set routine per draw weekday -> weekday-specific number propensities.
w = weekday of D. Over past: c_i = count of number i in all past draws, N = #past; c_i^w, N_w = same restricted to past draws with weekday w.
score_i = (c_i^w + K * c_i / N) / (N_w + K), K = 10 (fixed a priori). Main = top 6 by (score desc, c_i desc, i asc).
Extra: same formula over past draws dated >= 2024-10-01 (extra from 1..7), counts of pb j in 1..7, K = 10, tie (count desc, j asc);
if no such past draws: extra = None.

## Reporting
All three via harness3.evaluate (raw p, no multiplicity correction; leader applies Holm).
prediction_30_11 = F1 on all 172 draws for D = 2026-11-30 (n = 172).
Descriptive (not formulas, cannot replace F1): mean hits on 30..171 over all 704 generator configs and all 306 index configs (family-level null check).
