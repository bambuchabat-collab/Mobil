"""Agent D7 (N=7): ELECTROSTATIC CHARGING factor group.
Triboelectric charging of the plastic balls in dry winter indoor air -> charge_nC, and ball/wall friction -> mu_wall.
Also passes the modelled indoor RH (it is the driver of the charge model and feeds air density).
Run: python3 -I /home/user/Mobil/tipos-all/lab/run_0312/agents/D7.py
"""
import sys, json, math, time
sys.dont_write_bytecode = True
RUN = '/home/user/Mobil/tipos-all/lab/run_0312'
sys.path.insert(0, RUN)
import numpy as np
from drum3d import simulate

N = 7
DATA = '/tmp/claude-0/-home-user-Mobil/719827ba-fdad-545b-9011-edbf1daf2521/scratchpad/sim0312/D7/openmeteo.json'
OUT = RUN + '/agents/D7.json'

# ---------------------------------------------------------------- 1. outdoor air at draw time (17:00-18:00 local)
try:
    h = json.load(open(DATA))['hourly']
    sel = [i for i, t in enumerate(h['time']) if t.endswith('T17:00') or t.endswith('T18:00')]
    T_out = float(np.mean([h['temperature_2m'][i] for i in sel]))
    RH_out = float(np.mean([h['relative_humidity_2m'][i] for i in sel]))
    p_out = float(np.mean([h['surface_pressure'][i] for i in sel]))
    src_ok = True
except Exception:                     # fallback = values downloaded 2026-12-03 ~08:00 CET
    T_out, RH_out, p_out, src_ok = -3.25, 81.0, 1015.65, False

def e_sat(T_C):                       # hPa, Tetens over water (same formula as drum3d.air_density)
    return 6.1078 * 10 ** (7.5 * T_C / (T_C + 237.3))

pv_out = RH_out / 100 * e_sat(T_out)  # hPa, outdoor vapour pressure

# ---------------------------------------------------------------- 2. indoor RH model
# Outdoor air infiltrated/ventilated and heated to T_in keeps its vapour pressure; internal moisture sources add
# a vapour-pressure excess dp (EN ISO 13788 humidity classes at theta_e <= 0 C: class 1 = 270 Pa, class 2 = 540 Pa).
# Large mechanically ventilated TV studio, few people, no humidifier assumed -> dp ~ U(100, 500) Pa.
T_in = 22.0                           # = simulator default T_room_C (kept at default)
def rh_indoor(dp_Pa):
    return 100 * (pv_out + dp_Pa / 100) / e_sat(T_in)

# ---------------------------------------------------------------- 3. triboelectric charge model
# Upper bound: Gauss/breakdown limit sigma_max = eps0*E_b, E_b = 3 MV/m -> Q_G = 4 pi r^2 eps0 E_b (~209 nC for r=25 mm).
# Real tribo-charged polymer spheres carry a fraction f of it (f ~ 0.05-0.15 in dry air) -> median f = 0.08.
# Humidity: surface conduction of plastics kills charge roughly exponentially in RH. Calibrated on the classic ESD table
# (ESD Assoc./MIL-HDBK-263): carpet 35 kV @10-25% RH vs 1.5 kV @65-90%; vinyl 12 kV vs 0.25 kV; poly bag 20 kV vs 1.2 kV
# -> e-folding RH_c = 60%/ln(ratio) = 15.5-21 % -> RH_c ~ N(18, 2) %.
# Q(RH) = f * Q_G * exp(-(RH - 10)/RH_c), capped at Q_G. All balls same sign (all charged against the same wall).
EPS0, KE, E_B = 8.854e-12, 8.99e9, 3.0e6
r_ball = 0.025
Q_G_nC = 4 * math.pi * r_ball ** 2 * EPS0 * E_B * 1e9
def charge_nC(RH, f, RHc):
    return min(Q_G_nC, f * Q_G_nC * math.exp(-(RH - 10.0) / RHc))

# ---------------------------------------------------------------- 4. wall friction model
# mu_nom = 0.10 = simulator nominal (RH 45). Dry air removes the adsorbed water film on PMMA/PS-type contacts ->
# assumed weak sensitivity: +s_RH*(45-RH)/100 with s_RH = 0.5 (=> ~ +10 % at RH 25 %).
# Electro-adhesion: image force of the ball charge in the dielectric wall (PMMA eps_r ~ 3 -> beta = (e-1)/(e+1) = 0.5)
# adds to the normal load: F_img = KE*beta*q^2/(2r)^2, relative to typical sliding normal load N_typ ~ m v^2/R ~ 0.1 N.
# Surface-state/material scatter: lognormal sigma_ln = 0.15.
def mu_wall(RH, q_nC, scatter):
    F_img = KE * 0.5 * (q_nC * 1e-9) ** 2 / (2 * r_ball) ** 2
    return 0.10 * (1 + 0.5 * (45 - RH) / 100) * (1 + F_img / 0.1) * scatter

# ---------------------------------------------------------------- 5. per-sim parameter draws (stratified, fixed rng)
prng = np.random.default_rng(70312)
u_dp = (prng.permutation(10) + prng.uniform(0, 1, 10)) / 10        # Latin-hypercube in dp
params, meta = [], []
for i in range(10):
    dp = 100 + 400 * u_dp[i]
    RH = rh_indoor(dp)
    f = 0.08 * math.exp(prng.normal(0, 0.4))
    RHc = prng.normal(18, 2)
    q = charge_nC(RH, f, RHc)
    sc = math.exp(prng.normal(0, 0.15))
    mu = mu_wall(RH, q, sc)
    params.append({'charge_nC': round(float(q), 3), 'mu_wall': round(float(mu), 4), 'RH': round(float(RH), 2)})
    meta.append({'dp_Pa': round(float(dp), 1), 'f_gauss': round(f, 4), 'RH_c': round(RHc, 2), 'mu_scatter': round(sc, 4),
                 'F_coulomb_contact_over_weight': round(KE * (q * 1e-9) ** 2 / (2 * r_ball) ** 2 / (3.6e-3 * 9.81), 5)})

# ---------------------------------------------------------------- 6. simulations
sims = []
for i in range(10):
    seed = 1000 * N + i; t0 = time.time()
    r = simulate(params[i], seed)
    sims.append({'seed': seed, 'main': [int(x) for x in r['main']], 'extra': int(r['extra'])})
    print(i, params[i], sims[-1], f'{time.time() - t0:.1f}s', flush=True)

pp = dict(params[0]); pp['perturb_m'] = 1e-9
rp = simulate(pp, 1000 * N)
chaos = {'base': {'seed': 1000 * N, 'main': sims[0]['main'], 'extra': sims[0]['extra']},
         'perturbed': {'seed': 1000 * N, 'perturb_m': 1e-9, 'main': [int(x) for x in rp['main']], 'extra': int(rp['extra'])}}
chaos['changed'] = chaos['base']['main'] != chaos['perturbed']['main'] or chaos['base']['extra'] != chaos['perturbed']['extra']
print('chaos', chaos, flush=True)

fr = [m['F_coulomb_contact_over_weight'] for m in meta]
q_all = [p['charge_nC'] for p in params]; mu_all = [p['mu_wall'] for p in params]; rh_all = [p['RH'] for p in params]
out = {
    'id': 'D7',
    'factors': {
        'group': 'electrostatic charging (triboelectric) + wall friction',
        'outdoor_17-18h': {'T_C': round(T_out, 2), 'RH_pct': round(RH_out, 1), 'p_hPa': round(p_out, 2),
                           'pv_hPa': round(pv_out, 3), 'from_file': src_ok},
        'indoor_model': 'RH_in = (pv_out + dp)/e_s(22 C); dp ~ U(100,500) Pa (EN ISO 13788 class ~1-2)',
        'RH_in_range_pct': [min(rh_all), max(rh_all)],
        'Q_gauss_limit_nC': round(Q_G_nC, 1),
        'charge_model': 'Q = f*Q_G*exp(-(RH-10)/RH_c), f~LN(0.08,0.4), RH_c~N(18,2)%',
        'charge_nC_range': [min(q_all), max(q_all)],
        'mu_model': 'mu = 0.10*(1+0.5*(45-RH)/100)*(1+F_img/0.1N)*LN(1,0.15)',
        'mu_wall_range': [min(mu_all), max(mu_all)],
        'other_params': 'defaults (T_room_C 22, p_hPa 1013, etc.)',
    },
    'data_sources': [
        'https://api.open-meteo.com/v1/forecast?latitude=48.15&longitude=17.07&hourly=temperature_2m,relative_humidity_2m,surface_pressure,dew_point_2m&timezone=Europe/Bratislava&forecast_days=1 (fetched 2026-12-03; 17:00 -3.5C/82%/1015.5hPa, 18:00 -3.0C/80%/1015.8hPa)',
        'EN ISO 13788 internal humidity classes (vapour-pressure excess 270/540 Pa at theta_e<=0 C)',
        'Air breakdown field ~3 MV/m (Gauss limit for surface charge, sigma_max = eps0*E_b ~ 26.6 uC/m^2)',
        'ESD Association / MIL-HDBK-263 table of electrostatic voltages vs RH (10-25% vs 65-90%) for RH e-folding',
        'Tetens saturation vapour pressure (as in drum3d.air_density)',
    ],
    'params_per_sim': params,
    'param_draw_details': meta,
    'sims': sims,
    'chaos_check': chaos,
    'notes': (f'Indoor RH {min(rh_all):.0f}-{max(rh_all):.0f}% (dry winter, outdoor dew point ~-6 C). Charge '
              f'{min(q_all):.1f}-{max(q_all):.1f} nC per ball gives a contact Coulomb force of '
              f'{100*min(fr):.2f}-{100*max(fr):.1f}% of ball weight (0.035 N), same order vs jet drag (~0.03 N); '
              f'the image-force contribution to wall friction is <={100*max(fr)*0.5*0.0353/0.1:.1f}%. mu_wall varies '
              'mostly by assumed surface scatter. Simulator gives all balls the same constant charge and no wall '
              'counter-charge (real chamber charge partly screens the field). Chaos check: a 1e-9 m initial offset '
              'already changes the draw, so these factors alter WHICH numbers come out only as a re-seeding of chaos '
              '- they carry no predictive power.'),
}
json.dump(out, open(OUT, 'w'), ensure_ascii=False, indent=1)
print('written', OUT)
