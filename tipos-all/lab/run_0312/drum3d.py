"""Simplified 3D physics model of an electro-pneumatic (air-mix) lottery machine for Extra výplata.
27 balls in a spherical chamber, air jet from the bottom, soft-sphere collisions, suction capture at the top.
A separate chamber with 7 balls gives the extra number. Every physical factor is a parameter.

simulate(params, seed) -> {'main': [6 numbers in draw order], 'extra': int, 'n_steps': int}
All parameters (defaults = nominal machine):
  R_drum 0.30 m, r_ball 0.025 m, mass_g 3.6 (array or float), mass_tol_g 0, ink_g_per_digit 0,
  diam_tol_mm 0, cd 0.47, cd_tol 0, restitution 0.80, mu_wall 0.1,
  T_room_C 22, p_hPa 1013, RH 45 (-> air density rho), air_speed 12.0 m/s, turbulence 0.35 (fraction),
  jet_radius 0.12 m, vib_amp_m 0, vib_freq_hz 0, charge_nC 0, wear_restitution_drop 0,
  t_mix_s 10, t_between_s 2, load_order 'ascending'|'random', start_delay_s 0, coriolis True, lat_deg 48.15,
  dt 1e-3, perturb_m 0 (tiny initial-position perturbation for chaos tests)
"""
import numpy as np

def air_density(T_C, p_hPa, RH):
    T = T_C + 273.15
    es = 6.1078 * 10 ** (7.5 * T_C / (T_C + 237.3))          # hPa, Tetens
    pv = RH / 100 * es; pd = p_hPa - pv
    return (pd * 100) / (287.058 * T) + (pv * 100) / (461.495 * T)

def _chamber(n, p, rng, extra=False):
    R = p.get('R_drum', 0.30) * (0.6 if extra else 1.0); r0 = p.get('r_ball', 0.025)
    rr = r0 + rng.normal(0, p.get('diam_tol_mm', 0) / 2000, n)
    base_m = p.get('mass_g', 3.6)
    m = (np.full(n, base_m, float) if np.isscalar(base_m) else np.array(base_m, float)[:n].copy())
    m = m + rng.normal(0, p.get('mass_tol_g', 0), n)
    digits = np.array([len(str(i + 1)) for i in range(n)])
    m = (m + p.get('ink_g_per_digit', 0) * digits) / 1000.0              # kg
    cd = p.get('cd', 0.47) * (1 + rng.normal(0, p.get('cd_tol', 0), n))
    rho = air_density(p.get('T_room_C', 22), p.get('p_hPa', 1013), p.get('RH', 45))
    e = np.clip(p.get('restitution', 0.80) - p.get('wear_restitution_drop', 0) - 0.002 * (p.get('T_room_C', 22) - 22), 0.3, 0.97)
    k = 400.0; mstar = m.mean() / 2
    gamma = -2 * np.log(e) * np.sqrt(k * mstar) / np.sqrt(np.pi ** 2 + np.log(e) ** 2)   # dashpot from restitution
    # loading: balls stacked at the bottom in ascending order (or random)
    order = np.arange(n) if p.get('load_order', 'ascending') == 'ascending' else rng.permutation(n)
    pos = np.zeros((n, 3)); per_layer = 9 if not extra else 7
    for j, b in enumerate(order):
        layer, idx = divmod(j, per_layer); ang = 2 * np.pi * idx / per_layer
        rad = 0.10 * (0.6 if extra else 1.0)
        pos[b] = [rad * np.cos(ang), rad * np.sin(ang), -R + r0 + 2.1 * r0 * layer]
    pos += rng.normal(0, 1e-4, pos.shape) + p.get('perturb_m', 0) * rng.normal(0, 1, pos.shape)
    return dict(R=R, rr=rr, m=m, cd=cd, rho=rho, k=k, gamma=gamma, pos=pos, vel=np.zeros((n, 3)))

def _run(ch, p, rng, n_draw, extra=False):
    R, rr, m, cd, rho, k, gamma = ch['R'], ch['rr'], ch['m'], ch['cd'], ch['rho'], ch['k'], ch['gamma']
    pos, vel = ch['pos'], ch['vel']; n = len(m)
    dt = p.get('dt', 1e-3); g = np.array([0, 0, -9.81])
    A = np.pi * rr ** 2; U = p.get('air_speed', 12.0) * (1.25 / rho) ** 0.5   # fan delivers ~constant pressure
    turb = p.get('turbulence', 0.35); jet_r = p.get('jet_radius', 0.12) * (0.6 if extra else 1.0)
    vib_a, vib_f = p.get('vib_amp_m', 0), p.get('vib_freq_hz', 0)
    q = p.get('charge_nC', 0) * 1e-9; ke = 8.99e9
    lat = np.radians(p.get('lat_deg', 48.15)); Om = 7.292e-5 * np.array([0, np.cos(lat), np.sin(lat)]) if p.get('coriolis', True) else np.zeros(3)
    ou = np.zeros(3); tau = 0.05
    alive = np.ones(n, bool); drawn = []
    t_next = p.get('start_delay_s', 0) + p.get('t_mix_s', 10) * (0.5 if extra else 1.0); t = 0.0; steps = 0
    t_end = t_next + n_draw * p.get('t_between_s', 2) + 30
    while len(drawn) < n_draw and t < t_end:
        idx = np.where(alive)[0]; P = pos[idx]; V = vel[idx]
        F = m[idx, None] * g
        # air: jet column near axis, velocity decays with height; turbulent OU component
        ou += (-ou / tau) * dt + np.sqrt(2 * dt / tau) * rng.normal(0, 1, 3)
        rxy = np.hypot(P[:, 0], P[:, 1]); prof = np.exp(-(rxy / jet_r) ** 2) * np.clip(1 - 0.6 * (P[:, 2] + R) / (2 * R), 0.2, 1)
        vair = np.zeros_like(P); vair[:, 2] = U * prof
        vair += turb * U * (ou[None, :] * 0.5 + rng.normal(0, 0.5, P.shape)) * prof[:, None]
        rel = vair - V; sp = np.linalg.norm(rel, axis=1)[:, None]
        F += 0.5 * rho * cd[idx, None] * A[idx, None] * sp * rel
        # frame vibration (seismic / building) as inertial force
        if vib_a:
            F += -m[idx, None] * np.array([0, 0, -vib_a * (2 * np.pi * vib_f) ** 2 * np.sin(2 * np.pi * vib_f * t)])
        # Coriolis
        F += -2 * m[idx, None] * np.cross(Om[None, :], V)
        # ball-ball soft contacts
        d = P[:, None, :] - P[None, :, :]; dist = np.linalg.norm(d, axis=2) + np.eye(len(idx))
        over = (rr[idx, None] + rr[None, idx]) - dist
        mask = over > 0
        if mask.any():
            nvec = d / dist[:, :, None]
            vn = np.einsum('ijk,ijk->ij', V[:, None, :] - V[None, :, :], nvec)
            fn = np.where(mask, k * over - gamma * vn, 0.0); fn = np.maximum(fn, 0)
            F += (fn[:, :, None] * nvec).sum(1)
        if q:
            inv3 = 1 / dist ** 3; np.fill_diagonal(inv3, 0)
            F += ke * q * q * (d * inv3[:, :, None]).sum(1)
        # wall
        rad = np.linalg.norm(P, axis=1); ow = rad + rr[idx] - R
        wm = ow > 0
        if wm.any():
            nw = P[wm] / rad[wm, None]; vnw = (V[wm] * nw).sum(1)
            fw = np.maximum(k * ow[wm] + gamma * np.maximum(vnw, 0) * 1.0, 0)
            F[wm] -= fw[:, None] * nw
            vt = V[wm] - vnw[:, None] * nw
            F[wm] -= p.get('mu_wall', 0.1) * fw[:, None] * vt / (np.linalg.norm(vt, axis=1)[:, None] + 1e-6)
        vel[idx] = V + F / m[idx, None] * dt; pos[idx] = P + vel[idx] * dt
        t += dt; steps += 1
        if t >= t_next:   # capture: first ball inside the suction cone at the top pole
            P = pos[idx]; top = (P[:, 2] > R - 3 * rr[idx]) & (np.hypot(P[:, 0], P[:, 1]) < 0.08 * (0.6 if extra else 1))
            if top.any():
                b = idx[np.where(top)[0][np.argmax(P[top, 2])]]
                alive[b] = False; drawn.append(int(b) + 1); t_next = t + p.get('t_between_s', 2)
    while len(drawn) < n_draw:            # fallback: highest ball (machine operator assists)
        idx = np.where(alive)[0]; b = idx[np.argmax(pos[idx, 2])]; alive[b] = False; drawn.append(int(b) + 1)
    return drawn, steps

def simulate(params=None, seed=0):
    p = dict(params or {}); rng = np.random.default_rng(seed)
    main, s1 = _run(_chamber(27, p, rng), p, rng, 6)
    pe = dict(p); pe['mass_g'] = p.get('mass_g_extra', 3.6) if np.isscalar(p.get('mass_g', 3.6)) else 3.6
    extra, s2 = _run(_chamber(7, pe, rng, extra=True), pe, rng, 1, extra=True)
    return {'main': main, 'extra': extra[0], 'n_steps': s1 + s2}
