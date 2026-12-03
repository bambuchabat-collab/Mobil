"""Agent D6 (N=6): BLOWER AND AIRFLOW factor group for drum3d.simulate().

Factors: fan speed variation, mains voltage/frequency fluctuation (Slovak grid 230 V / 50 Hz,
Continental Europe synchronous area), intake filter clogging, turbulence intensity, jet radius.
Run:  python3 -I /home/user/Mobil/tipos-all/lab/run_0312/agents/D6.py
"""
import sys, os, json, datetime as dt
import numpy as np

RUN = '/home/user/Mobil/tipos-all/lab/run_0312'
sys.path.insert(0, RUN)                       # -I does not add the script dir; drum3d lives one level up
from drum3d import simulate

N = 6
DATA = '/tmp/claude-0/-home-user-Mobil/719827ba-fdad-545b-9011-edbf1daf2521/scratchpad/sim0312/D6'
OUT_JSON = os.path.join(RUN, 'agents', 'D6.json')
CET = dt.timezone(dt.timedelta(hours=1))

# ---------------------------------------------------------------- nominal machine values (drum3d defaults)
U0, TI0, JR0 = 12.0, 0.35, 0.12             # air_speed m/s, turbulence fraction, jet_radius m

# ---------------------------------------------------------------- blower model constants (assumed, see notes)
S0 = 0.05          # rated slip of a small 2-pole induction motor (2850/3000 rpm) driving the blower
V_NOM = 230.0      # V, STN EN 50160 nominal
V_FLUCT = 0.01     # +-1 % short-term voltage fluctuation (task spec; EN 50160 allows +-10 %)
FAN_SIGMA = 0.01   # 1 % sigma: setpoint repeatability + winding warm-up (Cu +0.39 %/K raises rotor R -> slip)
P_SHUT = 1000.0    # Pa, blower shut-off pressure (normalised fan curve dP = P_SHUT - 400*q^2)
P_SYS = 540.0      # Pa, chamber + nozzle + ducts at nominal flow
P_FILT0 = 60.0     # Pa, clean G4 intake filter at nominal flow
CLOG_RANGE = (1.0, 2.5)   # filter dP / clean dP: clean .. moderately loaded (final ~4x is replacement)
TI_SIGMA = 0.05    # 5 % run-to-run sigma in turbulence intensity (blade passing, inlet conditions)
SPREAD0, SPREAD_SIGMA = 0.096, 0.003   # round-jet spreading rate dr/dx (0.086..0.11 in literature)


def load_freq(fn):
    d = json.load(open(fn))
    t = np.array(d['unix_seconds'], float)
    f = np.array([np.nan if x is None else x for x in d['data']], float)
    return t, f


def window_mean(t, f, start, seconds):
    m = (t >= start) & (t < start + seconds)
    return float(np.nanmean(f[m]))


def main():
    # ---- grid frequency: same weekday & hour as the draw (Thu 26.11.2026, 18:00 CET hour change)
    t26, f26 = load_freq(os.path.join(DATA, 'freq_freiburg_2611.json'))
    tT, fT = load_freq(os.path.join(DATA, 'freq_freiburg_today.json'))
    t18 = dt.datetime(2026, 11, 26, 18, 0, 0, tzinfo=CET).timestamp()
    draw_len = 10 + 6 * 2 + 2                    # t_mix + 6 captures * t_between + margin, s
    f_grid = [window_mean(t26, f26, t18 + 30 * i, draw_len) for i in range(10)]
    today_stats = dict(mean=float(np.nanmean(fT)), std=float(np.nanstd(fT)),
                       min=float(np.nanmin(fT)), max=float(np.nanmax(fT)), n=int(len(fT)),
                       span=f"{dt.datetime.fromtimestamp(tT[0], CET):%Y-%m-%d %H:%M}..{dt.datetime.fromtimestamp(tT[-1], CET):%H:%M} CET")

    rows, sims = [], []
    for i in range(10):
        seed = 1000 * N + i
        prng = np.random.default_rng(60_000 + i)    # parameter sampling stream, separate from sim seed
        # 1) mains: induction motor speed n = n_sync*(f/50)*(1-s), s = S0*(V_NOM/V)^2 (constant load torque)
        V = V_NOM * (1 + prng.uniform(-V_FLUCT, V_FLUCT))
        s = S0 * (V_NOM / V) ** 2
        k_mains = (f_grid[i] / 50.0) * (1 - s) / (1 - S0)
        # 2) fan speed variation (setpoint, warm-up, bearings)
        k_fan = 1 + prng.normal(0, FAN_SIGMA)
        # 3) filter clogging: fan curve P_SHUT - 400 q^2 = (P_SYS + P_FILT0*r) q^2  ->  q
        r = prng.uniform(*CLOG_RANGE)
        a_fan = P_SHUT - P_SYS - P_FILT0              # fan-curve coefficient: q = 1 at a clean filter
        k_filter = np.sqrt(P_SHUT / (a_fan + P_SYS + P_FILT0 * r))
        # fan affinity law: jet velocity ~ flow ~ speed
        air_speed = U0 * k_mains * k_fan * k_filter
        # 4) turbulence intensity: Ti ~ Re^(-1/8) (pipe-flow correlation) + run-to-run scatter
        turbulence = TI0 * (air_speed / U0) ** (-1 / 8) * (1 + prng.normal(0, TI_SIGMA))
        # 5) jet radius ~ spreading rate; higher inlet turbulence spreads the jet faster
        spread = SPREAD0 * (1 + 0.4 * (turbulence / TI0 - 1)) + prng.normal(0, SPREAD_SIGMA)
        jet_radius = JR0 * spread / SPREAD0

        params = dict(air_speed=round(float(air_speed), 5), turbulence=round(float(turbulence), 5),
                      jet_radius=round(float(jet_radius), 5))
        derived = dict(f_grid_Hz=round(f_grid[i], 5), V_mains=round(float(V), 3), slip=round(float(s), 6),
                       k_mains=round(float(k_mains), 6), k_fan=round(float(k_fan), 5),
                       filter_dp_ratio=round(float(r), 4), k_filter=round(float(k_filter), 5),
                       jet_spread=round(float(spread), 5))
        res = simulate(params, seed)
        rows.append(dict(i=i, seed=seed, params=params, derived=derived))
        sims.append(dict(seed=seed, main=res['main'], extra=int(res['extra'])))
        print(i, seed, params, res['main'], res['extra'], flush=True)

    # ---- chaos check: sim i=0 with 1e-9 m initial-position perturbation
    p0 = dict(rows[0]['params']); p0['perturb_m'] = 1e-9
    rp = simulate(p0, 1000 * N)
    base = dict(main=sims[0]['main'], extra=sims[0]['extra'])
    pert = dict(main=rp['main'], extra=int(rp['extra']))
    print('chaos', base, pert, flush=True)

    out = {
        'id': 'D6',
        'factors': 'BLOWER AND AIRFLOW: fan speed variation, mains voltage/frequency fluctuation '
                   '(SK grid 230 V/50 Hz), intake filter clogging, turbulence intensity, jet radius '
                   '-> air_speed, turbulence, jet_radius',
        'data_sources': [
            'Energy-Charts (Fraunhofer ISE) 1-s grid frequency, region DE-Freiburg (same Continental Europe '
            'synchronous area as SK): https://api.energy-charts.info/frequency?region=DE-Freiburg&start=2026-11-26&end=2026-11-26 '
            '(Thu 26.11.2026 18:00-18:05 CET used for the draw window) and ...?region=DE-Freiburg (today ' + today_stats['span'] + ')',
            'Today 03.12.2026 grid frequency so far: mean %.4f Hz, std %.4f Hz, min %.4f, max %.4f (n=%d s)'
            % (today_stats['mean'], today_stats['std'], today_stats['min'], today_stats['max'], today_stats['n']),
            'Mains voltage: no public real-time LV voltage for Bratislava; STN EN 50160 (230 V, +-10 % of 10-min means), '
            'task spec +-1 % short-term fluctuation used: uniform 227.7..232.3 V',
            'Open-Meteo forecast Bratislava (context only, not used: blower takes heated studio air; T/p/RH belong to '
            'another group): 18:00 CET -3.0 C, 80 % RH, 1015.8 hPa',
            'Physics: induction-motor slip s ~ 1/V^2 at constant torque; fan affinity laws (Q ~ n); fan curve vs '
            'system curve with filter dP (G4 clean ~60 Pa, final ~250 Pa); turbulence intensity Ti ~ Re^-1/8; '
            'round-jet spreading rate 0.086-0.11 (Wygnanski & Fiedler 1969, Hussein et al. 1994, Panchapakesan & Lumley 1993)',
        ],
        'formulas': {
            'air_speed': '12.0 * (f/50)*(1-s)/(1-0.05) * k_fan * k_filter;  s = 0.05*(230/V)^2;  '
                         'k_fan ~ N(1, 0.01);  k_filter = sqrt(1000/(940+60 r)), r ~ U(1, 2.5)',
            'turbulence': '0.35 * (air_speed/12)^(-1/8) * (1 + N(0, 0.05))',
            'jet_radius': '0.12 * spread/0.096;  spread = 0.096*(1 + 0.4*(turbulence/0.35 - 1)) + N(0, 0.003)',
        },
        'params_per_sim': rows,
        'sims': sims,
        'chaos_check': {'base': base, 'perturbed': pert,
                        'changed': base != pert, 'perturb_m': 1e-9, 'seed': 1000 * N},
        'notes': ('Величины: сеть 49.954-49.989 Hz (реальные 1-с данные, четверг 26.11 18:00-18:05, переход часа) и '
                  '230 V +-1 % дают k_mains 0.9985-1.0001, т.е. <=0.16 % (<=0.02 m/s) по air_speed - эффект пренебрежимый '
                  '(при частотном преобразователе вентилятора он ещё меньше). Доминируют разброс уставки/прогрева вентилятора '
                  '(+-1 % sigma) и засорение фильтра (-0.1...-3.8 %): air_speed 11.44-12.10 m/s, turbulence 0.328-0.385, '
                  'jet_radius 0.114-0.126 m. Константы модели вентилятора (скольжение 5 %, кривая 1000 Pa, фильтр G4 60 Pa) - '
                  'допущения, реальных паспортных данных Akanis нет. Проверка хаоса: сдвиг 1e-9 m меняет все 6 основных '
                  'чисел (доп. число совпало случайно, 1/7). Значит, при любом реалистичном разбросе факторов исход в модели '
                  'полностью перемешивается; факторы группы не дают предсказательной силы, набор чисел эквивалентен случайному.'),
    }
    json.dump(out, open(OUT_JSON, 'w'), ensure_ascii=False, indent=1)
    return out


if __name__ == '__main__':
    main()
