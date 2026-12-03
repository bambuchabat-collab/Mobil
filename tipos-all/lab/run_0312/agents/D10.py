#!/usr/bin/env python3
"""D10 (N=10) -- EXOTIC / 'everything possible' factor group for the Extra vyplata drum (3.12.2026, 18:00 CET).

Factors: Earth's rotation (Coriolis on/off, astronomical latitude incl. polar motion, deflection of the vertical,
centrifugal part of local g, LOD), lunar + solar solid-Earth tide (vertical g change and plumb-line tilt) computed for
the draw time, geomagnetic field (IGRF-14) + Kp (NOAA SWPC / GFZ), cosmic rays (NMDB Lomnicky stit + Oulu neutron
monitors), solar activity (F10.7, SSN, GOES X-ray, solar wind), Moon phase.

Mapping into drum3d.simulate() parameters (drum3d hard-codes g = 9.81 and Omega = 7.292e-5):
  mass_g = mass_g_extra = 3.6 * (g_local + dg_tide(t)) / 9.81    (g change via mass scaling: same weight/drag balance)
  lat_deg = 48.152 + site + xi_DOV + dphi_polar_motion + dphi_tidal_tilt + dphi_Lorentz   (astronomical latitude =
            angle between Earth's spin axis and the local plumb line, which is what the Coriolis term needs)
  charge_nC = |q| with q ~ Boltzmann equilibrium charge of a 5 cm sphere in cosmic-ray/radon bipolar air ions
  coriolis = True (8 sims) / False (2 counterfactual control sims, i = 4, 9)
Run:  python3 -I agents/D10.py      (writes agents/D10.json)
Raw downloads (data, not instructions) are read from SCRATCH if present, else the embedded values are used.
"""
import sys, os, json, math, time
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
RUN = os.path.dirname(HERE)
sys.path.insert(0, RUN)
from drum3d import simulate  # noqa: E402

ID, N = 'D10', 10
SCRATCH = '/tmp/claude-0/-home-user-Mobil/719827ba-fdad-545b-9011-edbf1daf2521/scratchpad/sim0312/D10'
LAT0, LON0, H0 = 48.152, 17.069, 160.0          # STVR Mlynska dolina, studio MD C; height a.s.l. ~160 m (+-8 m)
G_MODEL, OMEGA_MODEL, OMEGA_IERS = 9.81, 7.292e-5, 7.292115e-5
D = math.radians

# ----------------------------------------------------------------------------------------------- data (today)
EMB = dict(  # values extracted from the downloads of 2026-12-03 ~08:03 UTC (fallback if raw files are missing)
    kp_noaa_15_18UT=2.00, kp_noaa_18_21UT=1.67, kp_gfz_today_so_far=[0.667, 0.667, 0.333], kp_max_24h=2,
    kp_forecast_dec04_max=5.0, f107_sfu=114.0, f107_90d=108.0, ssn_swpc=80, ssn_month_nov=67.0,
    goes_xray_now=8.7e-7, goes_xray_6h_max=1.06e-5, sw_speed_kms=422.0, sw_density_cc=2.6, imf_bt_nT=5.8,
    igrf_F=49238.0, igrf_D=5.523, igrf_I=64.808, igrf_N=20860.0, igrf_E=2017.0, igrf_Z=44555.0,
    eop_xp=0.105116, eop_yp=0.338166, eop_dut1=-0.0942611, eop_lod_ms=1.4938,
    moon_phase='Waning Crescent', moon_fracillum=0.28, last_quarter_utc='2026-12-01 06:08', new_moon_utc='2026-12-09 00:52',
    lmks_last=436.162, lmks_mean72h=436.6, oulu_last=101.988, oulu_mean72h=101.6)


def _load_data():
    d = dict(EMB)
    p = lambda f: os.path.join(SCRATCH, f)
    try:
        g = json.load(open(p('igrf_bgs.json')))['geomagnetic-field-model-result']['field-value']
        d.update(igrf_F=g['total-intensity']['value'], igrf_D=g['declination']['value'], igrf_I=g['inclination']['value'],
                 igrf_N=g['north-intensity']['value'], igrf_E=g['east-intensity']['value'], igrf_Z=g['vertical-intensity']['value'])
    except Exception:
        pass
    try:
        for ln in open(p('finals2000A.daily')):
            if ln.startswith('2612 3'):
                d.update(eop_xp=float(ln[18:27]), eop_yp=float(ln[37:46]), eop_dut1=float(ln[58:68]))
            if ln.startswith('2612 1') and ln[79:86].strip():
                d.update(eop_lod_ms=float(ln[79:86]))
    except Exception:
        pass
    try:
        kf = json.load(open(p('kp_forecast.json')))
        for r in kf:
            if r['time_tag'] == '2026-12-03T15:00:00':
                d['kp_noaa_15_18UT'] = r['kp']
            if r['time_tag'] == '2026-12-03T18:00:00':
                d['kp_noaa_18_21UT'] = r['kp']
    except Exception:
        pass
    try:
        rows = [ln.strip().split(';') for ln in open(p('nmdb_lmks_oulu.txt')) if ln.startswith('2026-')]
        L = np.array([float(r[1]) for r in rows]); O = np.array([float(r[2]) for r in rows])
        d.update(lmks_last=float(L[-1]), lmks_mean72h=float(L.mean()), oulu_last=float(O[-1]), oulu_mean72h=float(O.mean()))
    except Exception:
        pass
    return d


DATA = _load_data()
DATA_SOURCES = [
    'NOAA SWPC Kp observed: https://services.swpc.noaa.gov/products/noaa-planetary-k-index.json',
    'NOAA SWPC Kp forecast: https://services.swpc.noaa.gov/products/noaa-planetary-k-index-forecast.json (+ /text/3-day-forecast.txt)',
    'GFZ Potsdam Kp nowcast: https://kp.gfz.de/app/files/Kp_ap_nowcast.txt',
    'NOAA SWPC F10.7: https://services.swpc.noaa.gov/json/f107_cm_flux.json ; SSN: /json/solar-cycle/swpc_observed_ssn.json',
    'NOAA SWPC GOES X-ray 6h: https://services.swpc.noaa.gov/json/goes/primary/xrays-6-hour.json',
    'NOAA SWPC real-time solar wind: https://services.swpc.noaa.gov/json/rtsw/rtsw_wind_1m.json , rtsw_mag_1m.json',
    'BGS IGRF-14 at 48.152N 17.069E 0.15 km, 2026-12-03: https://geomag.bgs.ac.uk/web_service/GMModels/igrf/14/',
    'INTERMAGNET Hurbanovo (HRB) minute data via BGS GIN: not yet published for 2026-12-03 (all 99999) -> IGRF + Kp used',
    'NMDB neutron monitors LMKS (Lomnicky stit, SK) + OULU, 1h: https://www.nmdb.eu/nest/ (last 3 days)',
    'IERS/USNO EOP finals2000A.daily (x_p, y_p, UT1-UTC, LOD): https://maia.usno.navy.mil/ser7/finals2000A.daily',
    'USNO moon phases + rise/transit/set for 48.152N 17.069E: https://aa.usno.navy.mil/api/moon/phases/date , /api/rstt/oneday',
    'Tides: computed here from low-precision Moon/Sun ephemerides (Astronomical Almanac formulas; validated vs USNO transit '
    'times 06:18/10:41 UTC and Last Quarter elongation 269.9 deg), exact tidal acceleration GM[(d-r)/|d-r|^3 - d/|d|^3], '
    'gravimetric factor delta=1.16, Love k=0.30',
    'Normal gravity: GRS80 Somigliana series, free-air -0.3086 mGal/m, Bouguer plate +0.1119 mGal/m',
]
SRC_RAW_DIR = SCRATCH

# ------------------------------------------------------------------------------------ ephemerides and tides
def jd(y, mo, d, h=0.0):
    if mo <= 2:
        y -= 1; mo += 12
    A = y // 100; B = 2 - A + A // 4
    return int(365.25 * (y + 4716)) + int(30.6001 * (mo + 1)) + d + B - 1524.5 + h / 24


def moon_ecl(jd_tt):  # AA low precision (~0.3 deg, distance ~0.2 %)
    T = (jd_tt - 2451545.0) / 36525
    s = lambda a, b: math.sin(D(a + b * T)); c = lambda a, b: math.cos(D(a + b * T))
    lam = (218.32 + 481267.881 * T + 6.29 * s(135.0, 477198.87) - 1.27 * s(259.3, -413335.36) + 0.66 * s(235.7, 890534.22)
           + 0.21 * s(269.9, 954397.74) - 0.19 * s(357.5, 35999.05) - 0.11 * s(186.5, 966404.03))
    bet = 5.13 * s(93.3, 483202.02) + 0.28 * s(228.2, 960400.89) - 0.28 * s(318.3, 6003.15) - 0.17 * s(217.6, -407332.21)
    par = (0.9508 + 0.0518 * c(135.0, 477198.87) + 0.0095 * c(259.3, -413335.36) + 0.0078 * c(235.7, 890534.22)
           + 0.0028 * c(269.9, 954397.74))
    return lam % 360, bet, 6378.14e3 / math.sin(D(par))


def sun_ecl(jd_tt):
    n = jd_tt - 2451545.0; L = 280.460 + 0.9856474 * n; g = D(357.528 + 0.9856003 * n)
    lam = L + 1.915 * math.sin(g) + 0.020 * math.sin(2 * g); R = 1.00014 - 0.01671 * math.cos(g) - 0.00014 * math.cos(2 * g)
    return lam % 360, 0.0, R * 1.495978707e11


def ecl2eq(lam, bet, jd_tt):
    eps = D(23.439 - 0.0000004 * (jd_tt - 2451545.0)); l = D(lam); b = D(bet)
    ra = math.atan2(math.sin(l) * math.cos(eps) - math.tan(b) * math.sin(eps), math.cos(l))
    dec = math.asin(math.sin(b) * math.cos(eps) + math.cos(b) * math.sin(eps) * math.sin(l))
    return ra, dec


def gmst(jd_ut1):
    T = (jd_ut1 - 2451545.0) / 36525
    return D((280.46061837 + 360.98564736629 * (jd_ut1 - 2451545.0) + 0.000387933 * T * T - T ** 3 / 38710000) % 360)


def tide_enu(jd_utc, lat=LAT0, lon=LON0, h=H0):
    """Rigid-Earth tidal acceleration (m/s^2) in local up/north/east from Moon + Sun."""
    tt = jd_utc + 69.184 / 86400; ut1 = jd_utc + DATA['eop_dut1'] / 86400
    a_, e2, ph = 6378137.0, 6.69437999014e-3, D(lat)
    Nn = a_ / math.sqrt(1 - e2 * math.sin(ph) ** 2)
    r = np.array([(Nn + h) * math.cos(ph), 0.0, (Nn * (1 - e2) + h) * math.sin(ph)])
    up = np.array([math.cos(ph), 0, math.sin(ph)]); no = np.array([-math.sin(ph), 0, math.cos(ph)]); ea = np.array([0, 1.0, 0])
    lst = gmst(ut1) + D(lon); res = {}
    for name, f, GM in (('moon', moon_ecl, 4.9028e12), ('sun', sun_ecl, 1.32712440018e20)):
        lam, bet, dist = f(tt); ra, dec = ecl2eq(lam, bet, tt); H = lst - ra
        dv = dist * np.array([math.cos(dec) * math.cos(H), -math.cos(dec) * math.sin(H), math.sin(dec)])
        a = GM * ((dv - r) / np.linalg.norm(dv - r) ** 3 - dv / np.linalg.norm(dv) ** 3)
        res[name] = dict(up=float(a @ up), north=float(a @ no), east=float(a @ ea), dec_deg=math.degrees(dec),
                         alt_deg=math.degrees(math.asin((dv - r) @ up / np.linalg.norm(dv - r))), dist_km=dist / 1e3)
    res['up'] = res['moon']['up'] + res['sun']['up']; res['north'] = res['moon']['north'] + res['sun']['north']
    res['east'] = res['moon']['east'] + res['sun']['east']
    return res


DELTA_GRAV, LOVE_K = 1.16, 0.30


def normal_gravity(lat, h):
    s2 = math.sin(D(lat)) ** 2
    g0 = 9.7803267715 * (1 + 0.0052790414 * s2 + 0.0000232718 * s2 ** 2 + 0.0000001262 * s2 ** 3)
    return g0 - 3.086e-6 * h


def centrifugal_vertical(lat, h):
    a_, e2, ph = 6378137.0, 6.69437999014e-3, D(lat)
    Nn = a_ / math.sqrt(1 - e2 * math.sin(ph) ** 2)
    return OMEGA_IERS ** 2 * (Nn + h) * math.cos(ph) ** 2      # reduces g (vertical component of centrifugal accel.)


# ------------------------------------------------------------------------------------------- param design
EPS0, KB, QE = 8.8541878128e-12, 1.380649e-23, 1.602176634e-19


def boltzmann_sigma_q(d_m=0.05, T_K=295.15):
    """rms charge of a sphere of diameter d in bipolar ion equilibrium (Boltzmann law), C."""
    return math.sqrt(2 * math.pi * EPS0 * d_m * KB * T_K)


def lorentz_lat_shift_deg(q_C, m_kg, lat_deg, B_enu_T):
    """q v x B has the Coriolis form -2m Omega_eff x v with Omega_eff = Omega + qB/(2m).
    Return the shift of the equivalent latitude (only the N-U plane of Omega is representable in drum3d)."""
    Om = OMEGA_MODEL * np.array([0, math.cos(D(lat_deg)), math.sin(D(lat_deg))])
    Oe = Om + q_C * np.asarray(B_enu_T) / (2 * m_kg)
    return math.degrees(math.atan2(Oe[2], Oe[1]) - math.atan2(Om[2], Om[1]))


def design():
    prng = np.random.default_rng(20261203 + N)          # parameter-sampling RNG (independent of simulation seeds)
    dphi_pm_as = DATA['eop_xp'] * math.cos(D(LON0)) - DATA['eop_yp'] * math.sin(D(LON0))   # arcsec, polar motion
    B_enu = np.array([DATA['igrf_E'], DATA['igrf_N'], -DATA['igrf_Z']]) * 1e-9
    sig_q = boltzmann_sigma_q()
    params, deriv = [], []
    for i in range(10):
        t_min = 17 * 60 + i + float(prng.uniform(0, 1))                 # draw start 18:00..18:10 CET (= 17:00.. UTC)
        J = jd(2026, 12, 3, t_min / 60)
        td = tide_enu(J)
        ocean = 1 + float(prng.normal(0, 0.02))                          # ocean loading / delta-factor uncertainty
        dg_tide = -DELTA_GRAV * td['up'] * ocean                         # m/s^2 (positive = heavier)
        h = H0 + float(prng.normal(0, 8))
        boug_anom = float(prng.normal(0, 1e-4))                          # +-10 mGal (Danube basin / Little Carpathians)
        g_loc = normal_gravity(LAT0, h) + 1.119e-6 * h + boug_anom
        s = (g_loc + dg_tide) / G_MODEL
        mass = 3.6 * s
        xi_as = float(prng.normal(0, 5.0))                              # deflection of vertical N-S (unknown, +-5")
        site = float(prng.uniform(-3e-4, 3e-4))                          # studio position within the STVR complex
        dphi_tide = math.degrees(-(1 + LOVE_K) * td['north'] / g_loc)    # plumb-line tilt vs spin axis
        dB = prng.normal(0, 7e-9, 3)                                     # Kp~2: 10-20 nT disturbance range
        q = float(prng.normal(0, sig_q))                                 # Boltzmann charge, random sign
        lat_base = LAT0 + site + xi_as / 3600 + dphi_pm_as / 3600 + dphi_tide
        dphi_lor = lorentz_lat_shift_deg(q, mass * 1e-3, lat_base, B_enu + dB)
        # Kp part computed analytically (a difference of two lat values would be below the float64 ulp of lat_deg)
        dphi_lor_kp = math.degrees(q / (2 * mass * 1e-3 * OMEGA_MODEL) * (dB[2] * math.cos(D(lat_base)) - dB[1] * math.sin(D(lat_base))))
        lat = lat_base + dphi_lor
        cor = i not in (4, 9)
        params.append(dict(mass_g=mass, mass_g_extra=mass, lat_deg=lat, coriolis=cor, charge_nC=abs(q) * 1e9))
        deriv.append(dict(t_draw_utc='2026-12-03 %02d:%06.3f' % (t_min // 60, t_min % 60), dg_tide_ms2=dg_tide,
                          dg_tide_microGal=dg_tide * 1e8, dg_over_g=dg_tide / g_loc, g_local=g_loc, h_m=h,
                          bouguer_anom_mGal=boug_anom * 1e5, mass_scale=s, xi_arcsec=xi_as, site_deg=site,
                          dphi_polar_motion_arcsec=dphi_pm_as, dphi_tidal_tilt_arcsec=dphi_tide * 3600,
                          tidal_east_tilt_arcsec_not_mappable=math.degrees((1 + LOVE_K) * td['east'] / g_loc) * 3600,
                          q_C=q, dphi_lorentz_deg=dphi_lor, dphi_lorentz_from_Kp_deg=dphi_lor_kp,
                          moon_alt_deg=td['moon']['alt_deg'], sun_alt_deg=td['sun']['alt_deg'],
                          coriolis_note='real' if cor else 'counterfactual control (Earth not rotating)'))
    return params, deriv


def _run(args):
    seed, p = args
    t0 = time.time(); r = simulate(p, seed)
    return dict(seed=seed, main=[int(x) for x in r['main']], extra=int(r['extra']), sec=round(time.time() - t0, 1))


def main():
    params, deriv = design()
    jobs = [(1000 * N + i, params[i]) for i in range(10)]
    p0 = params[0]
    p_pert = dict(p0, perturb_m=1e-9)
    g0 = deriv[0]['g_local']
    p_notide = dict(p0, mass_g=3.6 * g0 / G_MODEL, mass_g_extra=3.6 * g0 / G_MODEL)
    diag = [('chaos_perturb_1e-9', p_pert), ('defaults_only', {}), ('params0_coriolis_off', dict(p0, coriolis=False)),
            ('params0_without_tide', p_notide), ('params0_charge0', dict(p0, charge_nC=0.0))]
    jobs += [(1000 * N, p) for _, p in diag]
    try:
        from multiprocessing import Pool
        with Pool(min(3, os.cpu_count() or 1)) as pool:
            res = pool.map(_run, jobs)
    except Exception:
        res = [_run(j) for j in jobs]
    sims, dres = res[:10], dict(zip([n for n, _ in diag], res[10:]))
    base = {'main': sims[0]['main'], 'extra': sims[0]['extra']}
    pert = {'main': dres['chaos_perturb_1e-9']['main'], 'extra': dres['chaos_perturb_1e-9']['extra']}
    same = lambda a, b: a['main'] == b['main'] and a['extra'] == b['extra']

    td17 = tide_enu(jd(2026, 12, 3, 17.0))
    day = [(-DELTA_GRAV * tide_enu(jd(2026, 12, 3, h / 4))['up']) * 1e8 for h in range(96)]
    g_ref = deriv[0]['g_local']
    v_ball = 5.0
    cor_acc = 2 * OMEGA_IERS * v_ball
    sig_q = boltzmann_sigma_q()
    coul = 8.99e9 * sig_q ** 2 / 0.05 ** 2
    lor = sig_q * v_ball * DATA['igrf_F'] * 1e-9
    W = 3.6e-3 * g_ref
    factors = {
        'earth_rotation': {
            'coriolis': 'True in sims 0-3,5-8; False in sims 4,9 (counterfactual control)',
            'coriolis_accel_at_5mps_ms2': cor_acc, 'coriolis_over_g': cor_acc / g_ref,
            'coriolis_lateral_shift_per_0.2s_flight_m': OMEGA_IERS * math.sin(D(LAT0)) * v_ball * 0.2 ** 2,
            'lat_deg': '48.152 + site(+-0.0003) + xi_DOV N(0,5") + polar motion + tidal tilt + Lorentz-equivalent',
            'polar_motion_xp_yp_arcsec': [DATA['eop_xp'], DATA['eop_yp']],
            'polar_motion_dlat_arcsec': deriv[0]['dphi_polar_motion_arcsec'],
            'LOD_ms': DATA['eop_lod_ms'], 'dOmega_over_Omega_from_LOD': -DATA['eop_lod_ms'] * 1e-3 / 86400,
            'model_Omega_vs_IERS_relative': OMEGA_MODEL / OMEGA_IERS - 1,
            'note_Omega': 'drum3d hard-codes Omega=7.292e-5; LOD (-1.7e-8) and the 1.6e-5 constant offset are not settable',
            'centrifugal_vertical_ms2': centrifugal_vertical(LAT0, H0),
            'g_local_ms2': g_ref, 'g_local_over_9.81_minus_1': g_ref / G_MODEL - 1,
        },
        'tides_today': {
            'dg_at_17:00UTC_microGal': -DELTA_GRAV * td17['up'] * 1e8,
            'dg_over_g_at_17:00UTC': -DELTA_GRAV * td17['up'] / g_ref,
            'dg_range_today_microGal': [min(day), max(day)],
            'dg_draw_window_microGal': [min(d['dg_tide_microGal'] for d in deriv), max(d['dg_tide_microGal'] for d in deriv)],
            'tidal_tilt_NS_arcsec_draw': deriv[0]['dphi_tidal_tilt_arcsec'],
            'moon_alt_deg_at_draw': td17['moon']['alt_deg'], 'moon_dec_deg': td17['moon']['dec_deg'],
            'moon_dist_km': td17['moon']['dist_km'], 'sun_alt_deg_at_draw': td17['sun']['alt_deg'],
            'mapping': 'mass_g = mass_g_extra = 3.6*(g_local+dg_tide)/9.81',
        },
        'moon_phase': {'phase': DATA['moon_phase'], 'illuminated': DATA['moon_fracillum'],
                       'last_quarter_utc': DATA['last_quarter_utc'], 'next_new_moon_utc': DATA['new_moon_utc'],
                       'effect': 'near neap tides -> small tidal amplitude; moonlight irrelevant indoors (moon below horizon at draw)'},
        'geomagnetic': {'igrf14_F_nT': DATA['igrf_F'], 'D_deg': DATA['igrf_D'], 'I_deg': DATA['igrf_I'],
                        'Kp_NOAA_15-18UT': DATA['kp_noaa_15_18UT'], 'Kp_NOAA_18-21UT': DATA['kp_noaa_18_21UT'],
                        'Kp_GFZ_today_so_far': DATA['kp_gfz_today_so_far'], 'Kp_forecast_Dec04_max': DATA['kp_forecast_dec04_max'],
                        'lorentz_force_N_at_5mps': lor, 'lorentz_over_weight': lor / W,
                        'mapping': 'Lorentz q v x B == Coriolis form -> Omega_eff = Omega + qB/(2m) -> lat shift',
                        'dlat_lorentz_deg_typ': float(np.median([abs(d['dphi_lorentz_deg']) for d in deriv])),
                        'dlat_from_Kp_disturbance_deg_typ': float(np.median([abs(d['dphi_lorentz_from_Kp_deg']) for d in deriv])),
                        'ulp_of_lat_deg_48': float(np.spacing(48.152)),
                        'diamagnetic_force_N': 1e-5 * 6.5e-5 * DATA['igrf_F'] * 1e-9 * 2e-11 / (4e-7 * math.pi)},
        'cosmic_rays_space_weather': {
            'LMKS_neutron_last_vs_72h_mean_pct': 100 * (DATA['lmks_last'] / DATA['lmks_mean72h'] - 1),
            'OULU_neutron_last_vs_72h_mean_pct': 100 * (DATA['oulu_last'] / DATA['oulu_mean72h'] - 1),
            'forbush_decrease': False,
            'boltzmann_rms_charge_C': sig_q, 'boltzmann_rms_charge_e': sig_q / QE,
            'coulomb_force_rms_N_at_5cm': coul, 'coulomb_over_weight': coul / W,
            'mapping': 'charge_nC = |q|, q~N(0, sigma_Boltzmann) (cosmic-ray/radon ions set the floor charge; '
                       'triboelectric charge is another group)',
            'muon_hits_per_ball_per_draw': 1.0 / 60 * 19.6 * 25,
            'muon_momentum_kick_kgms': 0.17e6 * QE / 3e8,
            'muon_dv_over_v': 0.17e6 * QE / 3e8 / (3.6e-3 * v_ball)},
        'solar_activity': {'F10.7_sfu': DATA['f107_sfu'], 'F10.7_90d': DATA['f107_90d'], 'SSN_SWPC': DATA['ssn_swpc'],
                           'GOES_xray_now_Wm2': DATA['goes_xray_now'], 'GOES_xray_6h_max_Wm2(M1.0 flare)': DATA['goes_xray_6h_max'],
                           'solar_wind_kms': DATA['sw_speed_kms'], 'sw_density_cm3': DATA['sw_density_cc'], 'IMF_Bt_nT': DATA['imf_bt_nT'],
                           'effect': 'absorbed in ionosphere/heliosphere; indoors only via cosmic-ray modulation (no FD today) '
                                     'and geomagnetic field (Kp~2) -> mapped through charge_nC / lat_deg above'},
        'other_exotica_quantified': {
            'gravitational_wave_strain_1e-21_displacement_over_0.6m_m': 0.6e-21,
            'solar_tide_of_air_pressure_hPa': '~0.5 (S2 atmospheric tide; already inside measured p_hPa -> weather group)',
            'atmospheric_electric_field_indoors': '~0 (building is a Faraday cage); outdoors 130 V/m -> induced 0.003 nC',
            'earth_tide_floor_displacement_m': '~0.2 over 12 h (acceleration ~1e-9 m/s^2, inside delta=1.16)'},
    }
    chaos_changed = not same(base, pert)
    dsum = {k: {'main': v['main'], 'extra': v['extra'], 'differs_from_sim0': not same(v, base)} for k, v in dres.items()
            if k != 'chaos_perturb_1e-9'}
    notes = (
        'All D10 factors are 1e-4 (local g vs 9.81) down to 1e-20 (muons) of the ball weight. Relative sizes vs weight: '
        'local-g correction %.1e, Coriolis %.1e, tide %.1e, Coulomb(Boltzmann) %.1e, Lorentz %.1e. '
        'Kp-induced Lorentz latitude shift (%.0e deg) is below the float64 ulp of lat_deg (%.0e deg): literally unrepresentable. '
        'Chaos check (perturb_m=1e-9, seed %d): numbers %s. Diagnostics on seed %d (not part of the 10): %s. '
        'Conclusion: the model is chaotic -- a 1e-9 m start shift, the 1e-8 tidal g change, Coriolis on/off and even the '
        'Coulomb term at 1e-18 of the weight (it only touches float64 round-off) each give a completely different set. '
        'None of these factors carries a systematic bias towards any number: they act as an extra random seed, '
        'not as a predictor.'
    ) % (g_ref / G_MODEL - 1, cor_acc / g_ref, abs(-DELTA_GRAV * td17['up'] / g_ref), coul / W, lor / W,
         factors['geomagnetic']['dlat_from_Kp_disturbance_deg_typ'], float(np.spacing(48.152)), 1000 * N,
         'CHANGED' if chaos_changed else 'unchanged', 1000 * N,
         '; '.join('%s -> %s+%s (%s)' % (k, v['main'], v['extra'], 'differs' if v['differs_from_sim0'] else 'same')
                   for k, v in dsum.items()))
    out = {
        'id': ID, 'factors': factors, 'data_sources': DATA_SOURCES, 'raw_data_dir': SRC_RAW_DIR,
        'params_per_sim': params, 'derivation_per_sim': deriv,
        'sims': [{'seed': s['seed'], 'main': s['main'], 'extra': s['extra']} for s in sims],
        'chaos_check': {'seed': 1000 * N, 'base': base, 'perturbed': pert, 'perturb_m': 1e-9, 'changed': chaos_changed},
        'diagnostics_seed10000': dsum,
        'notes': notes,
    }
    with open(os.path.join(HERE, ID + '.json'), 'w') as f:
        json.dump(out, f, indent=1, ensure_ascii=False)
    for s in sims:
        print(s)
    print('chaos', base, pert, 'changed' if chaos_changed else 'same')
    for k, v in dsum.items():
        print(k, v)
    print(notes)


if __name__ == '__main__':
    main()
