#!/usr/bin/env python3
"""E3 — CRYPTANALYSIS / RNG forensics for Extra vyplata (run 3011). See E3_prereg.md.
Run: python3 -I /home/user/Mobil/tipos-all/lab/run_3011/agents/E3.py
F1 date-seeded PRNG family (594 variants, chosen on draws 0-29); F2 adjacent-output cross-stream (extra_{t-1} -> draw t);
F3 continuous xorshift32 stream: exact state-space gap between consecutive draws (GF(2^32) discrete log)."""
import sys, os, json, math, time, random, datetime
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from harness3 import evaluate, load, PMF

M32 = 0xFFFFFFFF
M64 = (1 << 64) - 1
SEED = 3011
D = load()
NB = 27
NK = [27, 26, 25, 24, 23, 22]


def n6(date):
    return 7 if date >= '2024-09-01' else 4


def lehmer(order):
    rem = list(range(1, NB + 1)); u = []
    for b in order:
        i = rem.index(b); u.append(i); rem.pop(i)
    return u


def decode_p1(u):
    rem = list(range(1, NB + 1))
    return [rem.pop(int(x)) for x in u[:6]]


def transcript(d):
    return lehmer(d['order']) + [d['pb'] - 1]


# ----------------------------------------------------------------- generators (32-bit output callables)
class XS32:
    def __init__(s, seed): s.x = (seed & M32) or 2463534242
    def __call__(s):
        x = s.x; x ^= (x << 13) & M32; x ^= x >> 17; x ^= (x << 5) & M32; s.x = x; return x


class XS64:
    def __init__(s, seed): s.x = (seed & M64) or 88172645463325252
    def __call__(s):
        x = s.x; x ^= (x << 13) & M64; x ^= x >> 7; x ^= (x << 17) & M64; s.x = x; return x >> 32


class XS128:
    def __init__(s, seed): s.x, s.y, s.z, s.w = 123456789, 362436069, 521288629, seed & M32
    def __call__(s):
        t = (s.x ^ (s.x << 11)) & M32
        s.x, s.y, s.z = s.y, s.z, s.w
        s.w = (s.w ^ (s.w >> 19) ^ (t ^ (t >> 8))) & M32
        return s.w


def sm64_step(state):
    state = (state + 0x9E3779B97F4A7C15) & M64; z = state
    z = ((z ^ (z >> 30)) * 0xBF58476D1CE4E5B9) & M64
    z = ((z ^ (z >> 27)) * 0x94D049BB133111EB) & M64
    return state, z ^ (z >> 31)


class SM64:
    def __init__(s, seed): s.st = seed & M64
    def __call__(s):
        s.st, z = sm64_step(s.st); return z >> 32


def rotl32(x, k): return ((x << k) | (x >> (32 - k))) & M32


class XOSHIRO128SS:
    def __init__(s, seed):
        st, z1 = sm64_step(seed & M64); st, z2 = sm64_step(st)
        s.s = [z1 & M32, z1 >> 32, z2 & M32, z2 >> 32]
    def __call__(s):
        s0, s1, s2, s3 = s.s
        r = (rotl32((s1 * 5) & M32, 7) * 9) & M32
        t = (s1 << 9) & M32
        s2 ^= s0; s3 ^= s1; s1 ^= s2; s0 ^= s3; s2 ^= t; s3 = rotl32(s3, 11)
        s.s = [s0, s1, s2, s3]; return r


class PCG32:
    MUL = 6364136223846793005
    def __init__(s, seed, seq=54):
        s.state = 0; s.inc = ((seq << 1) | 1) & M64
        s(); s.state = (s.state + (seed & M64)) & M64; s()
    def __call__(s):
        old = s.state; s.state = (old * s.MUL + s.inc) & M64
        xs = (((old >> 18) ^ old) >> 27) & M32; rot = old >> 59
        return ((xs >> rot) | (xs << ((-rot) & 31))) & M32


def mt_init_genrand(seed):
    mt = [0] * 624; mt[0] = seed & M32
    for i in range(1, 624):
        mt[i] = (1812433253 * (mt[i - 1] ^ (mt[i - 1] >> 30)) + i) & M32
    r = random.Random(); r.setstate((3, tuple(mt + [624]), None)); return r


class MTG:  # MT19937 init_genrand (std::mt19937(seed), numpy RandomState(int))
    def __init__(s, seed): s.r = mt_init_genrand(seed)
    def __call__(s): return s.r.getrandbits(32)


class MTA:  # MT19937 init_by_array([seed]) (Python random.seed(int))
    def __init__(s, seed): s.r = random.Random(seed)
    def __call__(s): return s.r.getrandbits(32)


class JavaRandom:
    def __init__(s, seed): s.seed = (seed ^ 0x5DEECE66D) & ((1 << 48) - 1)
    def nxt(s, bits):
        s.seed = (s.seed * 0x5DEECE66D + 0xB) & ((1 << 48) - 1)
        r = s.seed >> (48 - bits)
        if bits == 32 and r >= 1 << 31: r -= 1 << 32
        return r
    def next_int(s, n):
        if n & (n - 1) == 0:
            return (n * s.nxt(31)) >> 31
        while True:
            bits = s.nxt(31); val = bits % n
            if bits - val + (n - 1) < (1 << 31): return val


GENS = [('xorshift32', XS32), ('xorshift64', XS64), ('xorshift128', XS128), ('xoshiro128**', XOSHIRO128SS),
        ('splitmix64', SM64), ('pcg32', PCG32), ('mt19937_genrand', MTG), ('mt19937_by_array', MTA)]


def red_mod(g, n): return g() % n
def red_mul(g, n): return (g() * n) >> 32
def red_mask(g, n):
    m = (1 << (n - 1).bit_length()) - 1
    while True:
        x = g() & m
        if x < n: return x
def red_top(g, n):
    k = n.bit_length()
    while True:
        x = g() >> (32 - k)
        if x < n: return x


REDS = [('mod', red_mod), ('mulhi', red_mul), ('mask_reject', red_mask), ('top_reject', red_top)]
GENRED = [(gn + '/' + rn, (lambda G, R: (lambda seed: (lambda g: (lambda n: R(g, n)))(G(seed))))(G, R))
          for gn, G in GENS for rn, R in REDS]
GENRED.append(('java.util.Random/nextInt', lambda seed: (lambda j: j.next_int)(JavaRandom(seed))))


def _d(date): return datetime.date.fromisoformat(date)
def last_sunday(y, m):
    d = datetime.date(y, m, 31)
    while d.weekday() != 6: d -= datetime.timedelta(days=1)
    return d
def unix_1800_bratislava(date):
    d = _d(date); dst = last_sunday(d.year, 3) <= d < last_sunday(d.year, 10)
    return (d - datetime.date(1970, 1, 1)).days * 86400 + (18 - (2 if dst else 1)) * 3600


ENCS = [('yyyymmdd', lambda s: int(s.replace('-', ''))),
        ('ddmmyyyy', lambda s: int(s[8:10] + s[5:7] + s[0:4])),
        ('yymmdd', lambda s: int(s[2:4] + s[5:7] + s[8:10])),
        ('days1970', lambda s: (_d(s) - datetime.date(1970, 1, 1)).days),
        ('unix1800CET', unix_1800_bratislava),
        ('excel_serial', lambda s: (_d(s) - datetime.date(1899, 12, 30)).days)]


def proc_p1(rnd):
    rem = list(range(1, NB + 1)); return [rem.pop(rnd(len(rem))) for _ in range(6)]
def proc_p5(rnd):
    a = list(range(1, NB + 1)); out = []
    for i in range(NB - 1, NB - 7, -1):
        j = rnd(i + 1); a[i], a[j] = a[j], a[i]; out.append(a[i])
    return out
def proc_p3(rnd):
    out = []
    while len(out) < 6:
        b = rnd(NB) + 1
        if b not in out: out.append(b)
    return out


PROCS = [('P1_pop', proc_p1), ('P5_fisher_yates_back', proc_p5), ('P3_reject_dup', proc_p3)]
VARIANTS = [(gi, ei, pi) for gi in range(len(GENRED)) for ei in range(len(ENCS)) for pi in range(len(PROCS))]


def vname(v):
    gi, ei, pi = VARIANTS[v]; return f'{GENRED[gi][0]}|{ENCS[ei][0]}|{PROCS[pi][0]}'


def variant_draw(v, date):
    gi, ei, pi = VARIANTS[v]
    rnd = GENRED[gi][1](ENCS[ei][1](date))
    order = PROCS[pi][1](rnd)
    extra = rnd(n6(date)) + 1
    return order, extra


def selftest_gens():
    ok = {}
    g = XS32(2463534242); ok['xorshift32'] = g() == 723471715
    ok['xorshift64'] = XS64(88172645463325252)() == 8748534153485358512 >> 32
    g = XS128(88675123); ok['xorshift128'] = g() == 3701687786
    _, z = sm64_step(1234567); ok['splitmix64'] = z == 6457827717110365317
    g = PCG32(42, 54); ok['pcg32'] = [g() for _ in range(3)] == [0xa15c02b7, 0x7b47f409, 0xba1d3330]
    ok['mt19937_genrand'] = MTG(5489)() == 3499211612
    _g = MTG(12345); ok['mt19937_np_match'] = [int(x) for x in np.random.RandomState(12345).randint(0, 2**32, size=3, dtype=np.uint64)] == [_g() for _ in range(3)]
    _j = JavaRandom(42); ok['java_nextInt10'] = [_j.next_int(10) for _ in range(5)] == [0, 3, 8, 4, 0]
    j = JavaRandom(42); ok['java'] = j.nxt(32) == -1170105035
    return ok


# ----------------------------------------------------------------- F1
_F1_CACHE = {}


def f1_select(first30):
    key = tuple(d['date'] for d in first30)
    if key in _F1_CACHE: return _F1_CACHE[key]
    best = None; scores = []
    for v in range(len(VARIANTS)):
        h = e = 0
        for d in first30:
            order, ex = variant_draw(v, d['date'])
            h += len(set(order) & set(d['main'])); e += int(ex == d['pb'])
        scores.append((h, e))
        k = (h, e, -v)
        if best is None or k > best[0]: best = (k, v)
    _F1_CACHE[key] = (best[1], scores)
    return _F1_CACHE[key]


def F1(past, date):
    v, _ = f1_select(past[:30])
    order, ex = variant_draw(v, date)
    return {'main': sorted(order), 'extra': ex if n6(date) == 7 else None}


# ----------------------------------------------------------------- F2
TAU27 = np.random.default_rng(SEED).permutation(27)  # entry = x-1
POS27 = {int(x) + 1: i for i, x in enumerate(TAU27)}
PERM7 = [int(x) + 1 for x in np.random.default_rng(SEED).permutation(7)]


def F2(past, date):
    es = past[-1]['pb']
    c1 = {x: 0 for x in range(1, 28)}; cs = {x: 0 for x in range(1, 28)}; ce = {v: 0 for v in range(1, 8)}
    for j in range(len(past) - 1):
        if past[j]['pb'] != es: continue
        nx = past[j + 1]
        c1[nx['order'][0]] += 1
        for x in nx['main']: cs[x] += 1
        if nx['date'] >= '2024-09-01': ce[nx['pb']] += 1
    main = sorted(range(1, 28), key=lambda x: (-c1[x], -cs[x], POS27[x]))[:6]
    ex = sorted(range(1, 8), key=lambda v: (-ce[v], PERM7.index(v)))[0]
    return {'main': sorted(main), 'extra': ex}


# ----------------------------------------------------------------- xorshift32 algebra
def xs32(x):
    x ^= (x << 13) & M32; x ^= x >> 17; x ^= (x << 5) & M32; return x


def xs32_np(x):
    x = x ^ (x << np.uint32(13)); x = x ^ (x >> np.uint32(17)); return x ^ (x << np.uint32(5))


def xs32_pow_cols(i):
    cols = []
    for b in range(32):
        v = 1 << b
        for _ in range(i): v = xs32(v)
        cols.append(v)
    return cols


TPOW_ROWS = []
for _i in range(7):
    _c = xs32_pow_cols(_i)
    TPOW_ROWS.append([sum(((_c[b] >> j) & 1) << b for b in range(32)) for j in range(32)])


def parity(x): return bin(x).count('1') & 1


def solve_affine(eqs):
    rows = []
    for a, b in eqs:
        for pa, pb, pp in rows:
            if (a >> pp) & 1: a ^= pa; b ^= pb
        if a == 0:
            if b: return None
            continue
        p = a.bit_length() - 1
        rows = [((pa ^ a, pb ^ b, pp) if (pa >> p) & 1 else (pa, pb, pp)) for pa, pb, pp in rows] + [(a, b, p)]
    piv = {pp for _, _, pp in rows}
    xp = 0
    for pa, pb, pp in rows: xp |= pb << pp
    basis = []
    for f in range(32):
        if f in piv: continue
        v = 1 << f
        for pa, pb, pp in rows:
            if (pa >> f) & 1: v |= 1 << pp
        basis.append(v)
    for a, b in eqs: assert parity(a & xp) == b
    return xp, basis


def leak_eqs(u, nn):
    eqs = []
    for i, n in enumerate(nn):
        k = (n & -n).bit_length() - 1  # 2-adic valuation
        for j in range(k):
            eqs.append((TPOW_ROWS[i][j], (u[i] >> j) & 1))
    return eqs


def check_chain(x0, u, nn, mode):
    """x0: uint32 candidates already passing output 0; returns those whose 7 outputs reduce to u."""
    y = x0.copy()
    for i in range(1, 7):
        y = xs32_np(y)
        if mode == 'mod':
            m = (y % np.uint32(nn[i])) == np.uint32(u[i])
        else:
            m = ((y.astype(np.uint64) * np.uint64(nn[i])) >> np.uint64(32)) == np.uint64(u[i])
        x0 = x0[m]; y = y[m]
        if len(x0) == 0: break
    return x0


def xs32_candidates_mod(u, nn):
    sol = solve_affine(leak_eqs(u, nn))
    if sol is None: return []
    xp, B = sol
    k0 = min(len(B), 24)
    table = np.zeros(1, np.uint32)
    for v in B[:k0]: table = np.concatenate([table, table ^ np.uint32(v)])
    rest = B[k0:]; out = []
    for idx in range(1 << len(rest)):
        off = xp
        for b, v in enumerate(rest):
            if (idx >> b) & 1: off ^= v
        c = table ^ np.uint32(off)
        c = c[(c % np.uint32(nn[0])) == np.uint32(u[0])]
        c = c[c != 0]
        out.extend(int(x) for x in check_chain(c, u, nn, 'mod'))
    return sorted(out)


def xs32_candidates_mulhi(u, nn):
    lo = (u[0] * (1 << 32) + nn[0] - 1) // nn[0]; hi = ((u[0] + 1) * (1 << 32) + nn[0] - 1) // nn[0]
    out = []; step = 1 << 24
    for a in range(lo, hi, step):
        c = np.arange(a, min(a + step, hi), dtype=np.uint64).astype(np.uint32)
        c = c[c != 0]
        out.extend(int(x) for x in check_chain(c, u, nn, 'mulhi'))
    return sorted(out)


# GF(2^32) = F2[x]/(f) via Krylov basis of e0 under T
N_CYC = (1 << 32) - 1
PRIMES = [3, 5, 17, 257, 65537]


def gf2_inv_rows(rows):
    n = len(rows); A = [(rows[i], 1 << i) for i in range(n)]
    for col in range(n):
        piv = next(r for r in range(col, n) if (A[r][0] >> col) & 1)
        A[col], A[piv] = A[piv], A[col]
        for r in range(n):
            if r != col and (A[r][0] >> col) & 1:
                A[r] = (A[r][0] ^ A[col][0], A[r][1] ^ A[col][1])
    return [A[i][1] for i in range(n)]


KCOLS = []
_v = 1
for _i in range(32): KCOLS.append(_v); _v = xs32(_v)
T32E0 = _v
KROWS = [sum(((KCOLS[i] >> j) & 1) << i for i in range(32)) for j in range(32)]  # s_j = parity(KROWS[j] & p)
KINV = gf2_inv_rows(KROWS)  # p_i = parity(KINV[i] & s)


def state_to_poly(s): return sum(parity(KINV[i] & s) << i for i in range(32))
def poly_to_state(p):
    s = 0
    for i in range(32):
        if (p >> i) & 1: s ^= KCOLS[i]
    return s


FPOLY = (1 << 32) | state_to_poly(T32E0)


def clmul(a, b):
    r = 0
    while b:
        if b & 1: r ^= a
        a <<= 1; b >>= 1
    return r


def fred(r):
    while r.bit_length() > 32: r ^= FPOLY << (r.bit_length() - 33)
    return r


def fmul(a, b): return fred(clmul(a, b))
def fpow(a, e):
    r = 1
    while e:
        if e & 1: r = fmul(r, a)
        a = fmul(a, a); e >>= 1
    return r


GP = {p: fpow(2, N_CYC // p) for p in PRIMES}
BABY = {}
_m = 256; _t = {}; _g = 1
for _j in range(_m): _t[_g] = _j; _g = fmul(_g, GP[65537])
BABY = _t; GIANT = fpow(fpow(GP[65537], _m), 65537 - 1)  # g^{-m}


def dlog(P):
    res = []
    for p in PRIMES:
        h = fpow(P, N_CYC // p)
        if p < 1000:
            g = 1
            for j in range(p):
                if g == h: res.append(j); break
                g = fmul(g, GP[p])
            else: raise ValueError('dlog fail')
        else:
            y = h
            for i in range(p // _m + 2):
                if y in BABY: res.append((i * _m + BABY[y]) % p); break
                y = fmul(y, GIANT)
            else: raise ValueError('dlog fail')
    x = 0
    for p, r in zip(PRIMES, res):
        Mp = N_CYC // p; x = (x + r * Mp * pow(Mp, -1, p)) % N_CYC
    return x


def pos(s): return dlog(state_to_poly(s))
def advance(s, G): return poly_to_state(fmul(state_to_poly(s), fpow(2, G % N_CYC)))


def window_to_draw(x, nn):
    u = []; y = x
    for i in range(7):
        u.append(y % nn[i]); y = xs32(y)
    return u


# ----------------------------------------------------------------- F3
def build_f3_tables(draws, cache=None):
    S, P = [], []
    for t, d in enumerate(draws):
        nn = NK + [n6(d['date'])]
        c = xs32_candidates_mod(transcript(d), nn)
        S.append(c); P.append([pos(s) for s in c])
    return S, P


def pair_gaps(S, P, j):  # pair (j-1, j): list of (gap, s_prev, s_cur)
    out = []
    for a, pa in zip(S[j - 1], P[j - 1]):
        for b, pb in zip(S[j], P[j]):
            g = (pb - pa) % N_CYC
            if g >= 7: out.append((g, a, b))
    return out


def f3_predict(S, P, t, gaps_by_pair):
    """predict draw t using S[0..t-1] only. gaps_by_pair[j] for j<=t-1."""
    from collections import Counter
    if not S[t - 1]:
        return [int(x) + 1 for x in np.random.default_rng(SEED).permutation(27)[:6]], None, None
    cnt = Counter()
    for j in range(1, t):
        for g, _, _ in gaps_by_pair[j]: cnt[g] += 1
    if cnt:
        top = max(cnt.values()); G = min(g for g, c in cnt.items() if c == top)
    else:
        G = 7
    linked = sorted(b for g, a, b in gaps_by_pair[t - 1] if g == G) if t - 1 >= 1 else []
    s = linked[0] if linked else S[t - 1][0]
    x = advance(s, G)
    u = window_to_draw(x, NK + [7])
    return decode_p1(u), u[6] + 1, G


class F3Model:
    def __init__(s, draws):
        s.S, s.P = build_f3_tables(draws)
        s.gaps = [None] + [pair_gaps(s.S, s.P, j) for j in range(1, len(draws))]
    def __call__(s, past, date):
        t = len(past)
        order, ex, G = f3_predict(s.S, s.P, t, s.gaps)
        return {'main': sorted(order), 'extra': ex}


# ----------------------------------------------------------------- statistics helpers
def chi2(obs, exp):
    obs = np.asarray(obs, float); exp = np.asarray(exp, float); m = exp > 0
    return float(((obs[m] - exp[m]) ** 2 / exp[m]).sum())


def chi2_sf(x, k):  # regularized upper gamma Q(k/2, x/2)
    a = k / 2.0; z = x / 2.0
    if z <= 0: return 1.0
    if z < a + 1:
        s = t = 1.0 / a; n = a
        for _ in range(1000):
            n += 1; t *= z / n; s += t
            if abs(t) < 1e-15 * s: break
        return max(0.0, 1 - s * math.exp(-z + a * math.log(z) - math.lgamma(a)))
    b = z + 1 - a; c = 1e300; d_ = 1 / b; h = d_
    for i in range(1, 1000):
        an = -i * (i - a); b += 2; d_ = an * d_ + b; d_ = 1 / d_ if abs(d_) > 1e-300 else 1e300
        c = b + an / c; c = c if abs(c) > 1e-300 else 1e-300; dl = d_ * c; h *= dl
        if abs(dl - 1) < 1e-15: break
    return h * math.exp(-z + a * math.log(z) - math.lgamma(a))


def binom_two_sided(k, n, p):
    pm = [math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(n + 1)]
    lo = sum(pm[:k + 1]); hi = sum(pm[k:]); return min(1.0, 2 * min(lo, hi))


def perm_p(obs, null, two_sided=False):
    null = np.asarray(null); n = len(null)
    up = (1 + (null >= obs - 1e-12).sum()) / (n + 1)
    if not two_sided: return float(up)
    lo = (1 + (null <= obs + 1e-12).sum()) / (n + 1)
    return float(min(1.0, 2 * min(up, lo)))


def berlekamp_massey(bits):
    n = len(bits); c = [0] * (n + 1); b = [0] * (n + 1); c[0] = b[0] = 1; L = 0; m = -1
    for i in range(n):
        dd = bits[i]
        for j in range(1, L + 1): dd ^= c[j] & bits[i - j]
        if dd:
            t = c[:]
            for j in range(0, n - i + m):
                if b[j]: c[j + i - m] ^= 1
            if 2 * L <= i: L = i + 1 - L; m = i; b = t
    return L


def rueppel_p(L, n):
    def P(l):
        if l == 0: return 2.0 ** -n
        return 2.0 ** (2 * l - n - 1) if l <= n / 2 else 2.0 ** (n - 2 * l)
    lo = sum(P(l) for l in range(0, L + 1)); hi = sum(P(l) for l in range(L, n + 1))
    return float(min(1.0, 2 * min(lo, hi)))


def hits_pvalue(S, n):
    s = np.array([1.0])
    for _ in range(n): s = np.convolve(s, PMF)
    return float(s[S:].sum())


# ----------------------------------------------------------------- diagnostics
def diagnostics(rng):
    out = {}
    U = np.array([lehmer(d['order']) for d in D]); E = np.array([d['pb'] for d in D])
    dates = [d['date'] for d in D]
    era7 = np.array([x >= '2024-10-01' for x in dates]); era4 = np.array([x < '2024-09-01' for x in dates])
    out['D0'] = {'order_is_perm_of_main': all(sorted(d['order']) == d['main'] for d in D),
                 'order_equals_sorted': int(sum(d['order'] == d['main'] for d in D)),
                 'n_era4': int(era4.sum()), 'n_era7': int(era7.sum()), 'n_sep2024': int((~era4 & ~era7).sum()),
                 'max_pb_era4': int(E[era4].max()), 'max_pb_era7': int(E[era7].max())}
    NPERM = 10000
    # D1
    d1 = {}
    for name, mask, k in [('era7', era7, 7), ('era4', era4, 4)]:
        e = E[mask] - 1; n = len(e)
        cu = chi2(np.bincount(e, minlength=k), [n / k] * k)
        def trans_stat(x):
            tab = np.bincount(x[:-1] * k + x[1:], minlength=k * k).reshape(k, k)
            exp = np.outer(tab.sum(1), tab.sum(0)) / tab.sum()
            return chi2(tab.ravel(), exp.ravel())
        def diff_stat(x):
            return chi2(np.bincount((x[1:] - x[:-1]) % k, minlength=k), [(len(x) - 1) / k] * k)
        ts, ds = trans_stat(e), diff_stat(e)
        tn, dn = [], []
        for _ in range(NPERM):
            x = rng.permutation(e); tn.append(trans_stat(x)); dn.append(diff_stat(x))
        rep = int((e[1:] == e[:-1]).sum())
        d1[name] = {'n': n, 'chi2_uniform': cu, 'p_uniform': chi2_sf(cu, k - 1), 'counts': np.bincount(e, minlength=k).tolist(),
                    'chi2_transition': ts, 'p_transition_perm': perm_p(ts, tn),
                    'repeats': rep, 'repeats_expected': (n - 1) / k, 'p_repeats_binom2s': binom_two_sided(rep, n - 1, 1 / k),
                    'chi2_diff': ds, 'p_diff_perm': perm_p(ds, dn)}
    out['D1'] = d1
    # D2 cross-stream
    inmain = int(sum(d['pb'] in d['main'] for d in D))
    d2 = {'e_in_main': inmain, 'expected': len(D) * 6 / 27, 'p_binom2s': binom_two_sided(inmain, len(D), 6 / 27)}
    idx7 = np.where(era7)[0]
    feats_same = [U[idx7, k] % 7 for k in range(6)]
    nxt = idx7[idx7 + 1 < len(D)]
    feats_next = [U[nxt + 1, k] % 7 for k in range(6)]
    def maxchi(e_all):
        vals = []
        e = e_all[idx7] - 1
        for f in feats_same:
            tab = np.bincount(e * 7 + f, minlength=49).reshape(7, 7)
            vals.append(chi2(tab.ravel(), (np.outer(tab.sum(1), tab.sum(0)) / tab.sum()).ravel()))
        e2 = e_all[nxt] - 1
        for f in feats_next:
            tab = np.bincount(e2 * 7 + f, minlength=49).reshape(7, 7)
            vals.append(chi2(tab.ravel(), (np.outer(tab.sum(1), tab.sum(0)) / tab.sum()).ravel()))
        return vals
    obs = maxchi(E); nulls = []
    for _ in range(NPERM):
        Ep = E.copy(); Ep[idx7] = rng.permutation(E[idx7]); nulls.append(max(maxchi(Ep)))
    d2['chi2_tables'] = obs; d2['max_chi2'] = max(obs); d2['argmax'] = int(np.argmax(obs))
    d2['p_max_perm'] = perm_p(max(obs), nulls)
    out['D2'] = d2
    # D3 differentials
    Mm = np.zeros((len(D), 27), bool)
    for t, d in enumerate(D): Mm[t, np.array(d['main']) - 1] = True
    R = np.zeros(len(D), np.int64)
    for k in range(6): R = R * NK[k] + U[:, k]
    nk = np.array(NK)
    def d3stats(perm):
        Up = U[perm]; Mp = Mm[perm]; Rp = R[perm]
        dif = (Up[1:] - Up[:-1]) % nk
        c = 0.0
        for k in range(6): c += chi2(np.bincount(dif[:, k], minlength=NK[k]), [(len(dif)) / NK[k]] * NK[k])
        ov = float((Mp[1:] & Mp[:-1]).sum(1).mean())
        sp = float((Mp[1:] & np.roll(Mp[:-1], 1, axis=1)).sum(1).mean())
        sm = float((Mp[1:] & np.roll(Mp[:-1], -1, axis=1)).sum(1).mean())
        x = (Rp[1:] ^ Rp[:-1]).astype(np.uint64)
        pc = float(np.mean([bin(int(v)).count('1') for v in x]))
        return [c, ov, sp, sm, pc]
    o = d3stats(np.arange(len(D))); nl = np.array([d3stats(rng.permutation(len(D))) for _ in range(NPERM // 5)])
    names = ['chi2_lehmer_diff', 'overlap_prev', 'overlap_prev_plus1', 'overlap_prev_minus1', 'popcount_xor_rank']
    out['D3'] = {nm: {'obs': o[i], 'null_mean': float(nl[:, i].mean()), 'p_perm2s': perm_p(o[i], nl[:, i], True)}
                 for i, nm in enumerate(names)}
    out['D3']['n_perm'] = NPERM // 5
    # D4 leak bits
    bits = []
    for t, d in enumerate(D):
        u = U[t]; bits += [u[1] & 1, (u[3] >> 2) & 1, (u[3] >> 1) & 1, u[3] & 1, u[5] & 1]
        if n6(d['date']) == 4: e = d['pb'] - 1; bits += [(e >> 1) & 1, e & 1]
    bits = [int(b) for b in bits]
    L = berlekamp_massey(bits)
    z = U[:, 3] % 8
    def per_stat(x): return max(float((x[L_:] == x[:-L_]).mean()) for L_ in range(1, 9))
    zs = per_stat(z); zn = [per_stat(rng.permutation(z)) for _ in range(NPERM)]
    rates = [float((z[L_:] == z[:-L_]).mean()) for L_ in range(1, 9)]
    out['D4'] = {'leak_bits_n': len(bits), 'linear_complexity': L, 'p_rueppel2s': rueppel_p(L, len(bits)),
                 'lowbits_u3mod8_eq_rate_lag1_8': rates, 'max_rate': zs, 'p_perm': perm_p(zs, zn)}
    return out


def d5_full(rng):
    tot = []; exact = []
    for v in range(len(VARIANTS)):
        h = ex = 0
        for d in D:
            order, _ = variant_draw(v, d['date'])
            k = len(set(order) & set(d['main'])); h += k; ex += int(k == 6)
        tot.append(h); exact.append(ex)
    b = int(np.argmax(tot)); n = len(D)
    pb = hits_pvalue(tot[b], n)
    # positive control
    vt = int(rng.integers(len(VARIANTS)))
    synth = []
    for d in D[:30]:
        order, ex = variant_draw(vt, d['date'])
        synth.append({'date': d['date'], 'main': sorted(order), 'order': order, 'pb': ex})
    _F1_CACHE.clear(); vs, sc = f1_select(synth); _F1_CACHE.clear()
    return {'n_variants': len(VARIANTS), 'best_variant': vname(b), 'best_total_hits': tot[b], 'best_mean': tot[b] / n,
            'expected_mean': 36 / 27, 'p_best_raw': pb, 'p_best_bonferroni': min(1.0, pb * len(VARIANTS)),
            'max_exact_6of6': int(max(exact)), 'total_exact_6of6': int(sum(exact)),
            'expected_exact_total': len(VARIANTS) * n / math.comb(27, 6),
            'mean_of_variant_means': float(np.mean(tot)) / n,
            'control_true': vname(vt), 'control_selected': vname(vs), 'control_hits': sc[vs][0], 'control_pass': sc[vs][0] == 180}


def f3_control():
    rng = np.random.default_rng(SEED)
    x0 = int(rng.integers(1, 1 << 32)); gap = 1007
    draws = []; x = x0; truth = []
    base = datetime.date(2025, 1, 6)
    for j in range(40):
        u = window_to_draw(x, NK + [7]); order = decode_p1(u)
        draws.append({'date': str(base + datetime.timedelta(days=7 * j)), 'order': order, 'main': sorted(order), 'pb': u[6] + 1})
        truth.append(x); x = advance(x, gap)
    # check advance consistent with iteration
    y = x0
    for _ in range(gap): y = xs32(y)
    adv_ok = y == advance(x0, gap)
    S, P = build_f3_tables(draws)
    contains = all(truth[j] in S[j] for j in range(40))
    gaps = [None] + [pair_gaps(S, P, j) for j in range(1, 40)]
    hits = []; Gs = []
    for t in range(3, 40):
        order, ex, G = f3_predict(S, P, t, gaps); Gs.append(G)
        hits.append(len(set(order) & set(draws[t]['main'])) + (ex == draws[t]['pb']) * 0)
    return {'advance_ok': adv_ok, 'S_contains_truth': contains, 'mean_S': float(np.mean([len(s) for s in S])),
            'G_hat_from_t3': sorted(set(Gs)), 'hits_6of6_rate': float(np.mean([h == 6 for h in hits])),
            'pass': adv_ok and contains and set(Gs) == {gap} and all(h == 6 for h in hits)}


def d6(model, t0=0):
    S, P, gaps = model.S, model.P, model.gaps
    sizes = [len(s) for s in S]
    empty_dates = [D[j]['date'] for j, s in enumerate(S) if not s]
    allg = [(j, g) for j in range(1, len(S)) for g, _, _ in gaps[j]]
    M = len(allg)
    mins = min(g - 7 for _, g in allg) if allg else None
    from collections import defaultdict
    gp = defaultdict(set)
    for j, g in allg: gp[g].add(j)
    rep = sum(1 for g, js in gp.items() if len(js) >= 2)
    p_min = 1 - (1 - (mins + 1) / N_CYC) ** M if allg else None
    small = sum(1 for _, g in allg if g - 7 < (1 << 20))
    return {'mean_S': float(np.mean(sizes)), 'n_empty_S': int(sum(s == 0 for s in sizes)), 'empty_S_dates': empty_dates,
            'note_empty': 'under H1 (this exact xorshift32 transcript) S_j can never be empty: each empty window refutes H1 deterministically',
            'sizes_hist': np.bincount(sizes).tolist(),
            'n_gaps': M, 'min_skipped_outputs': mins, 'p_min_under_H0': p_min,
            'n_gaps_skip_lt_2^20': small, 'expected_lt_2^20': M * (1 << 20) / N_CYC,
            'repeated_gap_values_across_pairs': rep, 'expected_repeats': M * M / (2 * N_CYC)}


def d6b_mulhi():
    S, P = [], []
    for d in D[:30]:
        nn = NK + [n6(d['date'])]
        c = xs32_candidates_mulhi(transcript(d), nn); S.append(c); P.append([pos(s) for s in c])
    class _M: pass
    m = _M(); m.S, m.P = S, P; m.gaps = [None] + [pair_gaps(S, P, j) for j in range(1, 30)]
    return d6(m)


def post_hoc(rng):
    """POST-HOC, descriptive only (not preregistered, not for Holm): breakdown of the two smallest diagnostic p."""
    U = np.array([lehmer(d['order']) for d in D]); out = {}
    per = {}
    for k in range(6):
        def st(perm, k=k):
            x = U[perm, k]; dif = (x[1:] - x[:-1]) % NK[k]
            return chi2(np.bincount(dif, minlength=NK[k]), [len(dif) / NK[k]] * NK[k])
        o = st(np.arange(len(D))); nl = [st(rng.permutation(len(D))) for _ in range(2000)]
        per['k%d_n%d' % (k, NK[k])] = {'obs': o, 'df': NK[k] - 1, 'p_perm2s': perm_p(o, nl, True)}
    out['D3a_per_position'] = per
    e7 = [d['pb'] for d in D if d['date'] >= '2024-10-01']; h = len(e7) // 2
    out['D1_repeats_halves_era7'] = {'first_half': [int(sum(a == b for a, b in zip(e7[1:h], e7[:h - 1]))), h - 1],
                                     'second_half': [int(sum(a == b for a, b in zip(e7[h + 1:], e7[h:-1]))), len(e7) - h - 1],
                                     'expected_rate': 1 / 7,
                                     'prior_test': 'agent_extra B2 (prereg 2026-11-15): discovery 27/83, holdout 15/84 vs 12 expected, p=0.21 - did not replicate'}
    return out


def tonative(o):
    if isinstance(o, dict): return {str(k): tonative(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [tonative(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    if isinstance(o, np.bool_): return bool(o)
    return o


def main():
    t0 = time.time(); rng = np.random.default_rng(SEED)
    res = {'id': 'E3', 'science': 'CRYPTANALYSIS / RNG forensics'}
    res['selftest_generators'] = selftest_gens(); print('selftest', res['selftest_generators'], flush=True)
    # F3 control first (validates the whole xorshift32 / discrete-log pipeline)
    res['F3_control'] = f3_control(); print('F3 control', res['F3_control'], round(time.time() - t0), flush=True)
    # F1
    v1, sc = f1_select(D[:30])
    r1 = evaluate(F1, 'E3_F1_date_seeded_prng_family')
    r1['definition'] = ('Date-seeded PRNG family: 33 generator/reductions (xorshift32/64/128, xoshiro128**, splitmix64, PCG32, '
                        'MT19937 init_genrand & init_by_array x {mod, mulhi, mask-reject, top-bits-reject}; Java Random nextInt) x '
                        '6 date encodings x 3 draw procedures = 594 variants; ordered 6 + extra rand(7)+1 right after; variant '
                        'chosen by max main hits on draws 0-29 (ties: extra hits, lower index). Selected: ' + vname(v1))
    r1['selected_variant'] = vname(v1); r1['selection_hits_0_29'] = sc[v1][0]
    r1['selection_hits_distribution'] = {'max': max(s[0] for s in sc), 'mean': float(np.mean([s[0] for s in sc])), 'expected': 30 * 36 / 27}
    print('F1', r1, round(time.time() - t0), flush=True)
    # F2
    r2 = evaluate(F2, 'E3_F2_adjacent_output_cross_stream')
    r2['definition'] = ('Adjacent-output cross-stream: e*=extra of last draw; over past transitions j->j+1 with pb_j=e*, main = top-6 by '
                        '(count first ball order[0]=x, count x in main_{j+1}, fixed tiebreak rng3011); extra = most frequent pb_{j+1} '
                        '(1..7 era), ties by rng3011 permutation.')
    print('F2', r2, round(time.time() - t0), flush=True)
    # F3
    model = F3Model(D); print('F3 tables built', round(time.time() - t0), flush=True)
    r3 = evaluate(model, 'E3_F3_xorshift32_state_gap')
    r3['definition'] = ('Continuous xorshift32(13,17,5) stream, transcript Lehmer(P1)+extra, x mod n: exact candidate states S_j per draw '
                        '(affine prefilter on leaked low bits + full check); exact gaps between consecutive draws by GF(2^32) discrete log; '
                        'G_hat = most frequent past gap (>=7; ties smallest); predict window T^G_hat s* -> 6 balls + extra.')
    print('F3', r3, round(time.time() - t0), flush=True)
    res['formulas'] = [r1, r2, r3]
    # predictions for 30.11
    p1 = F1(D, '2026-11-30'); p2 = F2(D, '2026-11-30')
    o3, e3, G3 = f3_predict(model.S, model.P, len(D), model.gaps + [None])
    res['prediction_30_11'] = {'main': p1['main'], 'extra': p1['extra'], 'formula': 'F1'}
    res['predictions_other'] = {'F2': p2, 'F3': {'main': sorted(o3), 'extra': e3, 'G_hat': G3}}
    print('pred', res['prediction_30_11'], res['predictions_other'], flush=True)
    # diagnostics
    res['D6_xorshift32_mod'] = d6(model); print('D6', res['D6_xorshift32_mod'], flush=True)
    res['diagnostics'] = diagnostics(rng); print('diag', json.dumps(tonative(res['diagnostics']))[:3000], round(time.time() - t0), flush=True)
    res['D5_F1_full_history'] = d5_full(rng); print('D5', res['D5_F1_full_history'], round(time.time() - t0), flush=True)
    res['D6b_xorshift32_mulhi_first30'] = d6b_mulhi(); print('D6b', res['D6b_xorshift32_mulhi_first30'], round(time.time() - t0), flush=True)
    res['post_hoc_descriptive'] = post_hoc(rng); print('post_hoc', res['post_hoc_descriptive'], flush=True)
    res['runtime_s'] = round(time.time() - t0)
    json.dump(tonative(res), open(os.path.join(HERE, 'E3.json'), 'w'), ensure_ascii=False, indent=1)
    print('done', res['runtime_s'])


if __name__ == '__main__':
    main()
