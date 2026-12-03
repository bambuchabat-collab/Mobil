"""Agent D2 (N=2): BALL DIAMETER AND SURFACE factors for the Extra vyplata drum (draw 3.12.2026).

Factors: set diameter tolerance, ball sphericity (roundness), surface roughness / printed-number relief -> drag.
Run:  python3 -I /home/user/Mobil/tipos-all/lab/run_0312/agents/D2.py
Writes agents/D2.json next to this script.

Parameter mapping (all formulas are also written into D2.json):
  Re_eff        = v_rel * d / nu, v_rel in 4.5..12 m/s (ball terminal speed ~8 m/s, jet ~12.3 m/s) -> 1.5e4..4.0e4
  cd_smooth     = Clift-Gauvin standard-drag correlation at Re_eff
  f_turb        = 0.80..1.00   free-stream turbulence lowers sphere drag at Re 2e4..8e4 (Moradian, Ting, Cheng 2009)
  f_rough       = 1 + 10*k/d   k = relief height of print/label/foam skin 20..100 um, subcritical regime (Achenbach 1974)
  cd            = cd_smooth * f_turb * f_rough
  diam_tol_mm   = sqrt(sigma_set^2 + (delta/sqrt(12))^2)   sigma_set = std of set diameters, delta = roundness (max-min d)
  cd_tol        = sqrt(sigma_surf^2 + (delta/d)^2)          per-ball drag scatter: finish/label placement + shape
  print relief  = cd_i = cd * (1 + eps_print*(digits(i)-1)), eps_print = A_frac_per_digit * beta,
                  A_frac_per_digit = 2 spots * 30 mm^2 / (pi d^2) = 0.0076, beta = -0.5..+0.5 (local drag change of
                  printed patch, sign unknown) -> eps_print within +-0.0038
The per-ball cd array needs a thin shim: drum3d.simulate() passes the same params to the 7-ball extra chamber, where
a 27-element cd array would not broadcast. The shim only slices the array to the chamber size (balls 1..7 = single
digit = base cd). It does not change physics or the random-number stream (same rng calls in the same order).
"""
import json, os, sys, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import drum3d  # noqa: E402

ID, N = 'D2', 2
D_M = 2 * 0.025                     # nominal ball diameter in drum3d (r_ball default 0.025 m)
NU = 1.81e-5 / drum3d.air_density(22, 1013, 45)   # kinematic viscosity at default room state (other agents own T/p/RH)

_orig_chamber = drum3d._chamber
def _chamber_shim(n, p, rng, extra=False):
    cd = p.get('cd', 0.47)
    if not np.isscalar(cd):
        p = dict(p); p['cd'] = np.asarray(cd, float)[:n]
    return _orig_chamber(n, p, rng, extra)
drum3d._chamber = _chamber_shim

def cd_clift_gauvin(re):
    return 24 / re * (1 + 0.15 * re ** 0.687) + 0.42 / (1 + 42500 * re ** -1.16)

def factor_table():
    """Latin hypercube over the D2 factors, 10 strata each, fixed design seed (independent of the sim seeds)."""
    lo_hi = {
        'Re_eff':       (1.5e4, 4.0e4),
        'f_turb':       (0.80, 1.00),
        'k_relief_um':  (20.0, 100.0),
        'sigma_set_mm': (0.03, 0.25),
        'roundness_mm': (0.05, 0.40),
        'sigma_surf':   (0.01, 0.05),
        'beta_print':   (-0.5, 0.5),
    }
    drng = np.random.default_rng(20261203)
    rows = [dict() for _ in range(10)]
    for name, (lo, hi) in lo_hi.items():
        strata = drng.permutation(10)
        for i in range(10):
            u = (strata[i] + drng.uniform()) / 10
            rows[i][name] = lo + u * (hi - lo)
    return rows, lo_hi

def to_params(f):
    cd_s = cd_clift_gauvin(f['Re_eff'])
    f_rough = 1 + 10 * (f['k_relief_um'] * 1e-6) / D_M
    cd = cd_s * f['f_turb'] * f_rough
    diam_tol = math.sqrt(f['sigma_set_mm'] ** 2 + (f['roundness_mm'] / math.sqrt(12)) ** 2)
    cd_tol = math.sqrt(f['sigma_surf'] ** 2 + (f['roundness_mm'] / (D_M * 1000)) ** 2)
    a_frac = 2 * 30.0 / (math.pi * (D_M * 1000) ** 2)
    eps_print = a_frac * f['beta_print']
    digits = np.array([len(str(i + 1)) for i in range(27)])
    cd_arr = cd * (1 + eps_print * (digits - 1))
    derived = dict(cd_smooth=round(cd_s, 4), f_rough=round(f_rough, 5), cd_base=round(cd, 4),
                   eps_print_per_digit=round(eps_print, 5))
    params = {'cd': [round(float(x), 5) for x in cd_arr], 'cd_tol': round(cd_tol, 5),
              'diam_tol_mm': round(diam_tol, 4)}
    return params, derived

def run(params, seed):
    p = dict(params); p['cd'] = np.array(p['cd'])
    r = drum3d.simulate(p, seed)
    return {'seed': seed, 'main': [int(x) for x in r['main']], 'extra': int(r['extra'])}

def make_notes(sims, chaos, pps):
    from collections import Counter
    cm = Counter(x for s in sims for x in s['main']); ce = Counter(s['extra'] for s in sims)
    top = ', '.join('%d:%d' % kv for kv in sorted(cm.items(), key=lambda kv: (-kv[1], kv[0]))[:10])
    cds = [q['derived']['cd_base'] for q in pps]; cts = [q['params']['cd_tol'] for q in pps]
    dts = [q['params']['diam_tol_mm'] for q in pps]; eps = [q['derived']['eps_print_per_digit'] for q in pps]
    m, g, rho, A = 3.6e-3, 9.81, drum3d.air_density(22, 1013, 45), math.pi * 0.025 ** 2
    vt = [math.sqrt(2 * m * g / (rho * c * A)) for c in (max(cds), min(cds))]
    bm, pm = chaos['base']['main'], chaos['perturbed']['main']
    n_same = sum(a == b for a, b in zip(bm, pm))
    return ' '.join([
        'Main-number counts over the 10 sims (number:count): %s; never drawn: %s. Extra counts: %s.' % (
            top, sorted(set(range(1, 28)) - set(cm)), dict(sorted(ce.items()))),
        'Ranges actually used: cd %.3f-%.3f (terminal speed %.1f-%.1f m/s), cd_tol %.3f-%.3f, diam_tol_mm %.3f-%.3f, '
        'print relief %.4f..%.4f per extra digit.' % (min(cds), max(cds), vt[0], vt[1], min(cts), max(cts),
                                                         min(dts), max(dts), min(eps), max(eps)),
        'Size of effects: drag force ~ cd*d^2, so diameter scatter 0.06-0.23 mm on 50 mm = 0.2-0.9 % of force; '
        'per-ball cd scatter 1.3-4.8 %; print relief <= 0.4 %; base cd shift (turbulence) up to -20 %. '
        'drum3d contacts are soft (k=400 N/m): overlap at 5 m/s ~ v*sqrt(m*/k) ~ 10 mm, i.e. 50x the diameter '
        'tolerance, so diameter tolerance enters the model almost only through drag area.',
        'Chaos check (seed %d, perturb_m 1e-9): base %s+%d -> perturbed %s+%d, %d of 6 main positions unchanged, '
        'changed=%s. A 1e-9 m shift reshuffles the draw, so the 0.2-20 %% force changes from D2 factors only act as '
        'another reseed: they decide WHICH chaotic trajectory we get, not which numbers are favoured.' % (
            chaos['seed'], bm, chaos['base']['extra'], pm, chaos['perturbed']['extra'], n_same, chaos['changed']),
        'Only number-linked D2 factor is printed-number relief (balls 10-27 carry two digits); <=0.4 % drag difference '
        'would need ~1e5+ draws to show as a bias, so 10 runs say nothing about it. Honest conclusion: D2 factors do '
        'not make the draw predictable; frequencies above are chaos/seed noise.',
        'Technical: per-ball cd array passed through a shim around drum3d._chamber that slices it to the chamber size '
        '(extra chamber balls 1-7 = base cd); rng stream unchanged. A timing run with all defaults at seed 2000 '
        '(not one of the 10) gave [19, 14, 13, 16, 7, 24]+1, vs %s+%d with D2 params at the same seed.' % (
            sims[0]['main'], sims[0]['extra']),
    ])

def main():
    rows, ranges = factor_table()
    params_per_sim, sims = [], []
    for i, f in enumerate(rows):
        params, derived = to_params(f)
        seed = 1000 * N + i
        res = run(params, seed)
        params_per_sim.append({'i': i, 'seed': seed, 'factors': {k: round(v, 5) for k, v in f.items()},
                               'derived': derived, 'params': params})
        sims.append(res)
        print(i, seed, res['main'], res['extra'], 'cd_base', derived['cd_base'], 'cd_tol', params['cd_tol'],
              'diam_tol_mm', params['diam_tol_mm'], flush=True)
    p0 = dict(params_per_sim[0]['params']); p0['perturb_m'] = 1e-9
    pert = run(p0, 1000 * N)
    chaos = {'seed': 1000 * N, 'perturb_m': 1e-9,
             'base': {'main': sims[0]['main'], 'extra': sims[0]['extra']},
             'perturbed': {'main': pert['main'], 'extra': pert['extra']},
             'changed': (pert['main'] != sims[0]['main']) or (pert['extra'] != sims[0]['extra'])}
    print('chaos', chaos, flush=True)

    out = {
        'id': ID,
        'factors': {
            'group': 'ball diameter and surface: diameter tolerance, roughness / print relief -> cd, cd_tol, sphericity',
            'ranges': {k: list(v) for k, v in ranges.items()},
            'formulas': {
                'Re_eff': 'v_rel*d/nu, d=0.05 m, nu=%.3e m2/s (22 C, 1013 hPa, 45%% RH defaults), v_rel 4.5..12 m/s' % NU,
                'cd_smooth': 'Clift-Gauvin: 24/Re*(1+0.15*Re^0.687) + 0.42/(1+42500*Re^-1.16) -> 0.43..0.48',
                'cd': 'cd_smooth * f_turb * (1 + 10*k/d)',
                'diam_tol_mm': 'sqrt(sigma_set^2 + (roundness/sqrt(12))^2)  [drum3d: std of diameter, mm]',
                'cd_tol': 'sqrt(sigma_surf^2 + (roundness/d)^2)  [drum3d: relative std of per-ball cd]',
                'print_relief': 'cd_i = cd*(1+eps*(digits_i-1)), eps = 0.0076*beta, beta -0.5..0.5; balls 10..27 differ',
            },
            'justification': [
                'ITTF 40 mm plastic ball: diameter 40.00-40.60 mm per ball, approved balls measured 40.02-40.40 mm '
                '(uniform-width std 0.11-0.17 mm), roundness (max-min diameter on one ball) < 0.25 mm, celluloid < 0.35 mm. '
                'Scaled to the 50 mm drum3d ball (x1.25) and to molded foam -> sigma_set 0.03-0.25 mm, roundness 0.05-0.40 mm.',
                'Rubber lottery balls (Smartplay via balls.com): 51.10 mm +-0.5 mm on any axis -> upper bound (std 0.29 mm).',
                'Smartplay validation: micrometer 0.01 mm, go/no-go aperture gauge, scale 0.001 g -> matched sets are '
                'sorted much tighter than the single-ball limits, so the low end of the range is realistic.',
                'Akanis (machine maker for TIPOS): in-house closed-cell foam balls with printed numbers/labels, optional '
                'RFID chip, "precision testing (diameter and weight)"; no numeric tolerance published.',
                'Re = 1.5e4..4e4 is subcritical: Achenbach (1974) - roughness lowers the critical Re but k/d = 4e-4..2e-3 '
                'still gives Re_crit ~1e5 or more; golf-ball dimples (k/d ~5e-3) are needed for a crisis near 4-5e4. '
                'So relief changes cd by at most ~2 %.',
                'Moradian, Ting, Cheng (2009, Exp. Therm. Fluid Sci. 33:460): Re 2.2e4-8e4, Tu up to 10.7 % - drag always '
                'decreases with Tu; drum turbulence is strong, hence f_turb 0.80-1.00 (largest D2 lever on cd).',
                'Sphericity: an out-of-round ball changes frontal area by ~roundness/d (0.1-0.8 %) and contact radius by '
                'up to roundness/2; drum3d has no ball orientation, so both go in as static per-ball scatter.',
            ],
        },
        'data_sources': [
            'https://newsarchive.tabletennisengland.co.uk/content/uploads/2014/09/Plastic_Balls_Q_A.pdf (ITTF Equipment '
            'Committee Q&A: diameter, roundness, measured diameters) -> scratchpad sim0312/D2/tte_plastic_balls_qa.{pdf,txt}',
            'https://balls.com/?p=300 (Smartplay rubber drawing balls 51.10 mm +-0.5 mm) -> balls_com_rubber_spec.html',
            'https://smartplay.com/lottery-products/lottery-drawing-balls (38/40 mm table-tennis, 40/50 mm foam air-mix balls)',
            'https://smartplay.com/lottery-products/drawing-ball-validation-tools (0.01 mm micrometer, go/no-go gauge, 0.001 g)',
            'https://www.texaslottery.com/export/sites/lottery/Games/drawing_procedures.html (ping-pong balls within '
            '0.095 g of set mean - context for how tight sets are)',
            'https://www.akanis.tech and /drawing-ball-configurator/ (foam balls, printed numbers, labels, RFID)',
            'Achenbach E. 1974, J. Fluid Mech. 65:113-125, doi 10.1017/S0022112074001285 (roughness vs critical Re; abstract)',
            'Moradian N., Ting D.S-K., Cheng S. 2009, Exp. Therm. Fluid Sci. 33:460-471 (free-stream turbulence lowers '
            'sphere drag, Re 2.2e4-8e4)',
            'Clift R., Grace J., Weber M. 1978, Bubbles, Drops and Particles (Clift-Gauvin standard drag curve)',
            'Bearman P., Harvey J. 1976, Aeronaut. Q. 27:112 (golf-ball dimples move the drag crisis to Re ~4-6e4)',
        ],
        'params_per_sim': params_per_sim,
        'sims': sims,
        'chaos_check': chaos,
        'notes': make_notes(sims, chaos, params_per_sim),
    }
    path = os.path.join(HERE, ID + '.json')
    with open(path, 'w') as fh:
        json.dump(out, fh, indent=1, ensure_ascii=False)
    print('wrote', path)

if __name__ == '__main__':
    main()
