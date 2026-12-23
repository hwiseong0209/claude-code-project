import sys, warnings, numpy as np, pandas as pd; from multiprocessing import Pool; warnings.filterwarnings("ignore"); SP = sys.argv[1]; FEE = .0008; R_ = "/home/user/quant/data/"; AG = dict(o="first", h="max", l="min", c="last")
TK = "SOXX SMH QQQ SPY IWM DIA XLK NVDA AMD MU SNDK AVGO INTC MRVL TSM ARM ASML LRCX AMAT KLAC QCOM TSLA AAPL MSFT META AMZN GOOGL PLTR NFLX".split()
def load(t):
    import os; f = next(f for f in ("5m", "1m") if os.path.exists(f"{R_}stock_{t}_{f}.parquet")); d = pd.read_parquet(f"{R_}stock_{t}_{f}.parquet"); d.index = d.index.tz_convert("America/New_York"); d = d.rename(columns=dict(open="o", high="h", low="l", close="c"))[list("ohlc")]; hm = d.index.hour * 60 + d.index.minute; return d[(hm >= 570) & (hm < 960)]
def atr(H, L, C): pc = np.r_[C[0], C[:-1]]; return pd.Series(np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))).rolling(14).mean().values
def ex(O, H, L, C, j, P, S, T, tr, mx=80):
    """숏 하나. j = 들어간 봉(시가). tr이면 최근 10봉 고점 위 종가에 나옴"""
    n = len(C); e = min(n - 1, j + mx - 1)
    for b in range(j, e + 1):
        if H[b] >= S: return 1 - max(O[b], S) / P if b > j else 1 - S / P, b
        if T is not None and L[b] <= T: return 1 - (min(O[b], T) if b > j else T) / P, b
        if tr and b > j and C[b] > H[max(j - 10, b - 10):b].max(): return 1 - C[b] / P, b
    return 1 - C[e] / P, e
def events(O, H, L, C, A, mult=4.):
    """숏 기준. 돌려주는 것: (종류, 신호 봉, 손절, 목표, 되돌림, 하락폭/ATR, L0 봉, 닿은 봉)"""
    n = len(C); out = []; last = -1
    for i in range(170, n - 2):
        a = i - 80; k0 = a + int(np.argmin(L[a:i-5])); L0 = L[k0]
        if C[i] >= C[i-1] or L[k0+1:i].min() < L0 or C[i] < L0: continue
        H0 = H[k0-80:k0+1].max(); leg = H0 - L0
        if not leg >= mult * A[k0]: continue
        Hb = H[k0+1:i].max(); rt = (Hb - L0) / leg
        if not .3 <= rt <= .9: continue
        x = np.arange(1, i - k0); s = (L[k0+1:i] - L0) / x; q = int(np.argmin(s)); m = s[q]
        if m <= 0 or q + 1 < 3 or q + 1 > i - k0 - 3 or C[i] >= L0 + m * (i - k0): continue
        if k0 == last: continue
        last = k0; out.append(("이탈", i, Hb, Hb - leg, rt, leg / A[k0], k0, k0 + 1 + q))
        for b in range(i + 1, min(n - 2, i + 41)):
            if H[b] > Hb: break
            if C[b] < L0: out.append(("저점깨짐", b, H[b-9:b+1].max(), min(Hb - leg, L0 - .5 * leg), rt, leg / A[k0], k0, k0 + 1 + q)); break
    return out
def one(a):
    t, iv, sd, d0 = a; d = load(t) if d0 is None else d0; d = d.resample(iv, offset="30min" if iv == "60min" and d0 is None else "0min").agg(AG).dropna() if d0 is None or iv != "15min" else d
    O, H, L, C = (d[k].values.astype(float) for k in "ohlc")
    if sd < 0: M = 2 * C.mean() * 0; O, H, L, C = 1e4 / O, 1e4 / L, 1e4 / H, 1e4 / C     # 롱: 가격을 뒤집어 같은 규칙
    A = atr(H, L, C); ma = pd.Series(C).rolling(200).mean().values; I = d.index; rng = np.random.default_rng(3); out = []; n = len(C); inv = lambda r: r if sd > 0 else 1 / (1 - r) - 1
    for k, i, S, T, rt, lg, k0, q in events(O, H, L, C, A):
        P = O[i+1]; S = S + .02 * A[i]
        if not (S > P * 1.0005 and T < P): continue
        R = S / P - 1; w = rng.integers(max(170, i - 1500), min(n - 2, i + 1500), 12)
        for nm, TT, tr in (("하락폭", T, False), ("2배", P - 2 * (S - P), False), ("따라", None, True)):
            r, b = ex(O, H, L, C, i + 1, P, S, TT, tr); z = np.mean([inv(ex(O, H, L, C, e + 1, O[e+1], O[e+1] * (1 + R), None if TT is None else O[e+1] * TT / P, tr)[0]) for e in w]) - FEE; out.append((t, iv, "숏" if sd > 0 else "롱", k, nm, I[i], I[b], inv(r) - FEE, z, R, rt, lg, bool(C[i] < ma[i]), b - i))
    return out
def g(a): r = a.r; return f"{len(r):4d}번 {(r>0).mean():.0%} {r[r>0].mean()/-r[r<=0].mean():.2f}:1 {r.mean()*100:+.3f}% (아무 때 {a.z.mean()*100:+.3f})" if len(r) > 10 and (r <= 0).any() else f"{len(r)}번"
COL = ["t", "iv", "sd", "k", "x", "d", "e", "r", "z", "R", "rt", "lg", "dn", "n"]
if __name__ == "__main__":
    J = [(t, iv, sd, None) for iv in ("15min", "30min", "60min") for sd in (1, -1) for t in TK]
    with Pool(4) as p: A = pd.DataFrame(sum(p.map(one, J, chunksize=3), []), columns=COL)
    A.to_pickle(f"{SP}/flag/flag.pkl"); c = pd.Timestamp("2025-12-22", tz="America/New_York")
    for (iv, sd, k, x), a in A.groupby(["iv", "sd", "k", "x"], sort=False):
        y = a.groupby(a.d.dt.date).r.mean(); u, v = a[a.d < c], a[a.d >= c]; print(f"{iv[:2]}분 {sd} {k:5s} {x:3s} {g(a)} t{y.mean()/(y.std()/np.sqrt(len(y))):+.1f} | 앞 {u.r.mean()*100:+.3f} 뒤 {v.r.mean()*100:+.3f} | 반도체ETF {g(a[a.t.isin(['SOXX','SMH'])])[:32]} | 추세아래 {a.r[a.dn].mean()*100:+.3f} {'★' if u.r.mean() > 0 and v.r.mean() > 0 and a.r.mean() > a.z.mean() else ''}")
