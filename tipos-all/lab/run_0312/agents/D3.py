"""Agent D3 (N=3): STUDIO TEMPERATURE AND HUMIDITY for the Extra vyplata drum simulation, 3.12.2026.

Run:  python3 -I /home/user/Mobil/tipos-all/lab/run_0312/agents/D3.py
Writes agents/D3.json next to this script.

Chain:  Bratislava outdoor weather 17:00-18:00 CET (open-meteo)
        -> outdoor water-vapour pressure e_out
        -> studio MD C (heating season, HVAC, TV lights, people)  -> T_room, e_in
        -> air inside the drum (blower + light absorbed by acrylic) -> T_drum, RH_drum
        -> simulate(params={'T_room_C': T_drum, 'RH': RH_drum}, seed=3000+i)
drum3d uses T_room_C for air density AND restitution (e = restitution - 0.002*(T-22)),
and RH only for air density. Everything else stays at defaults.
"""
import importlib.util
import json
import os
import statistics
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)
_spec = importlib.util.spec_from_file_location('drum3d', os.path.join(RUN, 'drum3d.py'))
drum3d = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(drum3d)

AGENT_ID, N = 'D3', 3
N_SIM = 10

# ---------------------------------------------------------------- data (downloaded 3.12.2026 ~08:01 CET)
# https://api.open-meteo.com/v1/forecast?latitude=48.15&longitude=17.07&hourly=temperature_2m,
#   relative_humidity_2m,surface_pressure&timezone=Europe/Bratislava&forecast_days=1
# grid point 48.157 N 17.057 E, 176 m a.s.l.; timezone GMT+1 (= CET)
WX = {
    '17:00': {'T_C': -3.5, 'RH': 82.0, 'p_hPa': 1015.5, 'Td_C': -6.1, 'cloud_pct': 99, 'wind_kmh': 12.8},
    '18:00': {'T_C': -3.0, 'RH': 80.0, 'p_hPa': 1015.8, 'Td_C': -6.0, 'cloud_pct': 97, 'wind_kmh': 13.6},
}

RHO_CP = 1.2 * 1005.0          # J/(m^3 K), volumetric heat capacity of room air
R_DRUM = 0.30                  # m, drum3d default


def es(T_C):
    """Saturation vapour pressure over water, hPa (Tetens, the same formula drum3d.air_density uses)."""
    return 6.1078 * 10 ** (7.5 * T_C / (T_C + 237.3))


def td_from_e(e_hPa):
    """Inverse Tetens: dew point (deg C) for vapour pressure e (hPa)."""
    a = np.log10(e_hPa / 6.1078)
    return 237.3 * a / (7.5 - a)


def lhs(rng, n):
    """One Latin-hypercube column: one uniform draw in each of n strata, shuffled."""
    return (rng.permutation(n) + rng.uniform(0, 1, n)) / n


def u(q, lo, hi):
    return lo + (hi - lo) * q


def build_inputs():
    rng = np.random.default_rng(30312)          # design RNG (independent from simulation seeds)
    nd = statistics.NormalDist()
    q = {k: lhs(rng, N_SIM) for k in (
        'w_time', 'dTd', 'T_set', 'ctrl', 'P_light', 'f_zone', 'Q_supply', 'n_people',
        'de_int', 'RH_set', 'P_fan', 'f_fan', 'Q_fan', 'E_abs')}
    humid_on = np.zeros(N_SIM, bool)
    humid_on[rng.permutation(N_SIM)[:3]] = True      # prior P(humidifier running) = 0.3
    rows = []
    for i in range(N_SIM):
        w = q['w_time'][i]                                         # moment between 17:00 and 18:00
        a, b = WX['17:00'], WX['18:00']
        T_out = (1 - w) * a['T_C'] + w * b['T_C']
        RH_out = (1 - w) * a['RH'] + w * b['RH']
        e_out0 = RH_out / 100 * es(T_out)                          # hPa
        dTd = 1.0 * nd.inv_cdf(min(max(q['dTd'][i], 1e-6), 1 - 1e-6))   # forecast error of dew point, sd 1 K
        Td_out = td_from_e(e_out0) + dTd
        e_out = es(Td_out)
        # --- studio air temperature in the set zone
        T_set = u(q['T_set'][i], 20.5, 23.0)                       # HVAC set point (EN 16798-1 cat. II: 20-24 C)
        ctrl = u(q['ctrl'][i], -0.5, 0.5)                           # thermostat dead band / control error
        P_light = u(q['P_light'][i], 2000, 8000)                   # W, set lighting rig (LED + some tungsten)
        n_people = int(round(u(q['n_people'][i], 6, 14)))          # presenter, commission, crew
        P_int = P_light + 75.0 * n_people                          # W sensible
        f_zone = u(q['f_zone'][i], 0.4, 0.6)                       # share of that heat staying in the set zone
        Q_supply = u(q['Q_supply'][i], 1.5, 3.5)                   # m^3/s supply air of the studio
        dT_light = f_zone * P_int / (RHO_CP * Q_supply)            # K over set point at the drum position
        T_room = T_set + dT_light + ctrl
        # --- studio humidity: outdoor vapour pressure + internal moisture excess (EN ISO 13788 classes)
        de_int = u(q['de_int'][i], 1.0, 4.5)                       # hPa; class 1 = 2.7, class 2 = 5.4 at Te<=0 C
        e_nat = e_out + de_int
        RH_set = u(q['RH_set'][i], 30.0, 40.0)
        e_in = max(e_nat, RH_set / 100 * es(T_set)) if humid_on[i] else e_nat
        RH_room = 100 * e_in / es(T_room)
        # --- air inside the closed drum: room air drawn in by the blower, heated by it and by light on acrylic
        P_fan = u(q['P_fan'][i], 100, 250)                         # W electric
        f_fan = u(q['f_fan'][i], 0.6, 0.9)                         # share of it ending up in the air stream
        Q_fan = u(q['Q_fan'][i], 0.08, 0.15)                       # m^3/s through the drum
        E_abs = u(q['E_abs'][i], 5, 40)                            # W/m^2 light/IR absorbed by the acrylic
        dT_fan = f_fan * P_fan / (RHO_CP * Q_fan)
        dT_rad = E_abs * np.pi * R_DRUM ** 2 / (RHO_CP * Q_fan)
        T_drum = T_room + dT_fan + dT_rad
        RH_drum = 100 * e_in / es(T_drum)                          # same vapour pressure, warmer air
        rho = drum3d.air_density(T_drum, 1013, RH_drum)            # p left at default (not my group)
        rows.append({
            'i': i,
            'outdoor': {'w_17_18': round(w, 3), 'T_out_C': round(T_out, 2), 'RH_out': round(RH_out, 1),
                        'dTd_forecast_err_K': round(dTd, 2), 'Td_out_C': round(Td_out, 2),
                        'e_out_hPa': round(e_out, 3)},
            'studio': {'T_set_C': round(T_set, 2), 'ctrl_K': round(ctrl, 2), 'P_light_W': round(P_light),
                       'n_people': n_people, 'f_zone': round(f_zone, 2), 'Q_supply_m3s': round(Q_supply, 2),
                       'dT_light_K': round(dT_light, 2), 'T_room_C': round(T_room, 2),
                       'de_int_hPa': round(de_int, 2), 'humidifier_on': bool(humid_on[i]),
                       'RH_set': round(RH_set, 1) if humid_on[i] else None,
                       'e_in_hPa': round(e_in, 3), 'RH_room': round(RH_room, 1)},
            'drum': {'P_fan_W': round(P_fan), 'f_fan': round(f_fan, 2), 'Q_fan_m3s': round(Q_fan, 3),
                     'E_abs_Wm2': round(E_abs, 1), 'dT_fan_K': round(dT_fan, 2), 'dT_rad_K': round(dT_rad, 3),
                     'T_drum_C': round(T_drum, 2), 'RH_drum': round(RH_drum, 1)},
            'effect_in_sim': {'rho_kg_m3': round(rho, 5),
                              'restitution_eff': round(0.80 - 0.002 * (T_drum - 22), 4),
                              'U_jet_eff_m_s': round(12.0 * (1.25 / rho) ** 0.5, 3)},
            'params': {'T_room_C': float(round(T_drum, 2)), 'RH': float(round(RH_drum, 1))},
        })
    return rows


def main():
    rows = build_inputs()
    sims = []
    for r in rows:
        seed = 1000 * N + r['i']
        t0 = time.time()
        res = drum3d.simulate(r['params'], seed)
        print(f"sim {r['i']} seed {seed} T={r['params']['T_room_C']} RH={r['params']['RH']} "
              f"-> {res['main']} + {res['extra']}  ({time.time() - t0:.1f}s)", flush=True)
        sims.append({'seed': seed, 'main': [int(x) for x in res['main']], 'extra': int(res['extra'])})
    pp = dict(rows[0]['params'], perturb_m=1e-9)
    res = drum3d.simulate(pp, 1000 * N)
    pert = {'seed': 1000 * N, 'main': [int(x) for x in res['main']], 'extra': int(res['extra']), 'perturb_m': 1e-9}
    base = dict(sims[0])
    changed = (pert['main'] != base['main']) or (pert['extra'] != base['extra'])
    print('chaos check:', base, '->', pert, 'changed' if changed else 'unchanged', flush=True)

    T = [r['params']['T_room_C'] for r in rows]; H = [r['params']['RH'] for r in rows]
    rho = [r['effect_in_sim']['rho_kg_m3'] for r in rows]
    e_eff = [r['effect_in_sim']['restitution_eff'] for r in rows]
    U = [r['effect_in_sim']['U_jet_eff_m_s'] for r in rows]
    out = {
        'id': AGENT_ID,
        'factors': {
            'group': 'studio temperature and humidity (studio MD C, STVR Mlynska dolina, Bratislava)',
            'set_params': ['T_room_C', 'RH'],
            'meaning': 'T_room_C and RH are the conditions of the air INSIDE the drum (room air at the drum '
                       'position + heating by the blower and by light absorbed in the acrylic). Balls '
                       'equilibrate with that air within ~10 s (3.6 g shell, forced convection), so the same '
                       'temperature drives drum3d restitution term -0.002*(T-22).',
            'model': {
                'outdoor': 'linear interpolation 17:00-18:00 CET; e_out = RH/100*es(T); dew point +N(0,1 K) forecast error',
                'T_room': 'T_set U(20.5,23.0) + dT_light + ctrl U(-0.5,0.5); '
                          'dT_light = f_zone*(P_light + 75 W*n_people)/(rho*cp*Q_supply), '
                          'P_light U(2,8) kW, n_people 6-14, f_zone U(0.4,0.6), Q_supply U(1.5,3.5) m3/s',
                'e_in': 'e_out + de_int, de_int U(1.0,4.5) hPa (EN ISO 13788 internal humidity classes, '
                        'class 1 = 2.7 hPa, class 2 = 5.4 hPa at Te<=0 C); humidifier running with prior 0.3 '
                        '(3 of 10 sims): e_in = max(e_in, RH_set*es(T_set)), RH_set U(30,40)%',
                'T_drum': 'T_room + f_fan*P_fan/(rho*cp*Q_fan) + E_abs*pi*R^2/(rho*cp*Q_fan); '
                          'P_fan U(100,250) W, f_fan U(0.6,0.9), Q_fan U(0.08,0.15) m3/s, E_abs U(5,40) W/m2',
                'RH_drum': '100*e_in/es(T_drum) (vapour pressure conserved on heating)',
                'sampling': 'Latin hypercube over 10 sims, design RNG seed 30312; simulation seed = 3000+i',
            },
            'ranges': {'T_room_C': [min(T), max(T)], 'RH': [min(H), max(H)], 'rho_kg_m3': [min(rho), max(rho)],
                       'restitution_eff': [min(e_eff), max(e_eff)], 'U_jet_eff_m_s': [min(U), max(U)]},
            'outdoor_used': WX,
            'per_sim_inputs': rows,
        },
        'data_sources': [
            'open-meteo forecast for 48.15N 17.07E, 3.12.2026, hourly T/RH/surface pressure (+dew point, cloud, '
            'wind), downloaded ~08:01 CET; raw JSON in scratchpad sim0312/D3/openmeteo_forecast.json and '
            'openmeteo_extended.json',
            'drum3d.py air_density (Tetens) and restitution temperature term',
            'EN 16798-1 (indoor environment, category II heating-season operative temperature ~20-24 C)',
            'EN ISO 13788 Annex A internal humidity classes (moisture excess at Te<=0 C)',
            'Engineering estimates (no public data on STVR MD C HVAC, lighting rig or Akanis blower): '
            'lighting 2-8 kW, supply air 1.5-3.5 m3/s, blower 100-250 W, 0.08-0.15 m3/s',
        ],
        'params_per_sim': [r['params'] for r in rows],
        'sims': sims,
        'chaos_check': {'base': base, 'perturbed': pert, 'changed': bool(changed)},
        'notes': [
            'Outdoor 17-18 CET: -3.5..-3.0 C, RH 82..80 %, dew point ~-6 C, e_out ~3.9 hPa, p 1015.5-1015.8 hPa '
            '(pressure not set: other group; default 1013).',
            'Heated to ~23-25 C the same air would have RH ~14 %; internal moisture lifts it to ~20-30 %, '
            'a humidifier (if any) to ~30-40 %. Inside the drum (blower +0.4-2 K) RH is a few % lower.',
            f'Spread across sims: T {min(T):.1f}-{max(T):.1f} C, RH {min(H):.0f}-{max(H):.0f} %, '
            f'rho {min(rho):.4f}-{max(rho):.4f} kg/m3 (~{100 * (max(rho) / min(rho) - 1):.1f} %), '
            f'effective restitution {min(e_eff):.4f}-{max(e_eff):.4f}.',
            'In drum3d the jet speed is scaled U = 12*sqrt(1.25/rho), so dynamic pressure and thus drag on '
            'slow balls does not depend on rho at all; density enters only through the ~0.5 % change of jet '
            'speed and drag on fast balls. Humidity enters only via rho (RH 20 -> 40 % changes rho by ~0.25 %). '
            f'Temperature also lowers restitution by 0.002/K (dT +{min(T) - 22:.2f}..+{max(T) - 22:.2f} K vs 22 C '
            f'-> {0.8 - max(e_eff):.4f}..{0.8 - min(e_eff):.4f} below 0.80).',
            'Sign caveat: drum3d makes warm balls less bouncy; for hollow rubber balls rebound usually grows '
            'with temperature, for hard thermoplastic shells the change is small. Kept the shared model.',
            'Not set (other groups): in real dry winter air (RH ~20 %) the strongest humidity channel would be '
            'triboelectric charging of plastic balls (charge_nC), which drum3d keeps separate.',
            'Chaos: a 1e-9 m change of initial positions ' + ('changes' if changed else 'does not change') +
            ' the drawn numbers, so per-sim differences come from chaos/seeds, not from T/RH.',
        ],
    }
    with open(os.path.join(HERE, AGENT_ID + '.json'), 'w') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    print('wrote', os.path.join(HERE, AGENT_ID + '.json'))


if __name__ == '__main__':
    main()
