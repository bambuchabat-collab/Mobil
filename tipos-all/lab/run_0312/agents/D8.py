#!/usr/bin/env python3
"""Agent D8 (N=8): BALL WEAR AND SET AGING for the Extra vyplata draw of Thu 3.12.2026.

Factors: how many sessions the ball set in use has done (draws since 25.3.2024, Mon only, then Mon+Thu
since 23.4.2026, test/rehearsal draws, commissioning tests, rotation among several sets), the resulting
loss of elasticity (restitution drop), mass loss / scuffing (per-ball mass spread), and set-to-set
differences.  Maps them onto drum3d.simulate() parameters:
    restitution, wear_restitution_drop, mass_tol_g, mass_g, mass_g_extra
All other parameters stay at their defaults.  Seeds 8000..8009, chaos check on i=0 with perturb_m=1e-9.

Run:  python3 -I /home/user/Mobil/tipos-all/lab/run_0312/agents/D8.py
Writes /home/user/Mobil/tipos-all/lab/run_0312/agents/D8.json
"""
import sys
sys.dont_write_bytecode = True
import json, math, time, datetime as dt
from statistics import NormalDist
import numpy as np

LAB = '/home/user/Mobil/tipos-all/lab'
RUN = LAB + '/run_0312'
OUT = RUN + '/agents/D8.json'
sys.path.insert(0, RUN)
import drum3d  # noqa: E402

N_AGENT = 8
ID = 'D8'
TODAY = dt.date(2026, 12, 3)

# ----------------------------------------------------------------------------------------------
# 1. How many live draws has the game had before today?  (schedule + repo audit cross-check)
# ----------------------------------------------------------------------------------------------
FIRST_DRAW = dt.date(2024, 3, 25)      # first Extra vyplata draw (Monday), TIPOS launch 19.3.2024
FIRST_THU = dt.date(2026, 4, 23)       # first Thursday draw (repo audit_data.json)


def schedule(until_excl):
    d, out = FIRST_DRAW, []
    while d < until_excl:
        if d.weekday() == 0 or (d.weekday() == 3 and d >= FIRST_THU):
            out.append(d)
        d += dt.timedelta(days=1)
    return out


audit = json.load(open(LAB + '/agent_audit/audit_data.json'))
sched_audit = schedule(dt.date(2026, 11, 17))
assert audit['n'] == len(sched_audit) == 169, (audit['n'], len(sched_audit))
assert audit['weekday_counts'] == {'Mon': sum(d.weekday() == 0 for d in sched_audit),
                                   'Thu': sum(d.weekday() == 3 for d in sched_audit)}
assert audit['missing_vs_schedule'] == [] and audit['first_thursday'] == str(FIRST_THU)
LIVE = schedule(TODAY)                 # all live draws before today's (today's is the next one)
N_LIVE = len(LIVE)                     # 173

# ----------------------------------------------------------------------------------------------
# 2. Calibrate impact rate and impact speeds from the simulator itself (instrumented copy)
# ----------------------------------------------------------------------------------------------
CAL_SEED = 1000 * N_AGENT + 999


def calibrate(seed=CAL_SEED):
    src = open(RUN + '/drum3d.py').read()
    a, b = '        mask = over > 0\n', '        wm = ow > 0\n'
    assert src.count(a) == 1 and src.count(b) == 1
    src = src.replace(a, a + '        _CB(idx, P, V, mask, t)\n').replace(b, b + '        _CW(idx, P, V, wm, t)\n')
    n = 27
    st = {'pbb': np.zeros((n, n), bool), 'pw': np.zeros(n, bool), 'bb': [], 'w': [], 'alive': []}

    def CB(idx, P, V, mask, t):
        G = np.zeros((n, n), bool); G[np.ix_(idx, idx)] = mask
        new = np.triu(G & ~st['pbb'], 1); st['pbb'] = G
        loc = {g: k for k, g in enumerate(idx)}
        for i, j in zip(*np.where(new)):
            d = P[loc[i]] - P[loc[j]]; nv = d / np.linalg.norm(d); dv = V[loc[i]] - V[loc[j]]
            vn = -(dv @ nv); vt = np.linalg.norm(dv - (dv @ nv) * nv)
            st['bb'].append((t, vn, vt))
        st['alive'].append((t, len(idx)))

    def CW(idx, P, V, wm, t):
        G = np.zeros(n, bool); G[idx] = wm
        new = G & ~st['pw']; st['pw'] = G
        for k in np.where(new[idx])[0]:
            nv = P[k] / np.linalg.norm(P[k]); vn = V[k] @ nv; vt = np.linalg.norm(V[k] - vn * nv)
            st['w'].append((t, vn, vt))

    ns = {}
    exec(compile(src, 'drum3d_instrumented', 'exec'), ns)
    ns['_CB'], ns['_CW'] = CB, CW
    p = {}; rng = np.random.default_rng(seed)
    drawn, steps = ns['_run'](ns['_chamber'](27, p, rng), p, rng, 6)
    t0, t1 = 2.0, steps * 1e-3                     # skip the 2 s start-up from the resting pile
    bb = np.array(st['bb']); w = np.array(st['w']); al = np.array(st['alive'])
    thr = 0.05                                      # count impacts with normal speed > 5 cm/s
    sb = (bb[:, 0] >= t0) & (bb[:, 1] > thr); sw = (w[:, 0] >= t0) & (w[:, 1] > thr)
    ball_seconds = al[al[:, 0] >= t0, 1].sum() * 1e-3
    lam_bb = 2 * sb.sum() / ball_seconds; lam_w = sw.sum() / ball_seconds
    m = 3.6e-3; e = 0.80
    # Archard "work" per ball-impact: F*s ~ J*v_t, J = m_eff (1+e) v_n; ball-ball wear shared by 2 balls
    q_bb = 0.5 * (m / 2) * (1 + e) * bb[sb, 1] * bb[sb, 2]
    q_w = m * (1 + e) * w[sw, 1] * w[sw, 2]
    vn_all = np.concatenate([bb[sb, 1], bb[sb, 1], w[sw, 1]])   # per ball-impact normal speeds
    q_all = np.concatenate([q_bb, q_bb, q_w])
    return {'seed': seed, 'sim_time_s': round(t1, 3), 'window_s': [t0, round(t1, 3)],
            'impact_threshold_m_s': thr,
            'rate_ball_ball_per_ball_s': round(float(lam_bb), 3), 'rate_wall_per_ball_s': round(float(lam_w), 3),
            'rate_total_per_ball_s': round(float(lam_bb + lam_w), 3),
            'vn_median_m_s': round(float(np.median(vn_all)), 3), 'vn_p90_m_s': round(float(np.percentile(vn_all, 90)), 3),
            'vn_p99_m_s': round(float(np.percentile(vn_all, 99)), 3), 'vn_max_m_s': round(float(vn_all.max()), 3),
            'mean_archard_work_J_per_ball_impact': float(q_all.mean()),
            'n_impacts_counted': int(len(vn_all)), 'drawn_in_calibration': drawn}, vn_all


# ----------------------------------------------------------------------------------------------
# 3. Scenario priors (Latin hypercube, 10 strata) -> physical quantities -> simulate() params
# ----------------------------------------------------------------------------------------------
V_REF = 10.0          # m/s, reference impact speed of table-tennis-ball fatigue data (rally impacts)
H_SHELL = 1.0e8       # Pa, indentation hardness of ABS / celluloid shell (~100 MPa)
RHO_SHELL = 1050.0    # kg/m^3, ABS
NSETS_VALUES = [1, 2, 3, 4, 6]
NSETS_W = [0.10, 0.35, 0.25, 0.15, 0.15]  # NZ: 2 sets/game; Florida: 6 sets/game; TIPOS small lottery


def lhs(n, d, rng):
    u = np.empty((n, d))
    for j in range(d):
        u[:, j] = (rng.permutation(n) + rng.uniform(0, 1, n)) / n
    return u


def U(a, b, u): return a + (b - a) * u
def LU(a, b, u): return math.exp(math.log(a) + (math.log(b) - math.log(a)) * u)


def scenario(u, cal, vn_all, rng):
    s = {}
    c = np.cumsum(NSETS_W); s['n_sets'] = NSETS_VALUES[int(np.searchsorted(c, u[0] * c[-1]))]
    s['test_draws_per_night'] = 1 + int(u[1] * 6)                  # 1..6 pre-draw tests / rehearsals
    k = 1 + s['test_draws_per_night']                                 # sessions per draw night
    s['commissioning_sessions_total'] = round(U(50, 500, u[2]))      # acceptance/certification 2024
    replaced = u[3] < 0.25
    if replaced:
        start = dt.date(2025, 1, 1) + dt.timedelta(days=int(U(0, (dt.date(2026, 11, 30) - dt.date(2025, 1, 1)).days, u[4])))
        made = start - dt.timedelta(days=30)
    else:
        start, made = FIRST_DRAW, dt.date(2024, 2, 1)
    s['set_in_service_since'] = str(start); s['set_replaced_after_launch'] = bool(replaced)
    live_period = sum(1 for d in LIVE if d >= start)
    s['live_draws_in_service_period'] = live_period
    # set rotation: each night one of n_sets is chosen at random -> binomial usage of today's set
    s['live_draws_with_this_set'] = int(rng.binomial(live_period, 1.0 / s['n_sets']))
    cert = 0 if replaced else s['commissioning_sessions_total'] / s['n_sets']
    s['sessions_with_this_set'] = round(s['live_draws_with_this_set'] * k + (k - 1) + cert, 1)  # +today's tests
    s['air_time_per_session_s'] = round(U(40, 150, u[5]), 1)
    s['impact_rate_per_ball_s'] = round(cal['rate_total_per_ball_s'] * U(0.7, 1.3, u[6]), 3)
    N_imp = s['sessions_with_this_set'] * s['air_time_per_session_s'] * s['impact_rate_per_ball_s']
    s['impacts_per_ball'] = float(f'{float(N_imp):.4g}')
    s['set_age_years'] = round((TODAY - made).days / 365.25, 3)
    # --- restitution ---------------------------------------------------------------------------
    s['set_restitution_offset'] = round(0.008 * NormalDist().inv_cdf(min(max(u[7], 1e-6), 1 - 1e-6)), 4)
    m_sn = U(4, 10, u[8]); n_fail = LU(2e4, 2e5, u[9]); de_end = U(0.04, 0.10, u[10]); beta = U(0.5, 1.0, u[11])
    D = N_imp * float(np.mean((vn_all / V_REF) ** m_sn)) / n_fail       # Miner damage vs. TT-ball life
    de_fat = de_end * min(D, 1.0) ** beta
    r_age = U(0.0, 0.003, u[12]); de_age = r_age * s['set_age_years']
    s_max = U(0.0, 0.006, u[13]); n_s = LU(2e5, 2e6, u[14]); de_scuff = s_max * (1 - math.exp(-N_imp / n_s))
    s.update({'fatigue_SN_exponent': round(m_sn, 3), 'fatigue_N_fail_at_10ms': round(n_fail),
              'fatigue_de_end_of_life': round(de_end, 4), 'fatigue_beta': round(beta, 3),
              'fatigue_damage_D': float(f'{D:.3g}'), 'de_fatigue': round(float(de_fat), 6),
              'aging_rate_per_year': round(float(r_age), 6), 'de_aging': round(float(de_age), 6),
              'scuff_de_max': round(float(s_max), 6), 'scuff_N_scale': round(n_s), 'de_scuff': round(float(de_scuff), 6)})
    # --- mass ----------------------------------------------------------------------------------
    sig_manuf = U(0.020, 0.040, u[15]); K = LU(1e-6, 1e-4, u[16]); cv = U(0.3, 0.7, u[17])
    dm_mean_g = RHO_SHELL * K * N_imp * cal['mean_archard_work_J_per_ball_impact'] / H_SHELL * 1000
    sig_wear = cv * dm_mean_g
    s.update({'mass_sigma_manufacturing_g': round(sig_manuf, 4), 'archard_K': float(f'{K:.3g}'),
              'mass_loss_mean_mg': round(float(dm_mean_g) * 1000, 4), 'mass_loss_cv': round(cv, 3),
              'mass_sigma_wear_g': float(f'{sig_wear:.3g}')})
    params = {'restitution': round(float(0.80 + s['set_restitution_offset']), 4),
              'wear_restitution_drop': round(float(de_fat + de_age + de_scuff), 5),
              'mass_tol_g': round(float(math.hypot(sig_manuf, sig_wear)), 5),
              'mass_g': round(float(3.6 - dm_mean_g), 6),
              'mass_g_extra': round(float(3.6 - dm_mean_g), 6)}
    s['e_effective_at_22C'] = round(params['restitution'] - params['wear_restitution_drop'], 5)
    return params, s


def main():
    t_start = time.time()
    cal, vn_all = calibrate()
    print('calibration:', {k: cal[k] for k in ('rate_total_per_ball_s', 'vn_median_m_s', 'vn_p90_m_s')}, flush=True)
    rng = np.random.default_rng(1000 * N_AGENT + 777)            # scenario RNG, separate from sim seeds
    UU = lhs(10, 18, rng)
    params_list, deriv = [], []
    for i in range(10):
        pr, s = scenario(UU[i], cal, vn_all, rng)
        params_list.append(pr); deriv.append(s)
    sims = []
    for i, pr in enumerate(params_list):
        seed = 1000 * N_AGENT + i; t0 = time.time()
        r = drum3d.simulate(pr, seed)
        sims.append({'seed': seed, 'main': [int(x) for x in r['main']], 'extra': int(r['extra'])})
        print(i, seed, pr, '->', sims[-1]['main'], sims[-1]['extra'], f'{time.time() - t0:.1f}s', flush=True)
    pp = dict(params_list[0]); pp['perturb_m'] = 1e-9
    rp = drum3d.simulate(pp, 1000 * N_AGENT)
    base = sims[0]; pert = {'seed': 1000 * N_AGENT, 'main': [int(x) for x in rp['main']], 'extra': int(rp['extra'])}
    changed = (base['main'] != pert['main']) or (base['extra'] != pert['extra'])
    print('chaos:', base, pert, 'changed' if changed else 'same', flush=True)
    # control: same seed with all-default params (new, unworn nominal set) -> does wear itself move the result?
    rc = drum3d.simulate({}, 1000 * N_AGENT)
    control = {'seed': 1000 * N_AGENT, 'params': 'all defaults (no wear)', 'main': [int(x) for x in rc['main']], 'extra': int(rc['extra'])}
    print('control (defaults):', control, flush=True)

    from collections import Counter
    cm = Counter(x for s in sims for x in s['main']); ce = Counter(s['extra'] for s in sims)
    drops = [p['wear_restitution_drop'] for p in params_list]; tols = [p['mass_tol_g'] for p in params_list]
    imp = [s['impacts_per_ball'] for s in deriv]; sess = [s['sessions_with_this_set'] for s in deriv]
    out = {
        'id': ID,
        'factors': {
            'group': 'BALL WEAR AND SET AGING',
            'live_draws_before_today': N_LIVE,
            'live_draws_detail': f'{N_LIVE} draws {LIVE[0]}..{LIVE[-1]} (Mon from 25.3.2024, Mon+Thu from 23.4.2026); today = draw #{N_LIVE + 1}',
            'set_rotation': f'n_sets in {NSETS_VALUES} (weights {NSETS_W}); today\'s set used in Binomial(live draws, 1/n_sets) draws',
            'sessions_per_draw_night': 'live + 1..6 test/rehearsal draws (NZ: 2 uses/night; Florida: 6-7 test draws)',
            'commissioning_sessions_2024': '50..500 shared among original sets; 25% chance today\'s set is a replacement put in service 2025-01..2026-11',
            'air_time_per_session_s': '40..150',
            'impacts_per_ball_per_s': f"{cal['rate_total_per_ball_s']} (drum3d calibration) x 0.7..1.3",
            'sessions_with_set_range': [min(sess), max(sess)],
            'impacts_per_ball_range': [min(imp), max(imp)],
            'restitution_new_set': '0.80 + N(0, 0.008) (ITTF rebound window 240-260 mm/305 mm -> e 0.887-0.923, +/-0.018 per ball)',
            'wear_restitution_drop': 'fatigue (Miner vs TT-ball life, S-N exp 4..10, v_ref 10 m/s) + polymer aging 0..0.003/yr + scuffing 0..0.006',
            'wear_restitution_drop_range': [min(drops), max(drops)],
            'mass_tol_g': 'sqrt(sigma_manuf^2 + sigma_wear^2); sigma_manuf 0.020..0.040 g (Texas +/-0.095 g, NZ 0.45 g range on 12 g, ITTF 2.67-2.77 g); sigma_wear = CV x Archard loss',
            'mass_tol_g_range': [min(tols), max(tols)],
            'mass_g': '3.6 g minus mean Archard abrasion loss (K 1e-6..1e-4, H 100 MPa, rho 1050) - micrograms to a few mg',
        },
        'data_sources': [
            'repo: lab/agent_audit/audit_data.json - 169 Extra vyplata draws 2024-03-25..2026-11-16, Mon 139 / Thu 30, first Thu 2026-04-23, none missing vs schedule; +4 scheduled draws 19.11-30.11 => 173',
            'noviny.sk PR (via web search): EXTRA VYPLATA launched 19.3.2024, first draw 25.3.2024, Monday draws',
            'https://www.texaslottery.com/export/sites/lottery/Games/drawing_procedures.html - ping-pong balls within 0.095 g of set average; multiple ball sets, randomly designated per drawing',
            'https://fyi.org.nz/request/9827 (Lotto NZ OIA 2019) - 2 sets per game chosen by coin toss, each set used twice per draw night (final rehearsal + live), checked/weighed after <=10 draws, 0.45 g max spread on 11-13 g balls, no failures to date',
            'https://floridalottery.com/about/integrity - 3 machines and 6 ball sets per game, random selection, sets weighed before and after each drawing',
            'https://flrules.org/gateway/notice_Files.asp?ID=9260025 - primary/secondary set; 6-7 test draws per drawing',
            'https://newsarchive.tabletennisengland.co.uk/content/uploads/2014/09/Plastic_Balls_Q_A.pdf - ITTF ball tolerances: 2.67-2.77 g, rebound 240-260 mm from 305 mm',
            f'drum3d.py instrumented copy (seed {CAL_SEED}, default params): impact rate and impact-speed distribution',
            'scratchpad copies: /tmp/claude-0/-home-user-Mobil/719827ba-fdad-545b-9011-edbf1daf2521/scratchpad/sim0312/D8/',
        ],
        'calibration': cal,
        'params_per_sim': params_list,
        'derivation_per_sim': deriv,
        'sims': sims,
        'chaos_check': {'base': base, 'perturbed': pert, 'perturb_m': 1e-9, 'changed': changed},
        'control_default_params': control,
        'counts_main': dict(sorted(cm.items(), key=lambda kv: (-kv[1], kv[0]))),
        'counts_extra': dict(sorted(ce.items(), key=lambda kv: (-kv[1], kv[0]))),
        'notes': '',
        'runtime_s': round(time.time() - t_start, 1),
    }
    out['notes'] = (
        f"Today's set has done ~{min(sess):.0f}-{max(sess):.0f} air sessions (~{min(imp):.2g}-{max(imp):.2g} impacts per ball, "
        f"median normal impact speed {cal['vn_median_m_s']} m/s, p90 {cal['vn_p90_m_s']} m/s, i.e. 10-20x softer than table-tennis impacts). "
        f"Fatigue damage is tiny, so wear_restitution_drop = {min(drops):.4f}..{max(drops):.4f} (mostly aging+scuffing), "
        f"comparable to 1-3 degC of the simulator's own temperature term (0.002/degC); set-to-set restitution offset +/-0.008 is of the same order. "
        f"Archard abrasion gives mean mass loss of micrograms to ~mg per ball, so mass_tol_g ({min(tols):.4f}..{max(tols):.4f} g) is dominated by the "
        f"manufacturing tolerance of the set, not by wear. These are honest physics estimates with wide priors (no Akanis/TIPOS ball data published). "
        f"Chaos check: perturb_m=1e-9 {'CHANGED' if changed else 'did not change'} the result, so the specific numbers are set by chaotic "
        f"trajectory divergence, not by the wear factors; the factors only change the (unchanged-in-expectation) uniform distribution's realisation."
    )
    with open(OUT, 'w') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print('wrote', OUT, f'{time.time() - t_start:.1f}s')


if __name__ == '__main__':
    main()
