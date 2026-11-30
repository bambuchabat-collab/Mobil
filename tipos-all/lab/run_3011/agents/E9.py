"""E9 — CHRONOBIOLOGY / CALENDAR + DATE-SEEDED GENERATORS (Extra výplata). See E9_prereg.md.
Run: python3 -I /home/user/Mobil/tipos-all/lab/run_3011/agents/E9.py
F1: frozen best non-Python date-seeded / stream PRNG (selected on draws 0..29 only).
F2: frozen best draw-index arithmetic (selected on draws 0..29 only).
F3: weekday-conditional (Monday vs Thursday) frequency, K = 10, no tuning.
"""
import sys, json, math, datetime, os
from functools import lru_cache
sys.path.insert(0, '/home/user/Mobil/tipos-all/lab/run_3011')
from harness3 import evaluate, load
import numpy as np

M32 = (1 << 32) - 1
M64 = (1 << 64) - 1
P31 = 2147483647
DRAWS = load()
SEL = range(0, 30)          # selection window: draws 0..29 only
TARGET_DATE = '2026-11-30'


def i32(x):
    x &= M32
    return x - (1 << 32) if x >= (1 << 31) else x


def ctrunc_div(a, b):       # C integer division (truncate toward zero)
    q = abs(a) // abs(b)
    return q if (a >= 0) == (b >= 0) else -q


# ---------------------------------------------------------------- generators
class GLIBC:                # glibc srand/rand TYPE_3
    RMAX1 = 1 << 31
    def __init__(self, seed):
        seed &= M32
        if seed == 0: seed = 1
        r = [0] * 34
        r[0] = i32(seed)
        word = r[0]
        for i in range(1, 31):
            hi = ctrunc_div(word, 127773); lo = word - hi * 127773
            word = 16807 * lo - 2836 * hi
            if word < 0: word += P31
            r[i] = word
        for i in range(31, 34): r[i] = r[i - 31]
        self.r = [x & M32 for x in r]
        for _ in range(310): self._step()
    def _step(self):
        r = self.r
        v = (r[-31] + r[-3]) & M32
        r.append(v)
        if len(r) > 64: del r[:len(r) - 34]
        return v >> 1
    def raw(self): return self._step()


class MSVC:
    RMAX1 = 32768
    def __init__(self, seed): self.x = seed & M32
    def raw(self):
        self.x = (self.x * 214013 + 2531011) & M32
        return (self.x >> 16) & 0x7FFF


class ANSIC:
    RMAX1 = 32768
    def __init__(self, seed): self.x = seed & M32
    def raw(self):
        self.x = (self.x * 1103515245 + 12345) & M32
        return (self.x >> 16) & 0x7FFF


class MINSTD0:
    RMAX1 = P31             # outputs 1..2^31-2
    A = 16807
    def __init__(self, seed):
        self.x = seed % P31
        if self.x == 0: self.x = 1
    def raw(self):
        self.x = (self.x * self.A) % P31
        return self.x


class MINSTD(MINSTD0):
    A = 48271


class MT32:
    RMAX1 = 1 << 32
    def __init__(self, seed):
        mt = [0] * 624
        mt[0] = seed & M32
        for i in range(1, 624):
            mt[i] = (1812433253 * (mt[i - 1] ^ (mt[i - 1] >> 30)) + i) & M32
        self.mt = mt; self.i = 624
    def _twist(self):
        mt = self.mt
        for k in range(624):
            y = (mt[k] & 0x80000000) | (mt[(k + 1) % 624] & 0x7FFFFFFF)
            mt[k] = mt[(k + 397) % 624] ^ (y >> 1) ^ (0x9908B0DF if y & 1 else 0)
        self.i = 0
    def raw(self):
        if self.i >= 624: self._twist()
        y = self.mt[self.i]; self.i += 1
        y ^= y >> 11; y ^= (y << 7) & 0x9D2C5680; y ^= (y << 15) & 0xEFC60000; y ^= y >> 18
        return y & M32


class JAVA:                 # java.util.Random
    MUL = 0x5DEECE66D; MASK = (1 << 48) - 1
    def __init__(self, seed): self.s = (seed ^ self.MUL) & self.MASK
    def next(self, bits):
        self.s = (self.s * self.MUL + 0xB) & self.MASK
        return i32(self.s >> (48 - bits))
    def nat0(self, bound):  # nextInt(bound) in 0..bound-1
        r = self.next(31); m = bound - 1
        if (bound & m) == 0:
            return (bound * r) >> 31
        u = r
        while True:
            r = u % bound
            if i32(u - r + m) < 0:
                u = self.next(31); continue
            return r


class DOTNET:               # System.Random(int seed), legacy Knuth subtractive
    MBIG = 2147483647; MSEED = 161803398
    def __init__(self, seed):
        seed = i32(seed)
        sub = 2147483647 if seed == -2147483648 else abs(seed)
        sa = [0] * 56
        mj = self.MSEED - sub
        sa[55] = mj; mk = 1
        for i in range(1, 55):
            ii = (21 * i) % 55
            sa[ii] = mk
            mk = i32(mj - mk)
            if mk < 0: mk += self.MBIG
            mj = sa[ii]
        for _ in range(1, 5):
            for i in range(1, 56):
                sa[i] = i32(sa[i] - sa[1 + (i + 30) % 55])
                if sa[i] < 0: sa[i] += self.MBIG
        self.sa = sa; self.inext = 0; self.inextp = 21
    def internal(self):
        self.inext += 1
        if self.inext >= 56: self.inext = 1
        self.inextp += 1
        if self.inextp >= 56: self.inextp = 1
        v = self.sa[self.inext] - self.sa[self.inextp]
        if v == self.MBIG: v -= 1
        if v < 0: v += self.MBIG
        self.sa[self.inext] = v
        return v
    def nat0(self, bound):  # Next(bound) == Next(1,bound+1)-1
        return int(self.internal() * (1.0 / self.MBIG) * bound)


def fmix64(h):
    h &= M64
    h ^= h >> 33; h = (h * 0xFF51AFD7ED558CCD) & M64
    h ^= h >> 33; h = (h * 0xC4CEB9FE1A85EC53) & M64
    h ^= h >> 33
    return h


class XS128P:               # V8-like xorshift128+
    def __init__(self, seed):
        self.s0 = fmix64(seed & M64); self.s1 = fmix64((~self.s0) & M64)
    def nat0(self, bound):
        s1 = self.s0; s0 = self.s1
        self.s0 = s0
        s1 ^= (s1 << 23) & M64; s1 ^= s1 >> 17; s1 ^= s0; s1 ^= s0 >> 26
        self.s1 = s1 & M64
        r = (self.s0 >> 12) / float(1 << 52)
        return int(math.floor(r * bound))


class DELPHI:
    def __init__(self, seed): self.x = seed & M32
    def nat0(self, bound):
        self.x = (self.x * 134775813 + 1) & M32
        return (self.x * bound) >> 32


RAW = [('GLIBC', GLIBC), ('MSVC', MSVC), ('ANSIC', ANSIC), ('MINSTD0', MINSTD0), ('MINSTD', MINSTD), ('MT32', MT32)]
NAT = [('JAVA', JAVA), ('DOTNET', DOTNET), ('XS128P', XS128P), ('DELPHI', DELPHI)]


def make_bounded0(gen, kind):
    """return b0(m) -> 0..m-1"""
    if kind == 'MOD':
        return lambda m: gen.raw() % m
    if kind == 'SCALE':
        R = gen.RMAX1
        return lambda m: (gen.raw() * m) // R
    return gen.nat0


def draw_block(b0, proc):
    if proc == 'REJ':
        s = []
        while len(s) < 6:
            v = b0(27) + 1
            if v not in s: s.append(v)
        return s, b0(7) + 1
    a = list(range(1, 28))
    for i in range(27, 1, -1):
        j = b0(i)
        a[i - 1], a[j] = a[j], a[i - 1]
    return a[:6], b0(7) + 1


# ---------------------------------------------------------------- seeds
def parse(ds): return datetime.date.fromisoformat(ds)


def last_sunday(y, m):
    d = datetime.date(y, m + 1, 1) - datetime.timedelta(days=1) if m < 12 else datetime.date(y, 12, 31)
    return d - datetime.timedelta(days=(d.weekday() + 1) % 7)


def ts18(d):
    uday = (d - datetime.date(1970, 1, 1)).days
    t_utc_guess = uday * 86400 + 17 * 3600          # 18:00 CET
    ds = last_sunday(d.year, 3); de = last_sunday(d.year, 10)
    s0 = (ds - datetime.date(1970, 1, 1)).days * 86400 + 3600
    e0 = (de - datetime.date(1970, 1, 1)).days * 86400 + 3600
    dst = s0 <= uday * 86400 + 16 * 3600 < e0
    return uday * 86400 + 18 * 3600 - (7200 if dst else 3600)


def seed_value(fmt, ds, n):
    d = parse(ds); Y, M, D = d.year, d.month, d.day
    uday = (d - datetime.date(1970, 1, 1)).days
    if fmt == 'YMD': return Y * 10000 + M * 100 + D
    if fmt == 'DMY': return D * 1000000 + M * 10000 + Y
    if fmt == 'YMD6': return (Y % 100) * 10000 + M * 100 + D
    if fmt == 'DMY6': return D * 10000 + M * 100 + (Y % 100)
    if fmt == 'YMDH': return (Y * 10000 + M * 100 + D) * 100 + 18
    if fmt == 'UDAY': return uday
    if fmt == 'JDN': return uday + 2440588
    if fmt == 'EXCEL': return uday + 25569
    if fmt == 'TS18': return ts18(d)
    if fmt == 'TS0': return uday * 86400
    if fmt == 'MS18': return ts18(d) * 1000
    if fmt == 'IDX0': return n
    if fmt == 'IDX1': return n + 1
    if fmt == 'YDDD': return Y * 1000 + d.timetuple().tm_yday
    if fmt == 'ISOW':
        iy, iw, iwd = d.isocalendar()
        return iy * 1000 + iw * 10 + iwd
    raise ValueError(fmt)


DATE_SEEDS = ['YMD', 'DMY', 'YMD6', 'DMY6', 'YMDH', 'UDAY', 'JDN', 'EXCEL', 'TS18', 'TS0', 'MS18', 'IDX0', 'IDX1', 'YDDD', 'ISOW']
STREAM_C = [0, 1, 42, 1234, 12345, 2024, 20240325]


def gen_configs():
    cfg = []
    for name, cls in RAW + NAT:
        procs = ([('MOD', 'REJ'), ('MOD', 'SHUF'), ('SCALE', 'REJ'), ('SCALE', 'SHUF')] if (name, cls) in RAW
                 else [('NAT', 'REJ'), ('NAT', 'SHUF')])
        for kind, proc in procs:
            for s in DATE_SEEDS: cfg.append((name, kind, proc, 'date', s))
            for c in STREAM_C: cfg.append((name, kind, proc, 'stream', c))
    return cfg


CLS = dict(RAW + NAT)


@lru_cache(maxsize=None)
def stream_blocks(name, kind, proc, c, upto):
    g = CLS[name](c); b0 = make_bounded0(g, kind)
    return tuple(draw_block(b0, proc) for _ in range(upto + 1))


def gen_predict(cfg, ds, n):
    name, kind, proc, mode, s = cfg
    if mode == 'date':
        g = CLS[name](seed_value(s, ds, n)); b0 = make_bounded0(g, kind)
        return draw_block(b0, proc)
    return stream_blocks(name, kind, proc, s, 180)[n]


# ---------------------------------------------------------------- F2 index arithmetic
def _primes(limit=200000):
    sv = bytearray([1]) * (limit + 1); sv[0] = sv[1] = 0
    for i in range(2, int(limit ** 0.5) + 1):
        if sv[i]: sv[i * i::i] = bytearray(len(sv[i * i::i]))
    return [i for i in range(limit + 1) if sv[i]]


NT = 8000
PR = _primes()[:NT]
def _lin_rec(init, k):
    a = list(init)
    while len(a) < NT: a.append(sum(a[-k:]) % 189)
    return a
FIB = _lin_rec([0, 1], 2); LUC = _lin_rec([2, 1], 2); TRIB = _lin_rec([0, 0, 1], 3)
SEQS = {
    'FIB': lambda j: FIB[j], 'LUC': lambda j: LUC[j], 'TRIB': lambda j: TRIB[j], 'PRIME': lambda j: PR[j],
    'SQ': lambda j: j * j, 'TRI': lambda j: j * (j + 1) // 2, 'CUBE': lambda j: j ** 3, 'POW2': lambda j: pow(2, j, 189),
}
WEYL = {'WEYL_phi': (1 + 5 ** 0.5) / 2, 'WEYL_sqrt2': 2 ** 0.5, 'WEYL_e': math.e, 'WEYL_pi': math.pi}
SEQ_ORDER = ['FIB', 'LUC', 'TRIB', 'PRIME', 'SQ', 'TRI', 'CUBE', 'POW2', 'WEYL_phi', 'WEYL_sqrt2', 'WEYL_e', 'WEYL_pi']


def idx_configs():
    cfg = []
    for a in range(1, 27):
        for c in [1, 2, 4, 5, 7, 8, 10, 11, 13]: cfg.append(('LIN', a, c))
    for S in SEQ_ORDER:
        for mult in [1, 6, 7]:
            for base in ['n', 'n+1']: cfg.append(('SEQ', S, mult, base))
    return cfg


def idx_predict(cfg, n):
    if cfg[0] == 'LIN':
        _, a, c = cfg
        main = [(a * n + c * k) % 27 + 1 for k in range(6)]
        return main, (a * n + c * 6) % 7 + 1
    _, S, mult, base = cfg
    b = n if base == 'n' else n + 1
    j0 = mult * b
    if S in WEYL:
        al = WEYL[S]
        num = lambda j: int(math.floor(27 * ((j * al) % 1.0))) + 1
        ext = lambda j: int(math.floor(7 * ((j * al) % 1.0))) + 1
    else:
        fn = SEQS[S]
        num = lambda j: fn(j) % 27 + 1
        ext = lambda j: fn(j) % 7 + 1
    s = []; j = j0
    while len(s) < 6 and j < j0 + 3000:
        v = num(j)
        if v not in s: s.append(v)
        j += 1
    if len(s) < 6:
        for v in range(1, 28):
            if len(s) < 6 and v not in s: s.append(v)
    return s, ext(j)


# ---------------------------------------------------------------- selection
def hits(pred, t): return len(set(pred) & set(DRAWS[t]['main']))


def select(configs, predictor):
    best = None; table = []
    for idx, cfg in enumerate(configs):
        h = [hits(predictor(cfg, DRAWS[t]['date'], t)[0], t) for t in SEL]
        key = (sum(x >= 4 for x in h), sum(h))
        table.append((cfg, key[0], key[1]))
        if best is None or key > best[1]: best = (cfg, key, idx)
    return best, table


def binom_tail(n, p, k): return sum(math.comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(k, n + 1))


P4 = 3277 / 296010


# ---------------------------------------------------------------- F3
def f3(past, ds):
    w = parse(ds).weekday()
    N = len(past); c = [0] * 28; cw = [0] * 28; Nw = 0
    for d in past:
        same = parse(d['date']).weekday() == w
        Nw += same
        for x in d['main']:
            c[x] += 1; cw[x] += same
    K = 10.0
    sc = {i: (cw[i] + K * (c[i] / N if N else 6 / 27)) / (Nw + K) for i in range(1, 28)}
    main = sorted(range(1, 28), key=lambda i: (-sc[i], -c[i], i))[:6]
    pe = [d for d in past if d['date'] >= '2024-10-01']
    extra = None
    if pe:
        e = [0] * 8; ew = [0] * 8; Mw = 0
        for d in pe:
            same = parse(d['date']).weekday() == w
            Mw += same; e[d['pb']] += 1; ew[d['pb']] += same
        se = {j: (ew[j] + K * e[j] / len(pe)) / (Mw + K) for j in range(1, 8)}
        extra = sorted(range(1, 8), key=lambda j: (-se[j], -e[j], j))[0]
    return {'main': main, 'extra': extra}


# ---------------------------------------------------------------- self-tests of generator implementations
def selftest():
    g = GLIBC(1); assert [g.raw() for _ in range(3)] == [1804289383, 846930886, 1681692777]
    g = MSVC(1); assert [g.raw() for _ in range(2)] == [41, 18467]
    g = ANSIC(1); assert g.raw() == 16838
    g = MINSTD0(1); v = [g.raw() for _ in range(10000)][-1]; assert v == 1043618065
    g = MINSTD(1); v = [g.raw() for _ in range(10000)][-1]; assert v == 399268537
    g = MT32(5489); v = [g.raw() for _ in range(10000)]; assert v[0] == 3499211612 and v[-1] == 4123659995
    g = JAVA(42); assert g.next(32) == -1170105035
    g = JAVA(42); assert g.nat0(10) == 0
    g = DOTNET(1); assert g.internal() == 534011718
    return True


def to_py(o):
    if isinstance(o, dict): return {k: to_py(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [to_py(v) for v in o]
    if isinstance(o, (np.integer,)): return int(o)
    if isinstance(o, (np.floating,)): return float(o)
    return o


def main():
    st = selftest()
    out = {'id': 'E9', 'science': 'CHRONOBIOLOGY / CALENDAR + DATE-SEEDED GENERATORS (C rand, MSVC, minstd, MT32/PHP, Java, .NET, V8 xorshift128+, Delphi; index arithmetic; Monday vs Thursday)',
           'selftest_generators': st}
    # ---- F1 search
    gcfg = gen_configs()
    best1, tab1 = select(gcfg, lambda cfg, ds, t: gen_predict(cfg, ds, t))
    cnt = np.bincount([r[1] for r in tab1], minlength=6).tolist()
    exp = [len(gcfg) * math.comb(30, k) * P4 ** k * (1 - P4) ** (30 - k) for k in range(6)]
    mx = best1[1][0]
    p_single = binom_tail(30, P4, mx)
    search1 = {'n_configs': len(gcfg), 'selected': list(best1[0]), 'selected_ge4_on_0_29': best1[1][0],
               'selected_total_hits_0_29': best1[1][1], 'selected_mean_hits_0_29': best1[1][1] / 30,
               'dist_ge4count_observed': cnt, 'dist_ge4count_expected_binom': [round(x, 2) for x in exp],
               'p_single_config_ge_max': p_single, 'familywise_p_max': 1 - (1 - p_single) ** len(gcfg),
               'mean_total_hits_0_29_all_configs': float(np.mean([r[2] for r in tab1])) / 30,
               'top10': [[list(r[0]), r[1], r[2]] for r in sorted(tab1, key=lambda r: (-r[1], -r[2]))[:10]]}
    cfg1 = best1[0]
    def F1(past, ds):
        m, e = gen_predict(cfg1, ds, len(past)); return {'main': m, 'extra': e}
    # ---- F2 search
    icfg = idx_configs()
    best2, tab2 = select(icfg, lambda cfg, ds, t: idx_predict(cfg, t))
    cnt2 = np.bincount([r[1] for r in tab2], minlength=6).tolist()
    p2s = binom_tail(30, P4, best2[1][0])
    search2 = {'n_configs': len(icfg), 'selected': list(best2[0]), 'selected_ge4_on_0_29': best2[1][0],
               'selected_total_hits_0_29': best2[1][1], 'selected_mean_hits_0_29': best2[1][1] / 30,
               'dist_ge4count_observed': cnt2,
               'dist_ge4count_expected_binom': [round(len(icfg) * math.comb(30, k) * P4 ** k * (1 - P4) ** (30 - k), 2) for k in range(6)],
               'familywise_p_max': 1 - (1 - p2s) ** len(icfg),
               'top10': [[list(r[0]), r[1], r[2]] for r in sorted(tab2, key=lambda r: (-r[1], -r[2]))[:10]]}
    cfg2 = best2[0]
    def F2(past, ds):
        m, e = idx_predict(cfg2, len(past)); return {'main': m, 'extra': e}
    # ---- evaluate
    d1 = ('F1: frozen best PRNG config %s (gen, bounded-kind, procedure, mode, seed) selected on draws 0..29 by '
          '(#draws hits>=4, total hits) among %d configs; main = its 6 numbers, extra = next bounded(7)' % (str(cfg1), len(gcfg)))
    d2 = ('F2: frozen best draw-index arithmetic config %s selected on draws 0..29 among %d (LIN a*n+c*k mod 27; '
          'Fib/Lucas/Trib/primes/k^2/tri/k^3/2^k/Weyl at index mult*base+k); extra = next term mod 7 + 1' % (str(cfg2), len(icfg)))
    d3 = ('F3: weekday-conditional frequency: score_i = (c_i^w + 10*c_i/N)/(N_w + 10), w = weekday of target (Mon/Thu); '
          'top 6 (tie: overall count, then number); extra = same rule on pb over draws >= 2024-10-01')
    r1 = evaluate(F1, 'E9_F1_prng_frozen'); r1['definition'] = d1
    r2 = evaluate(F2, 'E9_F2_index_arith'); r2['definition'] = d2
    r3 = evaluate(f3, 'E9_F3_weekday_freq'); r3['definition'] = d3
    out['formulas'] = [r1, r2, r3]
    out['search_F1'] = search1; out['search_F2'] = search2
    # ---- descriptive family-level check on 30..171 (not formulas)
    fam = {}
    for nm, cfgs, pr in [('prng', gcfg, lambda c, ds, t: gen_predict(c, ds, t)), ('index', icfg, lambda c, ds, t: idx_predict(c, t))]:
        means = []; ge4 = 0; tot = 0
        for c in cfgs:
            h = [hits(pr(c, DRAWS[t]['date'], t)[0], t) for t in range(30, len(DRAWS))]
            means.append(np.mean(h)); ge4 += sum(x >= 4 for x in h); tot += len(h)
        fam[nm] = {'n_configs': len(cfgs), 'mean_of_mean_hits_30_171': float(np.mean(means)),
                   'sd_of_mean_hits': float(np.std(means)), 'max_mean_hits': float(np.max(means)), 'min_mean_hits': float(np.min(means)),
                   'rate_ge4': ge4 / tot, 'expected_rate_ge4': P4, 'expected_mean': 6 * 6 / 27}
    out['family_check_30_171_descriptive'] = fam
    # ---- prediction for 30.11.2026 by F1 on all 172 draws
    p = F1(DRAWS, TARGET_DATE)
    out['prediction_30_11'] = {'main': sorted(int(x) for x in p['main']), 'extra': int(p['extra']), 'formula': 'F1'}
    out['prediction_30_11_F2'] = {k: (sorted(v) if k == 'main' else v) for k, v in F2(DRAWS, TARGET_DATE).items()}
    out['prediction_30_11_F3'] = {k: (sorted(v) if k == 'main' else v) for k, v in f3(DRAWS, TARGET_DATE).items()}
    out = to_py(out)
    json.dump(out, open(os.path.join(os.path.dirname(os.path.abspath(__file__)), 'E9.json'), 'w'), ensure_ascii=False, indent=1)
    print(json.dumps({k: out[k] for k in ['formulas', 'search_F1', 'search_F2', 'family_check_30_171_descriptive', 'prediction_30_11',
                                          'prediction_30_11_F2', 'prediction_30_11_F3']}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
