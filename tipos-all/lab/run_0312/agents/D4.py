"""D4 (N=4): atmospheric pressure and air density for the Extra vyplata drum, 3.12.2026, 18:00 CET.

Run: python3 -I /home/user/Mobil/tipos-all/lab/run_0312/agents/D4.py
Varies only p_hPa (all other simulate() parameters stay at their defaults).

p_hPa (air in the drum) = p_sfc(192 m, 18:00) + forecast error
                          + hypsometric correction 192 m -> studio altitude z
                          + (stack effect + HVAC overpressure + wind on facade + drum overpressure) / 100

Data (downloaded 3.12.2026 ~09:00 CET into scratchpad/sim0312/D4/, values copied here so the run is reproducible):
  open-meteo forecast, best_match, grid point elevation 176 m: surface_pressure 18:00 = 1015.8 hPa, T = -3.0 C, RH = 80 %
  open-meteo multi-model at 48.152 N 17.069 E (elevation 192 m), surface_pressure 18:00:
      icon 1013.7, ecmwf_ifs025 1014.1, gfs 1013.0, meteofrance 1013.1, ukmo 1011.5 hPa; wind 10 m 6.5-13.6 km/h
  open-meteo current 09:00 (192 m): surface_pressure 1013.2 hPa, T -5.0 C
  METAR LZIB 030800Z ... M05/M06 Q1037 (airport, 133 m) -> cross-check of the 09:00 value
  open-meteo elevation API: 192 m at the studio point, 145-215 m within ~400 m (Mlynska dolina valley side)
"""
import json, os, sys, time
from statistics import NormalDist, mean, pstdev
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from drum3d import simulate, air_density  # noqa: E402

N = 4; ID = 'D4'
G = 9.80665; RD = 287.05

# ---------- 1. real data -> reference surface pressure at 192 m, 18:00 CET ----------
T18_C, RH18 = -3.0, 80.0                                     # open-meteo best_match 18:00
es = 6.1078 * 10 ** (7.5 * T18_C / (T18_C + 237.3))          # hPa (Tetens, same as drum3d)
q = 0.622 * RH18 / 100 * es / 1013.0
TV = (T18_C + 273.15) * (1 + 0.61 * q)                       # virtual temperature, K
HYP = G / (RD * TV)                                          # 1/m, p(z) = p0 exp(-HYP dz)

def p_at(p0, z0, z):
    return p0 * np.exp(-HYP * (z - z0))

models_192 = {'icon_seamless': 1013.7, 'ecmwf_ifs025': 1014.1, 'gfs_seamless': 1013.0,
              'meteofrance_seamless': 1013.1, 'ukmo_seamless': 1011.5}
best_match_176 = 1015.8
ens = list(models_192.values()) + [float(p_at(best_match_176, 176.0, 192.0))]
P_REF = mean(ens)                     # hPa at 192 m, 18:00
SIG_FC = max(pstdev(ens), 0.5)        # forecast spread, hPa

# cross-check with the 09:00 observation: QNH -> QFE at 133 m (ISA reduction) -> 192 m (real cold air)
qfe_133 = 1037.0 * (1 - 0.0065 * 133 / 288.15) ** 5.2559
p192_obs_09 = float(p_at(qfe_133, 133.0, 192.0))           # compare with open-meteo current 1013.2

# ---------- 2. building / machine pressure terms (Pa) ----------
T_IN_C = 22.0                                                # drum3d default room temperature
rho_out = P_REF * 100 / (RD * TV)
rho_in = air_density(T_IN_C, P_REF, 45)
STACK_PA_PER_M = (rho_out - rho_in) * G                      # ~1.1 Pa/m below the neutral plane
# studio MD C on the ground floor; neutral pressure plane 5 m (low studio block) .. 50 m (linked to the 107 m STV tower)
H_NPL = (5.0, 50.0)
HVAC_PA = (0.0, 15.0)        # studio AHU kept at slight overpressure (typical +2.5..+12.5 Pa design, ASHRAE)
WIND_MS = 13.6 / 3.6         # max of model 10 m wind at 18:00
WIND_PA = 0.3 * 0.5 * rho_out * WIND_MS ** 2                 # internal-pressure coefficient +-0.3 -> +-2.7 Pa
DRUM_PA = (20.0, 100.0)      # blower static overpressure inside the closed drum vs room (order of 0.5 rho U^2 = 86 Pa)
Z_STUDIO = (150.0, 200.0)    # m a.s.l.

# ---------- 3. 10 parameter sets (Latin hypercube, fixed RNG) ----------
rng = np.random.default_rng(1000 * N + 312)
def lhs(n):
    return (rng.permutation(n) + rng.random(n)) / n

n = 10
u_fc, u_z, u_npl, u_hvac, u_wind, u_drum = (lhs(n) for _ in range(6))
nd = NormalDist(0, SIG_FC)
rows = []
for i in range(n):
    fc = nd.inv_cdf(u_fc[i])
    z = Z_STUDIO[0] + (Z_STUDIO[1] - Z_STUDIO[0]) * u_z[i]
    p_out = float(p_at(P_REF + fc, 192.0, z))
    stack = -STACK_PA_PER_M * (H_NPL[0] + (H_NPL[1] - H_NPL[0]) * u_npl[i])
    hvac = HVAC_PA[0] + (HVAC_PA[1] - HVAC_PA[0]) * u_hvac[i]
    wind = WIND_PA * (2 * u_wind[i] - 1)
    drum = DRUM_PA[0] + (DRUM_PA[1] - DRUM_PA[0]) * u_drum[i]
    p = float(round(p_out + (stack + hvac + wind + drum) / 100, 2))
    rho = air_density(22, p, 45)
    rows.append(dict(i=i, forecast_err_hPa=round(fc, 3), z_studio_m=round(z, 1), p_outdoor_hPa=round(p_out, 2),
                     stack_Pa=round(stack, 1), hvac_Pa=round(hvac, 1), wind_Pa=round(wind, 1), drum_Pa=round(drum, 1),
                     p_hPa=p, rho_kg_m3=round(rho, 5)))

# ---------- 4. run ----------
rho0 = air_density(22, 1013, 45)
sims, params = [], []
t0 = time.time()
for r in rows:
    prm = {'p_hPa': r['p_hPa']}
    params.append(prm)
    out = simulate(prm, seed=1000 * N + r['i'])
    sims.append({'seed': 1000 * N + r['i'], 'main': out['main'], 'extra': int(out['extra'])})
    print(r['i'], prm, out['main'], out['extra'], f'{time.time() - t0:.0f}s', flush=True)

base = sims[0]
pert = simulate(dict(params[0], perturb_m=1e-9), seed=1000 * N)
pert = {'main': pert['main'], 'extra': int(pert['extra'])}
changed = (pert['main'] != base['main']) or (pert['extra'] != base['extra'])
print('chaos', base, pert, 'changed' if changed else 'same')

# sensitivity at the same seed: default 1013 hPa vs sim-0 pressure
same_seed_default = simulate({}, seed=1000 * N)

# ---------- 5. magnitudes ----------
drho = [r['rho_kg_m3'] / rho0 - 1 for r in rows]
v_term = lambda rho: np.sqrt(2 * 3.6e-3 * 9.81 / (rho * 0.47 * np.pi * 0.025 ** 2))
factors = {
    'group': 'atmospheric pressure and air density',
    'varied_param': 'p_hPa (T_room_C=22, RH=45 left at defaults: other agents own them)',
    'formula': 'p_hPa = [P_ref(192 m,18:00) + dp_fc] * exp(-g (z-192)/(Rd Tv)) + (dp_stack + dp_hvac + dp_wind + dp_drum)/100',
    'P_ref_192m_18h_hPa': round(P_REF, 2), 'sigma_forecast_hPa': round(SIG_FC, 2),
    'ensemble_192m_hPa': [round(x, 2) for x in ens],
    'obs_check_09h_192m_hPa': {'from_METAR_LZIB_Q1037': round(p192_obs_09, 2), 'open_meteo_current': 1013.2},
    'T18_C': T18_C, 'RH18': RH18, 'Tv_K': round(TV, 2), 'dp_dz_hPa_per_m': round(P_REF * HYP, 4),
    'z_studio_m_range': Z_STUDIO, 'stack_Pa_per_m': round(STACK_PA_PER_M, 3), 'neutral_plane_m_range': H_NPL,
    'hvac_Pa_range': HVAC_PA, 'wind_Pa_amplitude': round(WIND_PA, 2), 'drum_overpressure_Pa_range': DRUM_PA,
    'per_sim_breakdown': rows,
    'p_hPa_range': [min(r['p_hPa'] for r in rows), max(r['p_hPa'] for r in rows)],
    'rho_kg_m3_range': [min(r['rho_kg_m3'] for r in rows), max(r['rho_kg_m3'] for r in rows)],
    'rho_default_1013': round(rho0, 5),
    'rel_rho_change_vs_default': [round(min(drho), 5), round(max(drho), 5)],
    'jet_speed_change': 'U = air_speed*sqrt(1.25/rho) -> dU/U = -0.5 drho/rho; rho*U^2 (drag on a resting ball) is invariant',
    'terminal_velocity_m_s': [round(float(v_term(max(r['rho_kg_m3'] for r in rows))), 4),
                              round(float(v_term(min(r['rho_kg_m3'] for r in rows))), 4)],
    'magnitude_note': 'stack+HVAC+wind: -0.6..+0.2 hPa, drum blower +0.2..+1.0 hPa (each <1e-3 of p); altitude 150-200 m: -1.0..+5.4 hPa; forecast spread +-0.85 hPa; pressure tendency today ~0.1 hPa/h',
}
result = {
    'id': ID,
    'factors': factors,
    'data_sources': [
        'https://api.open-meteo.com/v1/forecast?latitude=48.15&longitude=17.07&hourly=temperature_2m,relative_humidity_2m,surface_pressure,pressure_msl&timezone=Europe/Bratislava&forecast_days=1 (best_match, 176 m: 18:00 sp 1015.8 hPa, T -3.0 C, RH 80 %)',
        'https://api.open-meteo.com/v1/forecast?latitude=48.152&longitude=17.069&hourly=surface_pressure,...&models=icon_seamless,ecmwf_ifs025,gfs_seamless,meteofrance_seamless,ukmo_seamless (192 m, 18:00 sp 1013.7/1014.1/1013.0/1013.1/1011.5 hPa)',
        'https://api.open-meteo.com/v1/forecast?latitude=48.152&longitude=17.069&current=surface_pressure,... (09:00: 1013.2 hPa at 192 m, -5.0 C)',
        'https://aviationweather.gov/api/data/metar?ids=LZIB&hours=6&format=raw (METAR LZIB 030800Z M05/M06 Q1037)',
        'https://api.open-meteo.com/v1/elevation (studio point 192 m; 145-215 m within ~400 m; LZIB 131 m)',
        'physics: hypsometric equation; stack effect dp=(rho_out-rho_in) g h; ASHRAE building pressurization +2.5..12.5 Pa; drum blower overpressure ~0.5 rho U^2',
        'raw downloads: /tmp/claude-0/-home-user-Mobil/719827ba-fdad-545b-9011-edbf1daf2521/scratchpad/sim0312/D4/',
    ],
    'params_per_sim': params,
    'sims': sims,
    'chaos_check': {'base': {'main': base['main'], 'extra': base['extra']}, 'perturbed': pert,
                    'perturb_m': 1e-9, 'changed': bool(changed)},
    'notes': (f"Only p_hPa varied: {factors['p_hPa_range'][0]}-{factors['p_hPa_range'][1]} hPa vs default 1013 "
              f"(rho {factors['rho_kg_m3_range'][0]}-{factors['rho_kg_m3_range'][1]} kg/m3, "
              f"{100*min(drho):+.2f}..{100*max(drho):+.2f} % vs default). Altitude (150-200 m) dominates (~{P_REF*HYP:.3f} hPa/m), "
              f"forecast spread {SIG_FC:.2f} hPa, building stack/HVAC/wind/drum terms together < 1.5 hPa. "
              f"Same seed {1000*N} with default params: {same_seed_default['main']} + {same_seed_default['extra']} "
              f"vs sim0 {base['main']} + {base['extra']}. "
              f"Chaos check (perturb 1e-9 m): {'numbers CHANGED' if changed else 'numbers unchanged'}. "
              "Pressure enters only via rho; with the constant-pressure fan rho*U^2 is invariant, so the systematic effect "
              f"is at most {50*max(abs(x) for x in drho):.2f} % in jet speed / terminal velocity; any difference between sims is chaotic amplification, not a bias "
              "toward particular numbers."),
}
out_path = os.path.join(HERE, f'{ID}.json')
with open(out_path, 'w') as f:
    json.dump(result, f, ensure_ascii=False, indent=1)
print('saved', out_path, f'{time.time() - t0:.0f}s')
