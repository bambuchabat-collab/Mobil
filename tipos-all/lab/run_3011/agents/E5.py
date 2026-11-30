"""E5 — MACHINE LEARNING for Extra výplata (30.11.2026). Pre-registration: agents/E5_prereg.md.
F1 transfer-learned histogram GBDT (pretrain EM+VAN+EM-extra, fine-tune on EV past),
F2 transfer-learned RankNet (pairwise loss), F3 online Hedge over 36 predictors.
Run: python3 -I agents/E5.py   (numpy only, fixed seeds)."""
import sys, os, json, math, random, hashlib, time
import numpy as np
HERE = os.path.dirname(os.path.abspath(__file__))
LAB = os.path.dirname(HERE)
sys.path.insert(0, LAB)
from harness3 import evaluate, load

SEED = 3011
SWITCH = '2024-09-01'      # extra drawn from 1..7 from September 2024
WINS = [1, 2, 3, 5, 8, 13, 21, 34, 55]
HLS = [3, 10, 30]
D = 25
FEAT_NAMES = [f'z{w}' for w in WINS] + ['z_all', 'ewma3', 'ewma10', 'ewma30', 'g1p0', 'g2p0', 'log1p_g1',
              'overdue_ratio', 'rank_all', 'rank21', 'neighbours', 'mirror', 'pos_last', 'streak', 'pair_aff', 'markov']
assert len(FEAT_NAMES) == D

def tiekey(N):
    return np.random.default_rng(SEED).permutation(N) / N * 1e-9

def topk(score, k):
    s = np.asarray(score, float) + tiekey(len(score))
    return np.argsort(-s, kind='stable')[:k]

def rank01(v):
    if len(v) < 2: return np.zeros(len(v))
    u, inv = np.unique(v, return_inverse=True)
    c = np.bincount(inv); cum = np.cumsum(c); st = cum - c
    return ((st + cum - 1) / 2.0)[inv] / (len(v) - 1)

# ------------------------------------------------------------------ sequences
def seq_from(draws, key, N, K, orderkey=None):
    T = len(draws); X = np.zeros((T, N)); orders = []
    for u, d in enumerate(draws):
        v = d[key]; v = v if isinstance(v, list) else [v]
        X[u, np.array(v, int) - 1] = 1
        if orderkey and orderkey in d and isinstance(d[orderkey], list) and len(d[orderkey]) == K:
            orders.append(list(d[orderkey]))
        elif K == 1: orders.append(list(v))
        else: orders.append(None)
    assert (X.sum(1) == K).all()
    return X, orders

def ev_main(past):
    return seq_from(past, 'main', 27, 6, 'order')

def ev_extra(past):
    sub = [d for d in past if d['date'] >= SWITCH]
    X, o = seq_from(sub, 'pb', 7, 1)
    return X, o, [d['date'] for d in sub]

# ------------------------------------------------------------------ features (row s uses only X[:s])
def build_features(X, orders, K):
    T, N = X.shape; p0 = K / N; q = math.sqrt(p0 * (1 - p0))
    F = np.zeros((T + 1, N, D))
    cum = np.zeros((T + 1, N)); cum[1:] = np.cumsum(X, 0)
    lam = {h: 2 ** (-1.0 / h) for h in HLS}; ew = {h: np.full(N, p0) for h in HLS}
    last1 = np.full(N, -1); last2 = np.full(N, -1); streak = np.zeros(N)
    C = np.zeros((N, N)); n0 = np.zeros(N); n01 = np.zeros(N); n1 = np.zeros(N); n11 = np.zeros(N)
    r = (K - 1) / (N - 1)
    for s in range(T + 1):
        f = F[s]
        for wi, W in enumerate(WINS):
            w = min(W, s)
            if w > 0: f[:, wi] = (cum[s] - cum[s - w] - w * p0) / (q * math.sqrt(w))
        if s > 0: f[:, 9] = (cum[s] - s * p0) / (q * math.sqrt(s))
        for hi, h in enumerate(HLS):
            f[:, 10 + hi] = (ew[h] - p0) / (q * math.sqrt((1 - lam[h]) / (1 + lam[h])))
        g1 = np.where(last1 >= 0, s - 1 - last1, s).astype(float)
        g2 = np.where(last2 >= 0, s - 1 - last2, s).astype(float)
        f[:, 13] = g1 * p0; f[:, 14] = g2 * p0; f[:, 15] = np.log1p(g1 * p0)
        f[:, 16] = g1 / (s / (cum[s] + 1) + 1)
        if s > 0:
            f[:, 17] = rank01(cum[s]); f[:, 18] = rank01(cum[s] - cum[s - min(21, s)])
            xl = X[s - 1]
            left = np.r_[0.0, xl[:-1]]; right = np.r_[xl[1:], 0.0]
            cnt = np.full(N, 2.0); cnt[0] -= 1; cnt[-1] -= 1
            f[:, 19] = (left + right) / np.maximum(cnt, 1) - p0
            f[:, 20] = xl[::-1] - p0
            if orders[s - 1] is not None:
                for pi, num in enumerate(orders[s - 1]): f[num - 1, 21] = (pi + 1) / K
            if K > 1:
                J = np.nonzero(xl)[0]; nj = np.maximum(np.diag(C)[J], 1)
                Z = (C[:, J] / nj - r) / np.sqrt(r * (1 - r) / nj)
                tot = Z.sum(1); c = np.full(N, float(len(J)))
                for col, j in enumerate(J): tot[j] -= Z[j, col]; c[j] -= 1
                f[:, 23] = np.where(c > 0, tot / np.maximum(c, 1), 0.0)
            est = np.where(xl == 1, (n11 + 2 * p0) / (n1 + 2), (n01 + 2 * p0) / (n0 + 2))
            f[:, 24] = (est - p0) / q
        else:
            f[:, 17] = 0.5; f[:, 18] = 0.5
        f[:, 22] = np.minimum(streak, 5)
        np.clip(f, -6, 6, out=f)
        if s < T:
            x = X[s]
            for h in HLS: ew[h] = lam[h] * ew[h] + (1 - lam[h]) * x
            last2 = np.where(x == 1, last1, last2); last1 = np.where(x == 1, s, last1)
            streak = np.where(x == 1, streak + 1, 0)
            C += np.outer(x, x)
            if s > 0:
                pv = X[s - 1]; n1 += pv; n11 += pv * x; n0 += 1 - pv; n01 += (1 - pv) * x
    return F

# ------------------------------------------------------------------ histogram GBDT (numpy)
def sigmoid(z): return 1.0 / (1.0 + np.exp(-z))

class GBDT:
    def __init__(self, edges):
        self.edges = edges; self.nb = max(len(e) for e in edges) + 1; self.trees = []
    @staticmethod
    def make_edges(Xr, nbins=32):
        return [np.unique(np.quantile(Xr[:, j], np.linspace(0, 1, nbins + 1)[1:-1])) for j in range(Xr.shape[1])]
    def binize(self, Xr):
        return np.stack([np.searchsorted(self.edges[j], Xr[:, j], side='right') for j in range(Xr.shape[1])], 1).astype(np.int64)
    def _build(self, B, g, h, idx, depth, feats, P):
        G = g[idx].sum(); H = h[idx].sum(); leaf = -G / (H + P['lam'])
        if depth == 0 or H < 2 * P['min_h']: return ('L', leaf)
        nf = len(feats); nb = self.nb
        Bi = B[np.ix_(idx, feats)] + np.arange(nf) * nb
        Gh = np.bincount(Bi.ravel(), weights=np.repeat(g[idx], nf), minlength=nf * nb).reshape(nf, nb)
        Hh = np.bincount(Bi.ravel(), weights=np.repeat(h[idx], nf), minlength=nf * nb).reshape(nf, nb)
        GL = np.cumsum(Gh, 1)[:, :-1]; HL = np.cumsum(Hh, 1)[:, :-1]; GR = G - GL; HR = H - HL
        lam = P['lam']
        gain = GL ** 2 / (HL + lam) + GR ** 2 / (HR + lam) - G ** 2 / (H + lam)
        gain[(HL < P['min_h']) | (HR < P['min_h'])] = -np.inf
        k = int(np.argmax(gain))
        if not np.isfinite(gain.flat[k]) or gain.flat[k] <= 1e-12: return ('L', leaf)
        fi, b = divmod(k, nb - 1); f = feats[fi]
        m = B[idx, f] <= b
        return ('S', f, b, self._build(B, g, h, idx[m], depth - 1, feats, P), self._build(B, g, h, idx[~m], depth - 1, feats, P))
    @staticmethod
    def _pred(node, B, out, idx):
        if node[0] == 'L': out[idx] += node[1]; return
        m = B[idx, node[1]] <= node[2]
        GBDT._pred(node[3], B, out, idx[m]); GBDT._pred(node[4], B, out, idx[~m])
    def tree_pred(self, tree, B):
        out = np.zeros(len(B)); GBDT._pred(tree, B, out, np.arange(len(B))); return out
    def margin(self, B):
        m = np.zeros(len(B))
        for lr, t in self.trees: m += lr * self.tree_pred(t, B)
        return m
    def fit(self, B, y, base, P, rng, start_margin=None):
        m = base + (self.margin(B) if start_margin is None else start_margin)
        n = len(y); Df = B.shape[1]
        for _ in range(P['n_trees']):
            p = sigmoid(m); g = p - y; h = p * (1 - p)
            rows = np.nonzero(rng.random(n) < P['sub'])[0]
            fm = rng.random(Df) < P['col']
            if not fm.any(): fm[rng.integers(Df)] = True
            t = self._build(B, g, h, rows, P['depth'], np.nonzero(fm)[0], P)
            self.trees.append((P['lr'], t)); m += P['lr'] * self.tree_pred(t, B)
        return self
    def copy(self):
        c = GBDT(self.edges); c.trees = list(self.trees); return c

P_PRE = dict(n_trees=300, lr=0.05, depth=3, lam=10.0, min_h=20.0, sub=0.8, col=0.8)
P_FT = dict(n_trees=25, lr=0.05, depth=2, lam=10.0, min_h=20.0, sub=0.8, col=0.8)

# ------------------------------------------------------------------ RankNet (pairwise logistic loss)
def rn_init():
    r = np.random.default_rng(SEED)
    return {'W1': r.normal(0, 0.1, (16, D)), 'b1': r.normal(0, 0.1, 16), 'w2': r.normal(0, 0.1, 16)}

def rn_score(w, F):  # F (..., D)
    return np.tanh(F @ w['W1'].T + w['b1']) @ w['w2']

def rn_loss_grad(w, groups, l2=1e-4):
    tot = sum(len(Y) for _, Y in groups)
    g = {k: np.zeros_like(v) for k, v in w.items()}; L = 0.0
    for Fg, Y in groups:
        Hh = np.tanh(Fg @ w['W1'].T + w['b1']); S = Hh @ w['w2']
        Dm = S[:, :, None] - S[:, None, :]
        M = Y[:, :, None] * (1 - Y[:, None, :])
        npair = M.sum((1, 2))[:, None, None]
        L += float((M * np.logaddexp(0, -Dm) / npair).sum())
        A = -M * sigmoid(-Dm) / npair
        dS = (A.sum(2) - A.sum(1)) / tot
        g['w2'] += np.einsum('gnh,gn->h', Hh, dS)
        dpre = dS[..., None] * w['w2'] * (1 - Hh ** 2)
        g['W1'] += np.einsum('gnh,gnd->hd', dpre, Fg); g['b1'] += dpre.sum((0, 1))
    L /= tot
    for k in ('W1', 'w2'): L += l2 * float((w[k] ** 2).sum()); g[k] += 2 * l2 * w[k]
    return L, g

def rn_train(w, groups, steps, lr):
    w = {k: v.copy() for k, v in w.items()}
    m = {k: np.zeros_like(v) for k, v in w.items()}; v2 = {k: np.zeros_like(v) for k, v in w.items()}
    b1, b2, eps = 0.9, 0.999, 1e-8; L = None
    for it in range(1, steps + 1):
        L, g = rn_loss_grad(w, groups)
        for k in w:
            m[k] = b1 * m[k] + (1 - b1) * g[k]; v2[k] = b2 * v2[k] + (1 - b2) * g[k] ** 2
            w[k] -= lr * (m[k] / (1 - b1 ** it)) / (np.sqrt(v2[k] / (1 - b2 ** it)) + eps)
    return w, L

# ------------------------------------------------------------------ pretraining data (other games)
def other_games():
    em = json.load(open(os.path.join(LAB, 'data', 'em.json')))
    van = json.load(open(os.path.join(LAB, 'data', 'van415.json')))
    Nem = max(max(d['main']) for d in em); Nex = max(d['extra'] for d in em)
    out = []
    X, o = seq_from(em, 'main', Nem, 7, 'order'); out.append(('EM_main', X, o, 7))
    X, o = seq_from(van, 'main', 22, 11, 'order'); out.append(('VAN_main', X, o, 11))
    X, o = seq_from(em, 'extra', Nex, 1); out.append(('EM_extra', X, o, 1))
    return out, Nem, Nex

def rows_of(F, X, K, lo, hi):
    """rows for draws s in [lo, hi): features F[s] (uses X[:s]) and label X[s]."""
    if hi <= lo: return np.zeros((0, D)), np.zeros(0), np.zeros(0), None
    Fr = F[lo:hi]; Y = X[lo:hi]; N = X.shape[1]; p0 = K / N
    return Fr.reshape(-1, D), Y.reshape(-1), np.full(Y.size, math.log(p0 / (1 - p0))), (Fr, Y)

def pretrain(games, frac=1.0):
    Rx, Ry, Rb, groups = [], [], [], []
    for name, X, o, K in games:
        F = build_features(X, o, K); hi = int(round(len(X) * frac))
        a, b, c, g = rows_of(F, X, K, 10, hi); Rx.append(a); Ry.append(b); Rb.append(c); groups.append(g)
    Rx = np.concatenate(Rx); Ry = np.concatenate(Ry); Rb = np.concatenate(Rb)
    gb = GBDT(GBDT.make_edges(Rx)); B = gb.binize(Rx)
    gb.fit(B, Ry, Rb, P_PRE, np.random.default_rng(SEED))
    rn, L = rn_train(rn_init(), groups, 400, 0.01)
    return gb, rn, L

def transfer_diag(games):
    """Diagnostic only: train on first 75% of each other-game sequence, test on last 25%."""
    gb, rn, _ = pretrain(games, 0.75); res = {}
    for name, X, o, K in games:
        F = build_features(X, o, K); T, N = X.shape; lo = int(round(T * 0.75))
        Fr = F[lo:T]; Y = X[lo:T]; p0 = K / N; base = math.log(p0 / (1 - p0))
        mg = gb.margin(gb.binize(Fr.reshape(-1, D))).reshape(Y.shape) + base
        pr = np.clip(sigmoid(mg), 1e-9, 1 - 1e-9)
        ll = float(-(Y * np.log(pr) + (1 - Y) * np.log(1 - pr)).mean())
        ll0 = float(-(Y * math.log(p0) + (1 - Y) * math.log(1 - p0)).mean())
        hg = [int(Y[u, topk(mg[u], K)].sum()) for u in range(len(Y))]
        sr = rn_score(rn, Fr)
        hr = [int(Y[u, topk(sr[u], K)].sum()) for u in range(len(Y))]
        res[name] = {'test_draws': int(len(Y)), 'gbdt_logloss': ll, 'base_logloss': ll0,
                     'gbdt_mean_hits': float(np.mean(hg)), 'ranknet_mean_hits': float(np.mean(hr)), 'expected_hits': K * K / N}
    return res

# ------------------------------------------------------------------ EV training rows (fine-tuning)
def ev_rows(past):
    Xm, om = ev_main(past); Fm = build_features(Xm, om, 6)
    Xe, oe, de = ev_extra(past); Fe = build_features(Xe, oe, 1)
    return Xm, Fm, Xe, Fe

GB0 = RN0 = None

def F1(past, date):
    Xm, Fm, Xe, Fe = ev_rows(past); t = len(Xm); te = len(Xe)
    a, b, c, _ = rows_of(Fm, Xm, 6, 10, t); a2, b2, c2, _ = rows_of(Fe, Xe, 1, 10, te)
    Rx = np.concatenate([a, a2]); Ry = np.concatenate([b, b2]); Rb = np.concatenate([c, c2])
    gb = GB0.copy()
    if len(Ry):
        B = gb.binize(Rx); gb.fit(B, Ry, Rb, P_FT, np.random.default_rng(SEED + t), start_margin=GB0.margin(B))
    sm = gb.margin(gb.binize(Fm[t])); se = gb.margin(gb.binize(Fe[te]))
    return {'main': sorted(int(i) + 1 for i in topk(sm, 6)), 'extra': int(topk(se, 1)[0]) + 1}

def F2(past, date):
    Xm, Fm, Xe, Fe = ev_rows(past); t = len(Xm); te = len(Xe); groups = []
    if t > 10: groups.append((Fm[10:t], Xm[10:t]))
    if te > 10: groups.append((Fe[10:te], Xe[10:te]))
    w = rn_train(RN0, groups, 30, 0.003)[0] if groups else RN0
    return {'main': sorted(int(i) + 1 for i in topk(rn_score(w, Fm[t]), 6)), 'extra': int(topk(rn_score(w, Fe[te]), 1)[0]) + 1}

# ------------------------------------------------------------------ expert library for Hedge
EXPERTS = ['hot_all', 'hot_52', 'hot_20', 'hot_10', 'hot_5', 'cold_all', 'cold_20', 'cold_10', 'overdue', 'recent',
           'repeat_last', 'not_last_hot', 'repeat_2back', 'mixed_formula', 'mirror_last', 'shift_plus1', 'shift_minus1',
           'markov', 'pair_affinity', 'neighbours', 'ewma_h3', 'ewma_h10', 'ewma_h30', 'overdue_ratio', 'order_weighted',
           'date_numpy', 'date_python', 'date_numerology', 'ctw', 'analog_E1', 'simplex_E2', 'logreg_ev',
           'gbdt_zero', 'ranknet_zero', 'low_ball', 'high_ball']
E = len(EXPERTS); assert E == 36

class CTW:
    """Context-tree weighting, depth Dd, KT estimator, binary; context padded with zeros."""
    def __init__(self, Dd=8):
        self.Dd = Dd; self.nodes = {}; self.ctx = (0,) * Dd
    def _node(self, key):
        return self.nodes.get(key, (0, 0, 0.0, 0.0))   # a, b, logPe, logPw
    def _path_update(self, x, commit):
        c = self.ctx; Dd = self.Dd; child_new = None; res = {}
        for d in range(Dd, -1, -1):
            key = c[:d]; a, b, lpe, lpw = self._node(key)
            lpe2 = lpe + math.log(((b if x else a) + 0.5) / (a + b + 1))
            a2, b2 = (a, b + 1) if x else (a + 1, b)
            if d == Dd: lpw2 = lpe2
            else:
                ch = c[d]; sib = key + (1 - ch,)
                lsib = self._node(sib)[3]
                lch = child_new
                s = lch + lsib
                mx = max(lpe2, s); lpw2 = mx + math.log(0.5 * math.exp(lpe2 - mx) + 0.5 * math.exp(s - mx))
            res[key] = (a2, b2, lpe2, lpw2); child_new = lpw2
        if commit:
            self.nodes.update(res); self.ctx = (int(x),) + c[:-1]
        return child_new
    def p1(self):
        root = self._node(())[3]
        return math.exp(self._path_update(1, False) - root)
    def update(self, x): self._path_update(int(x), True)

def logreg_fit(Xr, y, lam=1.0, iters=15):
    A = np.c_[np.ones(len(Xr)), Xr]; w = np.zeros(A.shape[1]); R = np.eye(A.shape[1]) * lam; R[0, 0] = 0
    for _ in range(iters):
        p = sigmoid(A @ w); g = A.T @ (p - y) + R @ w
        H = (A * (p * (1 - p))[:, None]).T @ A + R + 1e-9 * np.eye(len(w))
        w -= np.linalg.solve(H, g)
    return w

def numerology(date, N):
    y, m, d = (int(z) for z in date.split('-')); sc = np.full(N, -10.0 * N); seen = set()
    for k in range(3 * N):
        v = (d + m * k + (y % 100) * k * k) % N
        if v not in seen: seen.add(v); sc[v] = -k
    return sc

CTW_STATE = {}

def ctw_probs(X, tag):
    """Persistent online CTW learner per sequence tag: probs[s] = P(X[s,i]=1 | X[:s]) computed before X[s] is fed.
    If the given X is not an extension of what was seen, the learner is rebuilt from scratch."""
    st = CTW_STATE.get(tag)
    if st is None or len(st['X']) > len(X) or not np.array_equal(st['X'], X[:len(st['X'])]):
        st = {'X': X[:0].copy(), 'ctw': [CTW(8) for _ in range(X.shape[1])], 'p': []}
        CTW_STATE[tag] = st
    for s in range(len(st['X']), len(X) + 1):
        if len(st['p']) <= s: st['p'].append(np.array([c.p1() for c in st['ctw']]))
        if s < len(X):
            for i, c in enumerate(st['ctw']): c.update(X[s, i])
    st['X'] = X.copy()
    return np.array(st['p'][:len(X) + 1])

S_CACHE = {}

def expert_pass(X, orders, F, K, dates, tag):
    """For every s in 0..T (T=len(X)): scores of all experts for draw s, using only X[:s] (and orders[:s]) and the
    target date dates[s] (len T+1). Rows are cached by (tag, hash of X[:s], dates[s]). Returns S (T+1, E, N)."""
    T, N = X.shape; S = np.zeros((T + 1, E, N))
    idx = np.arange(N, dtype=float)
    zf = lambda v: (v - v.mean()) / (v.std() + 1e-9)
    ow = np.zeros((T + 1, N))
    for s in range(T):
        ow[s + 1] = ow[s]
        if orders[s] is not None:
            for pi, num in enumerate(orders[s]): ow[s + 1, num - 1] += (K - pi) / K
    P_ctw = ctw_probs(X, tag)
    h = hashlib.sha1(tag.encode())
    for s in range(T + 1):
        key = (h.hexdigest(), dates[s])
        if key in S_CACHE: S[s] = S_CACHE[key]
        else:
            cum = X[:s].sum(0); cnt = lambda W: X[max(0, s - W):s].sum(0)
            f = F[s]; e = {}
            e['hot_all'] = cum; e['hot_52'] = cnt(52); e['hot_20'] = cnt(20); e['hot_10'] = cnt(10); e['hot_5'] = cnt(5)
            e['cold_all'] = -cum; e['cold_20'] = -cnt(20); e['cold_10'] = -cnt(10)
            e['overdue'] = f[:, 13]; e['recent'] = -f[:, 13]
            xl = X[s - 1] if s >= 1 else np.zeros(N); x2 = X[s - 2] if s >= 2 else np.zeros(N)
            e['repeat_last'] = xl + 0.01 * zf(cum); e['not_last_hot'] = -xl + 0.01 * zf(cum)
            e['repeat_2back'] = x2 + 0.01 * zf(cum)
            e['mixed_formula'] = 0.5 * zf(cum) + 0.35 * zf(cnt(52)) + 0.15 * zf(cnt(20))
            e['mirror_last'] = xl[::-1].copy(); e['shift_plus1'] = np.roll(xl, 1); e['shift_minus1'] = np.roll(xl, -1)
            e['markov'] = f[:, 24]; e['pair_affinity'] = f[:, 23]; e['neighbours'] = f[:, 19]
            e['ewma_h3'] = f[:, 10]; e['ewma_h10'] = f[:, 11]; e['ewma_h30'] = f[:, 12]; e['overdue_ratio'] = f[:, 16]
            e['order_weighted'] = ow[s].copy()
            seed = int(dates[s].replace('-', ''))
            e['date_numpy'] = np.random.default_rng(seed).random(N)
            rr = random.Random(seed); e['date_python'] = np.array([rr.random() for _ in range(N)])
            e['date_numerology'] = numerology(dates[s], N)
            e['ctw'] = P_ctw[s]
            a1 = np.zeros(N)
            if s >= 2:
                sim = X[:s - 1] @ xl; us = np.lexsort((-np.arange(s - 1), -sim))[:3]
                a1 = X[us + 1].mean(0)
            e['analog_E1'] = a1
            a2 = np.zeros(N)
            if s >= 3:
                stt = np.r_[xl, x2]; cand = np.arange(2, s)
                Sc = np.c_[X[cand - 1], X[cand - 2]]; dist = np.abs(Sc - stt).sum(1)
                us = cand[np.lexsort((-cand, dist))[:3]]; a2 = X[us].mean(0)
            e['simplex_E2'] = a2
            wlr = logreg_fit(F[10:s].reshape(-1, D), X[10:s].reshape(-1)) if s - 10 >= 20 else None
            e['logreg_ev'] = np.zeros(N) if wlr is None else np.c_[np.ones(N), f] @ wlr
            e['gbdt_zero'] = GB0.margin(GB0.binize(f)); e['ranknet_zero'] = rn_score(RN0, f)
            e['low_ball'] = -idx; e['high_ball'] = idx.copy()
            for j, name in enumerate(EXPERTS): S[s, j] = e[name]
            S_CACHE[key] = S[s].copy()
        if s < T: h.update(X[s].astype(np.int8).tobytes())
    return S

def hedge(S, X, K, eta, r0=5):
    """Hedge weighted vote. Rounds s = r0..T-1 (loss 1 - hits/K); returns vote scores for draw T, weights, cum. losses."""
    T, N = X.shape; L = np.zeros(E); tk = tiekey(N)
    if T > r0:
        tick = np.argsort(-(S[r0:T] + tk), axis=-1, kind='stable')[:, :, :K]          # (R, E, K)
        hits = np.take_along_axis(np.broadcast_to(X[r0:T, None, :], (T - r0, E, N)), tick, axis=2).sum(2)
        L = (1 - hits / K).sum(0)
    lw = -eta * L; w = np.exp(lw - lw.max()); w /= w.sum()
    vote = np.zeros(N)
    for j in range(E): vote[topk(S[T, j], K)] += w[j]
    return vote, w, L

ETA_M = math.sqrt(8 * math.log(E) / 167); ETA_X = math.sqrt(8 * math.log(E) / 150)
LAST_W = {}

def F3(past, date):
    Xm, om = ev_main(past); Fm = build_features(Xm, om, 6)
    dm = [d['date'] for d in past] + [date]
    Sm = expert_pass(Xm, om, Fm, 6, dm, 'main')
    vm, wm, Lm = hedge(Sm, Xm, 6, ETA_M)
    Xe, oe, de = ev_extra(past); Fe = build_features(Xe, oe, 1)
    Se = expert_pass(Xe, oe, Fe, 1, de + [date], 'extra')
    ve, we, Le = hedge(Se, Xe, 1, ETA_X)
    LAST_W['main'] = wm; LAST_W['extra'] = we; LAST_W['Lm'] = Lm; LAST_W['Le'] = Le
    return {'main': sorted(int(i) + 1 for i in topk(vm, 6)), 'extra': int(topk(ve, 1)[0]) + 1}

# ------------------------------------------------------------------ checks and main
def leak_check():
    d = load(); X, o = ev_main(d); Ff = build_features(X, o, 6); ok = True
    for s in (5, 31, 77, 140, 171):
        Fp = build_features(X[:s], o[:s], 6); ok &= bool(np.allclose(Fp, Ff[:s + 1]))
    return ok

def tolist(o):
    if isinstance(o, dict): return {k: tolist(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)): return [tolist(v) for v in o]
    if isinstance(o, np.generic): return o.item()
    if isinstance(o, np.ndarray): return tolist(o.tolist())
    return o

DEFS = {
 'F1': 'TL-GBDT: histogram gradient-boosted trees (logistic, base margin logit(K/N), 300 trees, depth 3, lr .05, '
       'lambda 10, min hess 20, sub .8/.8, 32 bins) pretrained on 25 game-agnostic lag features (z-counts W=1..55/all, '
       'EWMA 3/10/30, gaps, overdue ratio, ranks, neighbours, mirror, order position, streak, pair affinity, Markov) of '
       'EM main+VAN main+EM extra; per EV draw t fine-tuned with +25 depth-2 trees on EV past rows (main s in [10,t-1] '
       'and extra history since 2024-09-01); main = top-6 margin, extra = argmax margin over 1..7.',
 'F2': 'TL-RankNet: score = w2.tanh(W1 x + b1) (16 hidden) on the same 25 features, pairwise logistic loss '
       '(drawn above not drawn, mean over pairs per draw, L2 1e-4), pretrained 400 Adam steps lr .01 on EM+VAN+EM extra, '
       'fine-tuned per t 30 Adam steps lr .003 on EV past (main+extra); main = top-6, extra = argmax.',
 'F3': 'Online Hedge (eta = sqrt(8 ln 36 / 167); extra eta = sqrt(8 ln 36 / 150)) over 36 experts (hot/cold windows, '
       'overdue, repeat, mixed 0.5/0.35/0.15 formula, mirror, shifts, Markov, pairs, neighbours, EWMA, order-weighted, '
       'date RNG numpy/python, numerology, CTW D=8, analog, simplex E=2, EV logistic regression, zero-shot GBDT and RankNet, '
       'low/high), loss 1-hits/6 from draw 5; main = top-6 of weight-voted tickets, extra = same on extra history.',
}

def main():
    global GB0, RN0
    t0 = time.time()
    games, Nem, Nex = other_games()
    diag = transfer_diag(games)
    print('transfer diagnostic', json.dumps(diag), round(time.time() - t0, 1), flush=True)
    GB0, RN0, Lrn = pretrain(games, 1.0)
    print('pretrained', len(GB0.trees), 'trees; ranknet loss', round(Lrn, 5), round(time.time() - t0, 1), flush=True)
    lk = leak_check(); print('leak check (prefix features == full features):', lk, flush=True)
    res = []
    for name, fn in (('F1', F1), ('F2', F2), ('F3', F3)):
        r = evaluate(fn, 'E5_' + name); r['definition'] = DEFS[name]; res.append(r)
        print(name, json.dumps(tolist(r))[:400], round(time.time() - t0, 1), flush=True)
    d = load()
    pred = F1(d, '2026-11-30'); p2 = F2(d, '2026-11-30'); p3 = F3(d, '2026-11-30')
    hw = {'main_weights': {n: float(w) for n, w in zip(EXPERTS, LAST_W['main'])},
          'extra_weights': {n: float(w) for n, w in zip(EXPERTS, LAST_W['extra'])},
          'main_cum_loss': {n: float(w) for n, w in zip(EXPERTS, LAST_W['Lm'])}}
    out = {'id': 'E5', 'science': 'MACHINE LEARNING (transfer learning, numpy GBDT, pairwise learning-to-rank, online Hedge)',
           'formulas': res,
           'prediction_30_11': {'main': pred['main'], 'extra': pred['extra'], 'formula': 'F1'},
           'other_predictions_30_11': {'F2': p2, 'F3': p3},
           'diagnostics': {'transfer_holdout_25pct': diag, 'leak_check_prefix_features': lk,
                           'em_N': Nem, 'em_extra_N': Nex, 'ranknet_pretrain_loss': Lrn,
                           'gbdt_pretrain_trees': len(GB0.trees), 'hedge_final': hw, 'runtime_s': time.time() - t0}}
    json.dump(tolist(out), open(os.path.join(HERE, 'E5.json'), 'w'), ensure_ascii=False, indent=1)
    print('prediction F1', pred, 'F2', p2, 'F3', p3)

if __name__ == '__main__':
    main()
