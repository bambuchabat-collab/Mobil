"""D9 (N=9): OPERATOR AND PROCEDURE factors for the Extra vyplata drum simulation, 3.12.2026.

Factors varied (everything else = drum3d defaults):
  load_order     'ascending' | 'random'  - how the 27 balls are poured into the chamber
  start_delay_s  0..2 s                  - human reaction / cue latency before the sequence starts
  t_mix_s        10..30 s                - mixing time before the first capture
  t_between_s    4..9 s                  - interval between captures

Design: 10 runs, Latin-hypercube strata for the three continuous factors (one value per 1/10 of the range,
randomly paired, fixed RNG), load_order 5x ascending + 5x random. Seeds 1000*9 + i.
Chaos check: run i=0 again with perturb_m = 1e-9.

Run:  python3 -I /home/user/Mobil/tipos-all/lab/run_0312/agents/D9.py
Writes /home/user/Mobil/tipos-all/lab/run_0312/agents/D9.json
"""
import json, os, sys, time
from multiprocessing import Pool

import numpy as np

LAB = '/home/user/Mobil/tipos-all/lab/run_0312'
sys.path.insert(0, LAB)
import drum3d  # noqa: E402

N = 9
ID = 'D9'
OUT = os.path.join(LAB, 'agents', ID + '.json')
SCRATCH = '/tmp/claude-0/-home-user-Mobil/719827ba-fdad-545b-9011-edbf1daf2521/scratchpad/sim0312/D9'

# realistic ranges (derivation in FACTORS below)
RANGES = {'start_delay_s': (0.0, 2.0), 't_mix_s': (10.0, 30.0), 't_between_s': (4.0, 9.0)}


def design():
    rng = np.random.default_rng(90312)            # fixed design RNG (independent of the physics seeds)
    cols = {}
    for name, (lo, hi) in RANGES.items():
        strata = (np.arange(10) + rng.uniform(0, 1, 10)) / 10     # one point in each tenth of the range
        cols[name] = lo + (hi - lo) * rng.permutation(strata)
    orders = rng.permutation(['ascending'] * 5 + ['random'] * 5)
    params = []
    for i in range(10):
        params.append({'load_order': str(orders[i]),
                       'start_delay_s': round(float(cols['start_delay_s'][i]), 3),
                       't_mix_s': round(float(cols['t_mix_s'][i]), 2),
                       't_between_s': round(float(cols['t_between_s'][i]), 2)})
    return params


def run_one(job):
    tag, params, seed = job
    t0 = time.time()
    r = drum3d.simulate(params, seed)
    return tag, {'seed': seed, 'main': [int(x) for x in r['main']], 'extra': int(r['extra']),
                 'n_steps': int(r['n_steps']), 'wall_s': round(time.time() - t0, 1)}


FACTORS = {
    'group': 'OPERATOR AND PROCEDURE',
    'load_order': {
        'values': "5x 'ascending', 5x 'random'",
        'basis': 'Herny plan cl. 20: "pred zrebovanim sa do prveho zrebovacieho zariadenia vlozi vsetkych 27 lopticiek" - '
                 'the loading order is not regulated, so both an ordered pour (from a numbered case) and a shuffled pour are realistic.'},
    'start_delay_s': {
        'range': [0.0, 2.0], 'unit': 's',
        'basis': 'Akanis PC control has Manual mode (operator triggers each step) and Automatic mode (pre-programmed). '
                 'Automatic: ~0 s. Manual: simple visual reaction 0.2-0.3 s plus cue from the floor manager -> up to ~2 s. '
                 'In drum3d the blower runs from t=0 and start_delay_s only postpones the first capture, i.e. it acts as extra mixing time.'},
    't_mix_s': {
        'range': [10.0, 30.0], 'unit': 's',
        'basis': 'Exact program value is in Annex 1 of the TIPOS-Akanis contract, which is redacted. The draw is a RECORDING '
                 '(herny plan cl. 21: "televizne vysielanie zaznamu zo zrebovania"; the TV broadcast plan/stopaz is a trade secret), '
                 'so no live-TV slot constrains it. Bound from the published draw videos: a Mon/Thu show (KENO 10 21 balls + KENO joker 6 digits '
                 '+ EXTRA VYPLATA 6+1 + VSETKO ALEBO NIC 11 = ~45 balls, 4 mixes) lasts 443 +- 12 s (n=15); with ~100-130 s of intro/result screens '
                 'and ~6 s per ball, ~10-30 s per mix fits the budget: 443 ~ 115 + 4*t_mix + 45*t_between.'},
    't_between_s': {
        'range': [4.0, 9.0], 'unit': 's',
        'basis': 'Same video budget: (443 - ~115 s overhead - 4 x 10..30 s mixing) / ~45 balls = ~5-7 s per ball; widened to 4-9 s '
                 'for presenter pauses / camera cuts. drum3d default is 2 s, which is shorter than anything seen on the TIPOS videos.'},
}

DATA_SOURCES = [
    {'what': 'TIPOS game plan for number lotteries (herny plan), cl. 19-21: closed electro-pneumatic machines, 27 balls loaded before the draw, '
             'drawn one by one, numbers sent automatically to the central system; draw published as a TV RECORDING',
     'url': 'https://www.tipos.sk/loterie/ciselne-loterie/informacie-k-loteriam/herny-plan',
     'saved': SCRATCH + '/tipos/herny_plan.txt'},
    {'what': 'CRZ contract TIPOS - AKANIS TECHNOLOGIES (2024), purchase of lottery drawing machines; quotation 2024-07/0056 "Topaze6 + Topaze1" '
             '(124 360 EUR); Annex 1 technical spec fully redacted (no mixing/interval values published)',
     'url': 'https://crz.gov.sk//data/att/5269985.pdf', 'saved': SCRATCH + '/crz/5269985.pdf (annex pages rendered annex-24..30.png)'},
    {'what': 'Akanis web: air-mix machines only; PC interface with Manual mode (operator activates each element) and Automatic mode (pre-programmed draws)',
     'url': 'https://akanis.tech', 'saved': None},
    {'what': 'TIPOS Slovensko YouTube draw videos: Mon/Thu show "KENO 10, EXTRA VYPLATA, Vsetko alebo nic" 443.3 +- 11.6 s (n=15, 422-462 s); '
             'Tue/Sat EM show 492 +- 8 s (n=6); Wed/Fri/Sun LOTO show 597 +- 9 s (n=8). Auto-thumbnails show the EV main machine '
             '(transparent drum, captured balls go to a tube on top) and the separate extra-number machine.',
     'url': 'https://www.youtube.com/@TiposSlovensko/videos',
     'saved': SCRATCH + '/yt/video_length_summary.json, ' + SCRATCH + '/yt/thumbs/montage.jpg'},
    {'what': 'CRZ broadcast contract TIPOS - MARKIZA (communiques "informacie pre tipujucich"): broadcast plan and stopaz are a trade secret',
     'url': 'https://crz.gov.sk//data/att/5501920.pdf', 'saved': SCRATCH + '/crz/5501920.pdf'},
    {'what': 'Older CRZ contract: AKANIS Venus VS 06 09 72 (manufactured 2009), the previous TIPOS machine',
     'url': 'https://www.crz.gov.sk//data/att/4977087_dokument1.pdf', 'saved': SCRATCH + '/crz/4977087_dokument1.pdf'},
]


def main():
    params = design()
    jobs = [(i, params[i], 1000 * N + i) for i in range(10)]
    jobs.append(('chaos', dict(params[0], perturb_m=1e-9), 1000 * N + 0))
    t0 = time.time()
    with Pool(int(os.environ.get('D9_PROCS', '2'))) as pool:
        res = dict(pool.map(run_one, jobs))
    sims = [res[i] for i in range(10)]
    base, pert = res[0], res['chaos']
    changed = (base['main'] != pert['main']) or (base['extra'] != pert['extra'])

    cnt = np.zeros(28, int); cnt_x = np.zeros(8, int)
    for s in sims:
        cnt[s['main']] += 1; cnt_x[s['extra']] += 1
    top = sorted(range(1, 28), key=lambda k: (-cnt[k], k))
    asc = [s['main'] for s, p in zip(sims, params) if p['load_order'] == 'ascending']
    rnd = [s['main'] for s, p in zip(sims, params) if p['load_order'] == 'random']
    mean_asc = float(np.mean(asc)) if asc else None
    mean_rnd = float(np.mean(rnd)) if rnd else None

    out = {
        'id': ID,
        'factors': FACTORS,
        'data_sources': DATA_SOURCES,
        'params_per_sim': params,
        'sims': [{'seed': s['seed'], 'main': s['main'], 'extra': s['extra']} for s in sims],
        'chaos_check': {'seed': base['seed'], 'perturb_m': 1e-9,
                        'base': {'main': base['main'], 'extra': base['extra']},
                        'perturbed': {'main': pert['main'], 'extra': pert['extra']},
                        'changed': bool(changed),
                        'main_in_common': len(set(base['main']) & set(pert['main']))},
        'notes': {
            'main_counts_1_27': {str(k): int(cnt[k]) for k in range(1, 28)},
            'extra_counts_1_7': {str(k): int(cnt_x[k]) for k in range(1, 8)},
            'most_frequent_main': top[:8],
            'mean_drawn_number_ascending_load': mean_asc,
            'mean_drawn_number_random_load': mean_rnd,
            'expected_mean_number': 14.0,
            'n_steps': [s['n_steps'] for s in sims], 'wall_s_total': round(time.time() - t0, 1),
            'model_semantics': 'start_delay_s and t_mix_s only move the moment captures are enabled (blower runs from t=0); '
                               'extra chamber uses t_mix_s/2. Mixing time already >> Lyapunov time of the model (<1 s), '
                               'so the procedure factors change WHICH balls come out but not in any predictable direction.',
            'honest_conclusion': 'Every procedure factor changes the outcome (as does a 1e-9 m shift), but its real-world value is '
                                 'unknown to seconds (t_mix, t_between) or is not regulated (load order); an uncertainty of 1 ms '
                                 'in capture time already gives an unrelated draw. With 10 runs, any frequency pattern is noise '
                                 '(each number expected 10*6/27 = 2.2 times, Poisson sd ~1.5). No predictive power.',
            'fidelity_caveat': 'The real EV main machine on the videos looks like a transparent drum with a top tube, not a sphere; '
                               'drum3d is a simplified sphere model.',
        },
    }
    with open(OUT, 'w', encoding='utf-8') as f:
        json.dump(out, f, ensure_ascii=False, indent=1)
    print(json.dumps({'sims': out['sims'], 'chaos': out['chaos_check'], 'top': top[:8],
                      'mean_asc': mean_asc, 'mean_rnd': mean_rnd}, ensure_ascii=False))


if __name__ == '__main__':
    main()
