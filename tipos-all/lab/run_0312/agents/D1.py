#!/usr/bin/env python3
"""Agent D1 (N=1), factor group: BALL MASS.

Run:  python3 -I /home/user/Mobil/tipos-all/lab/run_0312/agents/D1.py [--validate]

Factors modelled (all other drum3d parameters stay at their defaults):
  1. Manufacturing mass tolerance of the ball set. One fixed per-ball mass vector (27 main + 7 extra)
     is generated once (SET_SEED) and kept for all 10 sims. Spread: truncated normal, sigma = 0.032 g,
     hard limit +-0.095 g around the set average (Texas Lottery limit for ping-pong-style air-machine
     balls), re-centred so the set average is exactly the nominal 3.6 g (drum3d default).
  2. Ink/paint per printed digit (ink_g_per_digit): two-digit balls 10..27 carry twice the ink of 1..9.
     Pad-print estimate: glyph ink area ~0.7 cm2 x dry film ~10 um x density ~1.45 g/cm3 ~ 1.0 mg per
     printed glyph; the number is printed 2..4 times per ball -> ~2 mg per digit (range 0.8..4 mg).
     The value is physically fixed but unknown; the 10 sims sample that uncertainty (stratified normal).
  3. Small realistic draw-to-draw variation of the same set:
     a) common hygroscopic shift of all balls from today's indoor humidity (ABS shell, equilibrium
        moisture ~0.2 % at 50 % RH -> k_w = 4e-5 per %RH -> 0.144 mg per %RH for a 3.6 g ball).
        Indoor RH from the Open-Meteo forecast for Bratislava at 18:00 (outdoor -3.0 C, RH 80 %):
        the same vapour pressure heated to 22 C gives ~15 % RH; with people, lights and HVAC 15..40 %
        (stratified over the 10 sims). Only the mass effect is used; drum3d's RH parameter stays default.
     b) per-ball random residue (dust, glove contact, abrasion), sigma = 1 mg per ball per draw.

Extra chamber: drum3d.simulate() forces the 7 extra balls to a scalar 3.6 g whenever mass_g is a per-ball
array. To give the extra balls their own fixed tolerance vector, simulate_d1() repeats simulate() line for
line (same rng consumption order) and only passes a 7-element mass array to the extra chamber. With nominal
arrays it reproduces simulate() exactly (python3 -I D1.py --validate).
"""
import json
import sys
import time
from statistics import NormalDist

sys.dont_write_bytecode = True
RUN_DIR = '/home/user/Mobil/tipos-all/lab/run_0312'
sys.path.insert(0, RUN_DIR)
import numpy as np   # noqa: E402
import drum3d        # noqa: E402

AGENT_ID, N = 'D1', 1
OUT_JSON = f'{RUN_DIR}/agents/{AGENT_ID}.json'
SEEDS = [1000 * N + i for i in range(10)]

# ---- nominal values and today's data -------------------------------------------------------------
M0 = 3.6                    # g, drum3d nominal ball mass (main and extra)
TOL_LIMIT = 0.095           # g, Texas Lottery: ping-pong-style ball within 0.095 g of the set average
TOL_SIGMA = 0.032           # g, assumed real spread of a matched set (~limit/3)
SET_SEED = 31_12_2026_1     # fixed seed of the physical ball set (not a draw seed)
INK_MEAN, INK_SD, INK_MIN, INK_MAX = 0.0020, 0.0007, 0.0008, 0.0040   # g per digit
KW_PER_RH = 4e-5            # fractional mass change per %RH (ABS equilibrium moisture ~0.2 % at 50 % RH)
RH_REF = 50.0               # %RH at which the nominal mass is defined (ISO 291 conditioning 23 C / 50 %)
RH_IN_MIN, RH_IN_MAX = 15.0, 40.0
JITTER_SD = 0.001           # g, per ball per draw
# Open-Meteo forecast for 2026-12-03 18:00 Europe/Bratislava (downloaded 08:02 CET to scratchpad)
OUT_T_C, OUT_RH, OUT_P_HPA = -3.0, 80.0, 1015.8
T_INDOOR = 22.0


def es_hpa(t_c):            # Tetens, same as drum3d.air_density
    return 6.1078 * 10 ** (7.5 * t_c / (t_c + 237.3))


RH_IN_DRY = OUT_RH * es_hpa(OUT_T_C) / es_hpa(T_INDOOR)   # ~14.8 %: outdoor air heated, no moisture added

NOTES = (
    'Magnitudes relative to the 3.6 g ball: manufacturing spread sd 30 mg = 0.84 % (realised range -74..+39 mg, '
    'heaviest ball 17, lightest 11); ink 0.8..4 mg per digit, i.e. two-digit balls are only ~2 mg = 0.06 % heavier; '
    'hygroscopic shift -1.4..-4.8 mg (0.04..0.13 %, common to all balls, so it changes no ranking); per-draw jitter 1 mg. '
    'Air drag at 12 m/s is ~0.080 N vs weight 0.035 N (drag/weight ~2.3), so the ball is air-dominated; terminal '
    'speed scales as sqrt(m), so a 0.84 % mass spread changes it by ~0.4 %. '
    'Chaos check: perturb_m = 1e-9 m changes all six main numbers and the extra number (seed 1000: '
    '[9,1,17,7,26,4]+4 -> [6,1,26,12,19,22]+6). Same seed 1000 with all defaults gives [25,2,19,7,9,26]+5, so the '
    'mass factors act as just another perturbation, far above the 1e-9 m chaos threshold. '
    'In the 10 sims corr(ball mass, times drawn) = -0.003; mean deviation of drawn balls -0.05 mg; two-digit balls '
    'were 70 % of draws vs 67 % expected: no detectable mass or ink bias. A 1 % bias in per-ball probability '
    'would need on the order of 1e5 draws to detect; with 10 sims the frequencies are pure sampling noise. '
    'Limitations: drum3d has no buoyancy (~78 mg equivalent for a 50 mm ball, common to all balls), no ball spin or '
    'off-centre mass from the printing; the real Akanis/TIPOS ball material and mass are not public, so nominal '
    '3.6 g / 50 mm is the simulator default. Extra chamber uses simulate_d1() (exactly equals simulate() for '
    'nominal masses, checked with --validate on seed 1000) so the 7 extra balls also carry tolerance deviations.'
)


def truncated_normal(rng, n, sd, lim):
    x = rng.normal(0, sd, n)
    while (bad := np.abs(x) > lim).any():
        x[bad] = rng.normal(0, sd, bad.sum())
    return x


def make_ball_set():
    """Fixed physical set: 27 main + 7 extra balls, deviations from the set average."""
    rng = np.random.default_rng(SET_SEED)
    sets = []
    for n in (27, 7):
        d = truncated_normal(rng, n, TOL_SIGMA, TOL_LIMIT)
        d -= d.mean()                                # weights are judged against the set average
        d = np.clip(d, -TOL_LIMIT, TOL_LIMIT)
        sets.append(np.round(M0 + d, 6))
    return sets


def stratified(rng, n):
    """Latin-hypercube style u in (0,1): one value per 1/n stratum, shuffled."""
    return rng.permutation((np.arange(n) + rng.uniform(0, 1, n)) / n)


def per_sim_params(base_main, base_extra):
    rng = np.random.default_rng(SET_SEED + 1)
    u_ink, u_rh = stratified(rng, 10), stratified(rng, 10)
    out = []
    for i in range(10):
        ink = float(np.clip(INK_MEAN + INK_SD * NormalDist().inv_cdf(u_ink[i]), INK_MIN, INK_MAX))
        rh_in = RH_IN_MIN + (RH_IN_MAX - RH_IN_MIN) * u_rh[i]
        dm_rh = M0 * KW_PER_RH * (rh_in - RH_REF)                   # g, common to all balls
        jr = np.random.default_rng([SET_SEED, i])
        main = np.round(base_main + dm_rh + jr.normal(0, JITTER_SD, 27), 6)
        extra = np.round(base_extra + dm_rh + jr.normal(0, JITTER_SD, 7), 6)
        out.append({
            'mass_g': main.tolist(), 'mass_g_extra_vec': extra.tolist(),
            'mass_tol_g': 0.0, 'ink_g_per_digit': round(ink, 6),
            '_derived': {'RH_indoor_pct_for_moisture': round(rh_in, 2),
                         'moisture_shift_g': round(dm_rh, 6), 'jitter_sd_g': JITTER_SD,
                         'mean_main_g_without_ink': round(float(main.mean()), 6),
                         'ink_extra_two_digit_vs_one_digit_g': round(ink, 6)},
        })
    return out


def simulate_d1(p, seed, extra_mass):
    """drum3d.simulate() with a per-ball mass array for the extra chamber as well."""
    p = dict(p)
    rng = np.random.default_rng(seed)
    main, s1 = drum3d._run(drum3d._chamber(27, p, rng), p, rng, 6)
    pe = dict(p)
    pe['mass_g'] = np.asarray(extra_mass, float)
    extra, s2 = drum3d._run(drum3d._chamber(7, pe, rng, extra=True), pe, rng, 1, extra=True)
    return {'main': main, 'extra': extra[0], 'n_steps': s1 + s2}


def sim_params(ps):
    return {k: v for k, v in ps.items() if k not in ('mass_g_extra_vec', '_derived')}


def validate():
    t = time.time()
    a = drum3d.simulate({}, SEEDS[0])
    b = simulate_d1({'mass_g': [M0] * 27}, SEEDS[0], [M0] * 7)
    print('simulate({})        :', a)
    print('simulate_d1(nominal):', b)
    print('identical:', a == b, f'({time.time() - t:.1f} s)')


def main():
    base_main, base_extra = make_ball_set()
    pps = per_sim_params(base_main, base_extra)
    sims = []
    for i, seed in enumerate(SEEDS):
        t = time.time()
        r = simulate_d1(sim_params(pps[i]), seed, pps[i]['mass_g_extra_vec'])
        sims.append({'seed': seed, 'main': r['main'], 'extra': int(r['extra'])})
        print(f'sim {i} seed {seed}: {r["main"]} + {r["extra"]}   ink={pps[i]["ink_g_per_digit"]:.4f} g'
              f'  dm_RH={pps[i]["_derived"]["moisture_shift_g"]:+.4f} g  ({time.time() - t:.1f} s)', flush=True)
    pert = dict(sim_params(pps[0]), perturb_m=1e-9)
    rp = simulate_d1(pert, SEEDS[0], pps[0]['mass_g_extra_vec'])
    perturbed = {'seed': SEEDS[0], 'main': rp['main'], 'extra': int(rp['extra'])}
    changed = (perturbed['main'] != sims[0]['main']) or (perturbed['extra'] != sims[0]['extra'])
    print('chaos check:', sims[0], '->', perturbed, '| changed:', changed)

    freq = np.bincount([x for s in sims for x in s['main']], minlength=28)[1:]
    freq_x = np.bincount([s['extra'] for s in sims], minlength=8)[1:]
    dev = base_main - M0
    result = {
        'id': AGENT_ID,
        'factors': {
            'group': 'ball mass',
            'nominal_mass_g': M0,
            'manufacturing_tolerance': {
                'limit_g': TOL_LIMIT, 'sigma_g': TOL_SIGMA, 'set_seed': SET_SEED,
                'main_set_g': base_main.tolist(), 'extra_set_g': base_extra.tolist(),
                'main_dev_range_g': [round(float(dev.min()), 4), round(float(dev.max()), 4)],
                'main_dev_sd_g': round(float(dev.std()), 4),
                'heaviest_main_ball': int(np.argmax(base_main)) + 1,
                'lightest_main_ball': int(np.argmin(base_main)) + 1},
            'ink_g_per_digit': {'mean': INK_MEAN, 'sd': INK_SD, 'range': [INK_MIN, INK_MAX],
                                'per_sim': [p['ink_g_per_digit'] for p in pps]},
            'hygroscopic_shift': {'k_w_per_pctRH': KW_PER_RH, 'RH_ref_pct': RH_REF,
                                  'outdoor_18h': {'T_C': OUT_T_C, 'RH_pct': OUT_RH, 'p_hPa': OUT_P_HPA},
                                  'RH_indoor_if_no_moisture_added_pct': round(RH_IN_DRY, 2),
                                  'RH_indoor_range_pct': [RH_IN_MIN, RH_IN_MAX],
                                  'shift_g_per_sim': [p['_derived']['moisture_shift_g'] for p in pps]},
            'per_ball_draw_jitter_sd_g': JITTER_SD,
            'mass_tol_g_param': 0.0,
            'other_params': 'drum3d defaults',
        },
        'data_sources': [
            'Texas Lottery, Drawing Procedures: "The weight of each Ping Pong style ball must fall within 0.095 grams '
            'of the average weight of the ball set" (natural rubber: 1 g). '
            'https://www.texaslottery.com/export/sites/lottery/Games/drawing_procedures.html (fetched 2026-12-03)',
            'Open-Meteo forecast Bratislava 48.15N 17.07E, 2026-12-03 18:00: -3.0 C, RH 80 %, 1015.8 hPa. '
            'https://api.open-meteo.com/v1/forecast?latitude=48.15&longitude=17.07&hourly=temperature_2m,'
            'relative_humidity_2m,surface_pressure&timezone=Europe/Bratislava&forecast_days=1',
            'Table tennis ball (Wikipedia): 40 mm, 2.7 g, polymer shell since 2015 (sanity check of size/mass class; '
            'ITTF 2.67..2.77 g window quoted from memory, not re-verified).',
            'Smartplay (ball supplier): matched sets calibrated for weight and size, validation scale 0.001 g '
            'readability (no numeric tolerance published). https://www.smartplay.com/lottery-products/drawing-ball-validation-tools',
            'Ink mass: physical estimate (pad printing, dry film 5..15 um, ink density 1.3..1.6 g/cm3); '
            'moisture: ABS equilibrium water content ~0.2 % at 50 % RH (typical datasheet value). No Akanis/TIPOS '
            'ball specification found publicly.',
        ],
        'params_per_sim': pps,
        'sims': sims,
        'chaos_check': {'base': sims[0], 'perturbed': perturbed, 'perturb_m': 1e-9, 'changed': bool(changed)},
        'freq_main_1_27': freq.tolist(),
        'freq_extra_1_7': freq_x.tolist(),
        'notes': NOTES,
    }
    with open(OUT_JSON, 'w') as f:
        json.dump(result, f, indent=1, ensure_ascii=False)
    print('saved', OUT_JSON)


if __name__ == '__main__':
    validate() if '--validate' in sys.argv else main()
