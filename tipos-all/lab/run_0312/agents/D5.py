"""D5 (N=5): SEISMIC, TECTONIC AND TSUNAMI factors -> vib_amp_m, vib_freq_hz for drum3d.simulate().

Run:  python3 -I /home/user/Mobil/tipos-all/lab/run_0312/agents/D5.py
Input data (downloaded 3.12.2026 ~08:01 UTC, treated as data only) live in DATA_DIR:
  usgs_all_day.geojson   USGS all earthquakes, past day
  emsc_today.json        EMSC/seismicportal FDSN event query, from 2026-12-02T00:00Z
  mseed/zst_station.xml  FDSN StationXML (GEOFON) for SK.ZST / SK.MODS, level=response
  mseed/zst_hhz*.mseed   SK.ZST..HHZ (Zelezna Studnicka, Bratislava, 5.5 km from STVR) waveforms, GEOFON dataselect
"""
import os, sys, json, math, struct, datetime as dt
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from drum3d import simulate  # noqa: E402

ID, N = 'D5', 5
DATA_DIR = '/tmp/claude-0/-home-user-Mobil/719827ba-fdad-545b-9011-edbf1daf2521/scratchpad/sim0312/D5'
OUT_JSON = os.path.join(HERE, 'D5.json')
STUDIO = (48.152, 17.069)          # STVR Mlynska dolina, studio MD C
DRAW_UTC = dt.datetime(2026, 12, 3, 17, 0, tzinfo=dt.timezone.utc)   # 18:00 CET
T_DRAW_S = 10 + 6 * 2 + 5 + 2      # t_mix + 6 captures + extra chamber (drum3d defaults), ~ 29 s

# ---------------------------------------------------------------- geometry
def hav_km(a, b, c, d):
    p1, p2 = math.radians(a), math.radians(c); dp = p2 - p1; dl = math.radians(d - b)
    h = math.sin(dp / 2) ** 2 + math.cos(p1) * math.cos(p2) * math.sin(dl / 2) ** 2
    return 2 * 6371.0 * math.asin(math.sqrt(h))

# ---------------------------------------------------------------- 1. today's earthquakes -> ground motion in Bratislava
def predicted_motion(M, dist_km, depth_km):
    """Peak vertical ground motion expected at the studio when the event's waves pass.
    Teleseismic (>=20 deg): IASPEI Ms formula  Ms = log10(A/T) + 1.66 log10(D) + 3.3, A [um], T = 20 s.
    Regional (<20 deg): Hutton & Boore (1987) ML attenuation, Wood-Anderson gain 2080, Lg at 2 Hz (5 Hz if r<100 km).
    Returns (peak displacement m, peak acceleration m/s^2, dominant frequency Hz, method)."""
    delta = dist_km / 111.195
    if delta >= 20:
        T = 20.0; A_um = T * 10 ** (M - 1.66 * math.log10(min(delta, 160)) - 3.3)
        d = A_um * 1e-6; f = 1 / T; meth = 'Ms(IASPEI)'
    else:
        r = math.hypot(dist_km, depth_km)
        logA0 = 1.110 * math.log10(r / 100) + 0.00189 * (r - 100) + 3.0
        d = 10 ** (M - logA0) / 2080 * 1e-3; f = 2.0 if r > 100 else 5.0; meth = 'ML(Hutton-Boore87)'
    return d, d * (2 * math.pi * f) ** 2, f, meth

def load_events():
    ev = []
    u = json.load(open(os.path.join(DATA_DIR, 'usgs_all_day.geojson')))
    for f in u['features']:
        lo, la, dep = f['geometry']['coordinates']; pr = f['properties']
        if pr['mag'] is None: continue
        t = dt.datetime.fromtimestamp(pr['time'] / 1000, dt.timezone.utc)
        ev.append(dict(src='USGS', M=pr['mag'], mtype=pr.get('magType'), lat=la, lon=lo, depth=abs(dep),
                       place=pr['place'], time=t, tsunami=int(pr.get('tsunami') or 0)))
    e = json.load(open(os.path.join(DATA_DIR, 'emsc_today.json')))
    for f in e['features']:
        lo, la, dep = f['geometry']['coordinates']; pr = f['properties']
        if pr.get('mag') is None: continue
        t = dt.datetime.fromisoformat(pr['time'].replace('Z', '+00:00'))
        ev.append(dict(src='EMSC', M=pr['mag'], mtype=pr.get('magtype'), lat=la, lon=lo, depth=abs(dep),
                       place=pr.get('flynn_region'), time=t, tsunami=0))
    gen = dt.datetime.fromtimestamp(u['metadata']['generated'] / 1000, dt.timezone.utc)
    for x in ev:
        x['dist_km'] = hav_km(*STUDIO, x['lat'], x['lon'])
        x['d_pk_m'], x['a_pk_ms2'], x['f_hz'], x['method'] = predicted_motion(x['M'], x['dist_km'], x['depth'])
        # arrival of the main wave train (Lg 3.5 km/s regional, Rayleigh 3.6 km/s teleseismic)
        x['arrival_utc'] = x['time'] + dt.timedelta(seconds=x['dist_km'] / 3.5 if x['dist_km'] < 2224 else x['dist_km'] / 3.6)
    return ev, gen

# ---------------------------------------------------------------- 2. measured noise at SK.ZST (miniSEED Steim2 reader)
def _sx(v, bits):
    v &= (1 << bits) - 1
    return v - (1 << bits) if v >> (bits - 1) else v

STEIM2_C2 = {1: [(30, 0)], 2: [(15, 15), (15, 0)], 3: [(10, 20), (10, 10), (10, 0)]}
STEIM2_C3 = {0: [(6, s) for s in (24, 18, 12, 6, 0)], 1: [(5, s) for s in (25, 20, 15, 10, 5, 0)],
             2: [(4, s) for s in (24, 20, 16, 12, 8, 4, 0)]}

def read_mseed(path):
    buf = open(path, 'rb').read(); out = []; off = 0
    while off + 48 <= len(buf):
        h = buf[off:off + 48]
        yr, jd, hh, mm, ss, _, fr = struct.unpack('>HHBBBBH', h[20:30])
        ns, srf, srm = struct.unpack('>Hhh', h[30:36]); doff, boff = struct.unpack('>HH', h[44:48])
        enc, rexp, b = 11, 9, boff
        while b:
            bt, nxt = struct.unpack('>HH', buf[off + b: off + b + 4])
            if bt == 1000: enc, rexp = buf[off + b + 4], buf[off + b + 6]
            b = nxt
        rl = 1 << rexp; fs = (srf if srf > 0 else -1.0 / srf) * (srm if srm > 0 else -1.0 / srm)
        t0 = dt.datetime(yr, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=jd - 1, hours=hh, minutes=mm, seconds=ss, microseconds=fr * 100)
        data = buf[off + doff: off + rl]; diffs = []; x0 = xn = None
        for fi in range(len(data) // 64):
            w = struct.unpack('>16I', data[fi * 64:(fi + 1) * 64]); ctl = w[0]
            for k in range(1, 16):
                c = (ctl >> (30 - 2 * k)) & 3; v = w[k]
                if fi == 0 and k == 1: x0 = _sx(v, 32); continue
                if fi == 0 and k == 2: xn = _sx(v, 32); continue
                if c == 0: continue
                if c == 1: diffs += [_sx(v >> s, 8) for s in (24, 16, 8, 0)]
                elif enc == 10:
                    diffs += [_sx(v >> 16, 16), _sx(v, 16)] if c == 2 else [_sx(v, 32)]
                else:
                    dn = v >> 30
                    spec = STEIM2_C2.get(dn, []) if c == 2 else STEIM2_C3.get(dn, [])
                    diffs += [_sx(v >> sh, nb) for nb, sh in spec]
        d = np.array(diffs[:ns], dtype=np.int64); d[0] = 0; x = x0 + np.cumsum(d)
        if len(x) and x[-1] != xn: raise ValueError(f'Steim integrity check failed in {path} @ {off}')
        out.append((t0, fs, x)); off += rl
    out.sort(key=lambda r: r[0]); fs = out[0][1]
    return out[0][0], fs, np.concatenate([r[2] for r in out]).astype(float)

# Kirnos SKD (GFZ:SK1980:SKD/g=210) poles/zeros [rad/s] and total sensitivity, from StationXML SK.ZST..HHZ
ZST_Z = [0, 0, 0]
ZST_P = [-0.0175, -0.222 + 0.22823j, -0.222 - 0.22823j, -45.241 + 31.9386j, -45.241 - 31.9386j,
         -30.749 + 56.7246j, -30.749 - 56.7246j, -50.603 + 11.4722j, -50.603 - 11.4722j]
ZST_SENS = 880803840.0   # counts/(m/s) at 1 Hz

def resp_rel(f):
    s = 2j * np.pi * np.asarray(f, float); s1 = 2j * np.pi
    H = np.prod([s - z for z in ZST_Z], axis=0) / np.prod([s - p for p in ZST_P], axis=0)
    H1 = np.prod([s1 - z for z in ZST_Z]) / np.prod([s1 - p for p in ZST_P])
    return np.abs(H / H1)

def band_stats(x, fs, lo, hi, seg_s=100.0):
    n = int(seg_s * fs); w = np.hanning(n); x = x - x.mean()
    P = np.mean([np.abs(np.fft.rfft((x[i:i + n] - x[i:i + n].mean()) * w)) ** 2 for i in range(0, len(x) - n + 1, n // 2)], axis=0)
    f = np.fft.rfftfreq(n, 1 / fs); P = P * 2 / (fs * (w ** 2).sum())
    m = (f >= lo) & (f < hi); Pv = P[m] / (ZST_SENS * resp_rel(f[m])) ** 2; df = f[1] - f[0]; om = 2 * np.pi * f[m]
    return dict(v_rms=float(np.sqrt(Pv.sum() * df)), a_rms=float(np.sqrt((Pv * om ** 2).sum() * df)),
                d_rms=float(np.sqrt((Pv / om ** 2).sum() * df)), f_peak_acc=float(f[m][np.argmax(Pv * om ** 2)]))

def peak_band(x, fs, lo, hi):
    X = np.fft.rfft(x - x.mean()); f = np.fft.rfftfreq(len(x), 1 / fs); m = (f >= lo) & (f <= hi)
    V = np.where(m, X / (ZST_SENS * resp_rel(np.where(f > 0, f, 1))), 0); om = 2 * np.pi * f
    return dict(pgv=float(np.abs(np.fft.irfft(V, len(x))).max()), pga=float(np.abs(np.fft.irfft(V * 1j * om, len(x))).max()))

def measure_zst():
    md = os.path.join(DATA_DIR, 'mseed'); res = {}
    wins = {'morning_0630_0730Z_3dec': 'zst_hhz.mseed', 'latest_0730_0800Z_3dec': 'zst_hhz_latest.mseed',
            'drawtime_analog_1650_1720Z_2dec': 'zst_hhz_draw_prevday.mseed', 'night_0130_0230Z_2dec': 'zst_hhz_night.mseed'}
    for k, fn in wins.items():
        t0, fs, x = read_mseed(os.path.join(md, fn))
        res[k] = dict(start=t0.isoformat(), dur_s=round(len(x) / fs, 1),
                      microseism_0p1_0p35Hz=band_stats(x, fs, 0.1, 0.35), traffic_1_8Hz=band_stats(x, fs, 1, 8))
    # Poland M3.2 (EMSC 2026-12-02 05:11:21Z, 384 km): Lg window vs pre-event noise, 1-5 Hz
    t0, fs, x = read_mseed(os.path.join(md, 'zst_hhz_poland.mseed')); ot = dt.datetime(2026, 12, 2, 5, 11, 21, tzinfo=dt.timezone.utc)
    sl = lambda a, b: x[int(((ot - t0).total_seconds() + a) * fs): int(((ot - t0).total_seconds() + b) * fs)]
    res['poland_M3.2_lg'] = dict(event=peak_band(sl(30, 200), fs, 1, 5), pre_noise=peak_band(sl(-70, 30), fs, 1, 5))
    # Easter Island M5.6 (2026-12-03 02:57:05Z, 14980 km): Rayleigh window vs later noise, 0.04-0.07 Hz
    t0, fs, x = read_mseed(os.path.join(md, 'zst_hhz_easter.mseed')); ot = dt.datetime(2026, 12, 3, 2, 57, 5, tzinfo=dt.timezone.utc)
    sl = lambda a, b: x[int(((ot - t0).total_seconds() + a * 60) * fs): int(((ot - t0).total_seconds() + b * 60) * fs)]
    res['easter_M5.6_rayleigh'] = dict(event=peak_band(sl(63, 78), fs, 0.04, 0.07), later_noise=peak_band(sl(82, 110), fs, 0.04, 0.07))
    return res

# ---------------------------------------------------------------- 3. plate drift (ITRF2014 plate motion model)
def plate_drift():
    """Altamimi et al. 2017 (GJI 209:1906) ITRF2014-PMM, Eurasia: wx,wy,wz = -0.085, -0.531, 0.770 mas/yr."""
    mas = math.radians(1 / 3.6e6); om = np.array([-0.085, -0.531, 0.770]) * mas          # rad/yr
    la, lo = map(math.radians, STUDIO); R = 6.371e6
    r = R * np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])
    v = np.cross(om, r)                                                                   # m/yr
    e = np.array([-math.sin(lo), math.cos(lo), 0]); n = np.array([-math.sin(la) * math.cos(lo), -math.sin(la) * math.sin(lo), math.cos(la)])
    yr = 365.25 * 86400; w_plate = np.linalg.norm(om) / yr                                # rad/s
    return dict(v_mm_yr=float(np.linalg.norm(v) * 1e3), v_east_mm_yr=float(v @ e * 1e3), v_north_mm_yr=float(v @ n * 1e3),
                v_m_s=float(np.linalg.norm(v) / yr), omega_plate_rad_s=float(w_plate),
                disp_during_draw_m=float(np.linalg.norm(v) / yr * T_DRAW_S),
                vertical_disp_during_draw_m=float(1e-3 / yr * T_DRAW_S),                  # ~1 mm/yr W-Carpathian vertical rate
                centripetal_m_s2=float((np.linalg.norm(v) / yr) ** 2 / R))

# ---------------------------------------------------------------- 4. scenarios -> params
LN = math.log
def logu(r, a, b): return math.exp(r.uniform(LN(a), LN(b)))

def scenario(i, meas, quake, plate):
    r = np.random.default_rng(55_000 + i)            # factor-sampling RNG (independent of the drum seed)
    W = [meas[k] for k in meas if k.endswith(('3dec', '2dec')) and not k.startswith('night')]   # daytime windows
    ms_d = [w['microseism_0p1_0p35Hz']['d_rms'] for w in W]; ms_f = [w['microseism_0p1_0p35Hz']['f_peak_acc'] for w in W]
    tr_a = [w['traffic_1_8Hz']['a_rms'] for w in W]; tr_f = [w['traffic_1_8Hz']['f_peak_acc'] for w in W]
    src = {}
    # (a) secondary oceanic microseism, measured today at ZST (regional wavefield: same at the studio)
    d = r.uniform(min(ms_d), max(ms_d)); f = r.uniform(min(ms_f), max(ms_f))
    src['microseism'] = dict(f_hz=f, a_rms=d * (2 * math.pi * f) ** 2, note='ZST measured')
    # (b) urban traffic 1-8 Hz: ZST (forest, rock) x urban/site amplification k ~ logU(5,30) for Mlynska dolina
    k = logu(r, 5, 30); f = r.uniform(min(tr_f), max(tr_f))
    src['traffic'] = dict(f_hz=f, a_rms=r.uniform(min(tr_a), max(tr_a)) * k, k_urban=k)
    # (c) trams (Karloveska radial line, a few hundred m): after soil damping only the 10-20 Hz tail is left
    if r.random() < 0.4: src['tram'] = dict(f_hz=r.uniform(12, 20), a_rms=logu(r, 1e-5, 2e-4))
    # (d) building HVAC fans/pumps on 50 Hz mains: 4-pole 24.2 Hz or 2-pole 48.3 Hz; floor v_rms 5-50 um/s
    f = float(r.choice([24.2, 48.3])); v = logu(r, 5e-6, 5e-5)
    src['hvac'] = dict(f_hz=f, a_rms=v * 2 * math.pi * f, v_rms=v)
    # (e) today's earthquakes: chance that a wave train is passing during the ~29 s draw
    if r.random() < quake['p_teleseism_during_draw']:
        src['teleseism'] = dict(f_hz=0.05, a_rms=quake['tele_a_pk'] / math.sqrt(2))
    if r.random() < quake['p_regional_during_draw']:
        src['regional_quake'] = dict(f_hz=3.0, a_rms=quake['poland_a_pk'] * 2 / math.sqrt(2))
    # (f) plate drift: steady velocity -> no inertial force; Euler-pole rotation adds Coriolis 2*w_plate*v_ball
    src['plate_drift'] = dict(f_hz=1 / (365.25 * 86400), a_rms=2 * plate['omega_plate_rad_s'] * r.uniform(2, 6))
    # (g) tsunami: Slovakia landlocked (~370 km to the Adriatic, 140 m a.s.l.), no tsunami flags today
    src['tsunami'] = dict(f_hz=0.0, a_rms=0.0)
    label = 'random draw'
    if i == 0:   # nominal baseline: geometric/arith. means, no tram, no quake
        src['microseism'].update(f_hz=float(np.mean(ms_f)), a_rms=float(np.mean(ms_d)) * (2 * math.pi * float(np.mean(ms_f))) ** 2)
        src['traffic'].update(f_hz=float(np.mean(tr_f)), a_rms=float(np.mean(tr_a)) * math.sqrt(5 * 30), k_urban=math.sqrt(150))
        src['hvac'].update(f_hz=24.2, v_rms=math.sqrt(5e-6 * 5e-5), a_rms=math.sqrt(5e-6 * 5e-5) * 2 * math.pi * 24.2)
        for kk in ('tram', 'teleseism', 'regional_quake'): src.pop(kk, None)
        label = 'baseline (median values)'
    elif i == 7:
        src['teleseism'] = dict(f_hz=0.05, a_rms=quake['tele_a_pk'] / math.sqrt(2)); label = "replay: today's largest teleseism surface waves"
    elif i == 8:
        src['regional_quake'] = dict(f_hz=3.0, a_rms=quake['poland_a_pk'] * 2 / math.sqrt(2))
        label = "replay: today's nearest quake (Poland M3.2, 384 km) Lg wave x2 site amplification"
    elif i == 9:
        src['traffic'].update(a_rms=max(tr_a) * 30, k_urban=30); src['tram'] = dict(f_hz=15.0, a_rms=2e-4)
        src['hvac'].update(f_hz=48.3, v_rms=5e-5, a_rms=5e-5 * 2 * math.pi * 48.3)
        src['microseism'].update(a_rms=max(ms_d) * (2 * math.pi * src['microseism']['f_hz']) ** 2); label = 'upper envelope'
    a_tot = math.sqrt(sum(s['a_rms'] ** 2 for s in src.values()))
    dom = max(src, key=lambda kk: src[kk]['a_rms']); f = src[dom]['f_hz']
    amp = math.sqrt(2) * a_tot / (2 * math.pi * f) ** 2        # sinusoid with the same rms acceleration
    params = dict(vib_amp_m=float(f'{amp:.4e}'), vib_freq_hz=round(f, 3))
    brk = dict(sim=i, label=label, dominant=dom, a_rms_total_m_s2=a_tot,
               sources={kk: {q: (round(v, 6) if q in ('f_hz', 'k_urban') else float(f'{v:.3e}')) for q, v in s.items() if isinstance(v, (int, float))}
                        for kk, s in src.items()})
    return params, brk

# ---------------------------------------------------------------- main
def main():
    ev, gen = load_events()
    meas = measure_zst()
    plate = plate_drift()
    # event summary
    near = [x for x in ev if x['dist_km'] < 600 and x['M'] >= 2.5]
    n5 = len({(round(x['time'].timestamp() / 60), round(x['M'], 1)) for x in ev if x['src'] == 'USGS' and x['M'] >= 5})
    p_tele = n5 * (15 * 60 + T_DRAW_S) / 86400          # M>=5 surface-wave train ~15 min above noise in BA
    p_reg = len(near) * (60 + T_DRAW_S) / 86400         # regional M>=2.5 within 600 km, Lg ~60 s
    top = sorted(ev, key=lambda x: -x['a_pk_ms2'])[:6]
    pol = meas['poland_M3.2_lg']; eas = meas['easter_M5.6_rayleigh']
    pol_a = math.sqrt(max(pol['event']['pga'] ** 2 - pol['pre_noise']['pga'] ** 2, 0))   # noise-removed peak
    eas_a_meas = math.sqrt(max(eas['event']['pga'] ** 2 - eas['later_noise']['pga'] ** 2, 0))
    big = max(ev, key=lambda x: x['M'])
    quake = dict(p_teleseism_during_draw=p_tele, p_regional_during_draw=p_reg,
                 tele_a_pk=eas_a_meas, poland_a_pk=pol_a)
    gap_h = (DRAW_UTC - max(x['arrival_utc'] for x in ev)).total_seconds() / 3600
    pol_ev = min((x for x in ev if x['M'] >= 3), key=lambda x: x['dist_km'])
    quake.update(gap_h=gap_h, poland_pred_a=pol_ev['a_pk_ms2'])

    params, brks = zip(*[scenario(i, meas, quake, plate) for i in range(10)])
    sims = []
    for i, p in enumerate(params):
        r = simulate(p, seed=1000 * N + i); sims.append(dict(seed=1000 * N + i, main=r['main'], extra=int(r['extra'])))
        print(i, p, brks[i]['dominant'], sims[-1]['main'], sims[-1]['extra'], flush=True)
    pp = dict(params[0], perturb_m=1e-9); rc = simulate(pp, seed=1000 * N)
    chaos = dict(base=dict(sims[0]), perturbed=dict(seed=1000 * N, main=rc['main'], extra=int(rc['extra']), perturb_m=1e-9),
                 changed=bool(rc['main'] != sims[0]['main'] or int(rc['extra']) != sims[0]['extra']))
    print('chaos', chaos, flush=True)

    fmt = lambda x: dict(src=x['src'], M=x['M'], mtype=x['mtype'], place=x['place'], time_utc=x['time'].isoformat(),
                         dist_km=round(x['dist_km']), method=x['method'], pred_peak_disp_m=float(f"{x['d_pk_m']:.2e}"),
                         pred_peak_acc_m_s2=float(f"{x['a_pk_ms2']:.2e}"), f_hz=x['f_hz'], waves_at_BA_utc=x['arrival_utc'].isoformat(timespec='seconds'))
    factors = dict(
        group='SEISMIC, TECTONIC AND TSUNAMI', mapped_to=['vib_amp_m', 'vib_freq_hz'],
        mapping=('Each source i -> rms vertical acceleration a_i at the studio floor and frequency f_i. drum3d accepts one vertical '
                 'sinusoid, so: a_tot = sqrt(sum a_i^2); vib_freq_hz = f of the source with the largest a_i; '
                 'vib_amp_m = sqrt(2)*a_tot/(2*pi*f)^2 (same rms inertial acceleration).'),
        todays_earthquakes=dict(
            feeds_generated_utc=gen.isoformat(), n_events_usgs=sum(x['src'] == 'USGS' for x in ev), n_events_emsc=sum(x['src'] == 'EMSC' for x in ev),
            largest=fmt(big), top_by_predicted_acc_in_BA=[fmt(x) for x in top],
            regional_M2p5_within_600km=[fmt(x) for x in near],
            measured_at_ZST=dict(poland_M3p2_Lg_1_5Hz_pga_m_s2=pol['event']['pga'], poland_pre_noise_pga=pol['pre_noise']['pga'],
                                 poland_pgv_m_s=pol['event']['pgv'], poland_signal_pga_noise_removed=pol_a,
                                 easter_M5p6_Rayleigh_0p04_0p07Hz_pga_m_s2=eas['event']['pga'], easter_later_noise_pga=eas['later_noise']['pga'],
                                 easter_signal_pga_noise_removed=eas_a_meas),
            n_usgs_M5plus_24h=n5, p_teleseism_train_during_draw=p_tele, p_regional_Lg_during_draw=p_reg,
            residual_motion_at_draw_18CET='0: the last wave train of the feeds passed Bratislava %.1f h before 17:00 UTC; coda decays ~exp(-pi f t/Q)' % gap_h,
            nearest_M3plus=fmt(pol_ev)),
        microseism_and_urban_noise_ZST=meas,
        urban_sources_assumed=dict(
            traffic='ZST 1-8 Hz a_rms x k_urban, k ~ logU(5,30): ZST is a forest/rock site 5.5 km NNE; studio is on Quaternary valley fill near '
                    'Karloveska, Botanicka, Mlynska dolina roads (urban/rural 1-10 Hz ratios of 10-100 in daytime, e.g. Groos & Ritter 2009 GJI 179; Lecocq et al. 2020 Science 369)',
            tram='P=0.4 that a tram passes during the draw (lines on Karloveska radial, headway few min); near-track PPV 0.1-1 mm/s at 30-80 Hz is damped '
                 'exp(-pi f r/(Q c)) (Q~20, c~250 m/s) over a few hundred m -> residual a_rms 1e-5..2e-4 m/s^2 at 12-20 Hz',
            hvac='floor v_rms logU(5,50) um/s (ISO 10137 base curve 100 um/s; VC-A 50 um/s) at 24.2 or 48.3 Hz (4-/2-pole motors on 50 Hz) -> a_rms 7.6e-4..1.5e-2 m/s^2'),
        plate_drift=dict(plate, model='ITRF2014-PMM Eurasia (Altamimi et al. 2017)',
                         effect='constant velocity -> zero inertial force (Galilean); only extra Coriolis 2*w_plate*v_ball ~1e-15 m/s^2 is kept'),
        tsunami=dict(value_m=0.0, a_m_s2=0.0, usgs_tsunami_flags_today=sum(x['tsunami'] for x in ev),
                     reason='landlocked, ~370 km to Adriatic coast, studio ~140 m a.s.l.; no tsunami path exists'),
        per_sim=list(brks))
    out = dict(
        id=ID, factors=factors,
        data_sources=[
            'USGS all_day.geojson https://earthquake.usgs.gov/earthquakes/feed/v1.0/summary/all_day.geojson (generated %s) -> %s/usgs_all_day.geojson' % (gen.isoformat(), DATA_DIR),
            'EMSC FDSN https://www.seismicportal.eu/fdsnws/event/1/query?format=json&starttime=2026-12-02T00:00:00&limit=500 -> %s/emsc_today.json' % DATA_DIR,
            'GEOFON FDSN station (response) SK.ZST/SK.MODS https://geofon.gfz-potsdam.de/fdsnws/station/1/query?net=SK&sta=ZST,MODS&level=response -> %s/mseed/zst_station.xml' % DATA_DIR,
            'GEOFON FDSN dataselect SK.ZST..HHZ (Zelezna Studnicka, Bratislava 48.196N 17.103E, Kirnos SKD) windows 2.12 01:30-02:30Z, 05:10-05:20Z, 16:50-17:20Z; 3.12 03:50-04:50Z, 06:30-07:30Z, 07:30-08:00Z -> %s/mseed/' % DATA_DIR,
            'IASPEI Ms formula (Ms = log(A/T) + 1.66 log D + 3.3); Hutton & Boore 1987 BSSA 77 ML attenuation',
            'Altamimi et al. 2017 GJI 209:1906, ITRF2014 plate motion model (Eurasia pole)',
            'Urban/HVAC vibration levels: ISO 10137 / ISO 2631-2 base curves, BBN VC criteria, Groos & Ritter 2009, Lecocq et al. 2020 (literature values, not measured today)'],
        params_per_sim=list(params), sims=sims, chaos_check=chaos, notes='')
    out['notes'] = build_notes(out, plate, quake, big, pol_a)
    json.dump(out, open(OUT_JSON, 'w'), ensure_ascii=False, indent=1, default=str)
    print('written', OUT_JSON)

def build_notes(out, plate, quake, big, pol_a):
    a0 = out['factors']['per_sim'][0]['a_rms_total_m_s2']
    return (f'Все сегодняшние землетрясения (USGS/EMSC, до ~08:00 UTC) прошли через Братиславу за >={quake["gap_h"]:.0f} ч до тиража: остаточное движение в 18:00 CET = 0. '
            f'Крупнейшее: M{big["M"]} {big["place"]} (Ms-оценка a~{big["a_pk_ms2"]:.1e} м/с^2); ближайшее заметное: Польша M3.2, 384 км, '
            f'на станции ZST (Железна студничка) измерено a~{pol_a:.1e} м/с^2, в ~{pol_a / quake["poland_pred_a"]:.0f} раз больше формулы Hutton-Boore ({quake["poland_pred_a"]:.1e}). '
            f'Вероятность, что во время тиража идёт поверхностная волна M>=5: {quake["p_teleseism_during_draw"]:.3f}; региональная Lg: {quake["p_regional_during_draw"]:.1e}. '
            f'Доминирует не сейсмика, а вентиляция здания (24/48 Гц): a_rms~{a0:.1e} м/с^2 в базовом сценарии, микросейсм ~1e-5, трафик ~1e-4..1e-3. '
            f'Дрейф плиты {plate["v_mm_yr"]:.1f} мм/год = {plate["v_m_s"]:.1e} м/с, за тираж {plate["disp_during_draw_m"]:.1e} м, ускорение ~1e-15 м/с^2 (по Галилею ноль). '
            'Цунами = 0. Все эти ускорения <= 1.5e-3 g, но любое из них сдвигает траектории сильнее 1e-9 м, а проверка хаоса показывает, '
            'что уже 1e-9 м меняет числа: факторы меняют исход, но непредсказуемо, т.е. предсказательной силы не имеют.')

if __name__ == '__main__':
    main()
