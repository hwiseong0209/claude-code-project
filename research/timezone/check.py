import sys, numpy as np, pandas as pd; from search import *; from search import V as W_
from concurrent.futures import ThreadPoolExecutor
def nulls(sft):
    H = np.zeros_like(M); H[:, st:cut] = np.roll(M[:, st:cut], sft, axis=1); O = []
    for u_ in R_:
        h = H[u_[0]] if len(u_) == 1 else H[u_[0]] & H[u_[1]]
        if h.sum() < 100: continue
        for s in (1, -1):
            for k, (J, x) in enumerate(XR[s]):
                o = run(h, J, x, st, cut)
                if len(o) >= 100: o = np.array(o); O.append((o.mean() / o.std() * len(o) ** .5, len(o), (o > 0).mean(), o.mean(), s, EX[k]))
    return max(O)
def one(t):
    try: x = get(t, N)
    except Exception as e: return None
    x = x[x.index >= "2000-01-01"]; c, o, h, l = (x[k] for k in ("close", "open", "high", "low")); gp = o / c.shift(1) - 1; cl = (c - l) / (h - l); ct = int(np.searchsorted(x.index, d[cut]))
    if ct < 1000: return None
    sg = ((gp >= gp.iloc[:ct].quantile(.8)) & (cl <= cl.iloc[:ct].quantile(.2))).values; up = (c > c.rolling(5).mean()).values; n_ = len(c); J = np.full(n_, n_ - 1); nx = n_ - 1
    for i in range(n_ - 1, -1, -1): J[i] = nx; nx = i if up[i] else nx
    r_ = c.values[J] / c.values - 1; out = {}
    for nm, a, b in (("앞", 251, ct), ("뒤", ct, n_)):
        def go(z):
            q = []; p = -1
            for i in np.flatnonzero(z[a:b]) + a:
                if i >= p and J[i] < b: q.append(i); p = J[i]
            return q
        i = go(sg); al = go(np.ones(n_, bool)); out[nm] = pd.Series(r_[i], x.index[i]), r_[al].mean()
    return t, out
if __name__ == "__main__":
    with Pool() as p: Z = p.map(nulls, [400, 900, 1500, 2100, 2700, 3300, 3900, 4300])
    print("① 가짜 1등들 (t, 횟수, 승률, 평균, 방향, 매도)"); [print("  ", round(z[0], 2), z[1], f"{z[2]:.0%} {z[3]:+.2%}", "SOXL" if z[4] > 0 else "SOXS", z[5]) for z in Z]
    kg, kc = [i for i, z in enumerate(names) if z[1] == "오늘 갭 상위20%"][0], [i for i, z in enumerate(names) if z[1] == "종가 위치 하위20%"][0]; J, x = XR[1][0]; h = M[kg] & M[kc]
    G = F["오늘 갭"].values; K = F["종가 위치"].values; print("문턱: 갭 ≥", f"{np.nanquantile(G[tr], .8):.2%}", "종가 위치 ≤", f"{np.nanquantile(K[tr], .2):.2f}")
    b = np.array(run(h, J, x, cut, n)); rg = np.random.default_rng(3); ok = np.array([i for i in range(cut, n) if J[i] < n - 1]); sm = np.array([x[rg.choice(ok, len(b), replace=False)].mean() for _ in range(5000)]); print("② 아무 날 같은 횟수", f"평균 {sm.mean():+.2%}, 규칙({b.mean():+.2%})보다 좋은 비율 {(sm >= b.mean()).mean():.2%}")
    al = x[ok]; red = np.array([i for i in ok if c[i] < c[i - 1]]); lowc = np.array([i for i in ok if M[kc][i]]); print("   종가 위치 하위20%만", f(run(M[kc], J, x, cut, n)), "| 갭 상위만", f(run(M[kg], J, x, cut, n)))
    print("④ 문턱 흔들기 (잠근 5년)"); 
    for q in (.1, .15, .2, .25, .3, .4): hh = (G >= np.nanquantile(G[tr], 1 - q)) & (K <= np.nanquantile(K[tr], q)); print(f"   {q:.0%}", "앞", f(run(hh, J, x, st, cut)), "| 뒤", f(run(hh, J, x, cut, n)))
    T = "QQQ SPY IWM DIA XLK XLF XLE XLV XLI XLY XLP XLU XBI KRE GDX TLT GLD EEM EWJ EWZ FXI EWY EWT NVDA AMD MU INTC AMAT TXN AAPL MSFT AMZN GOOGL".split()
    with ThreadPoolExecutor(8) as e: Y = [z for z in e.map(one, T) if z]
    print("③ 안 쓴 종목", len(Y), "(1배, 수수료 전 / 같은 매도의 아무 날 매수 대비)")
    for gn, tk in (("반도체 주식", "NVDA AMD MU INTC AMAT TXN"), ("미국 지수·기술", "QQQ SPY IWM DIA XLK AAPL MSFT AMZN GOOGL"), ("그 외", "XLF XLE XLV XLI XLY XLP XLU XBI KRE GDX TLT GLD EEM EWJ EWZ FXI EWY EWT"), ("전체", " ".join(T))):
        for per in ("앞", "뒤"):
            P = [(t, o[per]) for t, o in Y if t in tk.split() and len(o[per][0])]; A_ = pd.concat([s for _, (s, _) in P]); E = pd.concat([s - m for _, (s, m) in P]); dy = E.groupby(level=0).mean(); print(f"   {gn:9s} {per} {len(A_)}번 승 {(A_ > 0).mean():.0%} 평균 {A_.mean():+.2%} 아무날대비 {E.mean():+.2%} t(날짜묶음) {dy.mean() / dy.std() * len(dy) ** .5:+.1f} 나은 종목 {sum((s.mean() > m) for _, (s, m) in P)}/{len(P)}")
    w = W_[1]; eq = np.ones(n); i = cut; e = 1.; pos = None
    for t in range(cut, n):
        if pos is not None: e *= w[t] / w[t - 1]
        if pos is not None and t == J[pos]: e *= 1 - .001; pos = None
        if pos is None and h[t] and J[t] < n - 1: pos = t; e *= 1 - .001
        eq[t] = e
    def s_(z): z = pd.Series(z, d[cut:]); yr = (z.index[-1] - z.index[0]).days / 365.25; return f"연 {(z.iloc[-1] / z.iloc[0]) ** (1 / yr) - 1:+.1%} 낙폭 {(z / z.cummax() - 1).min():.0%}"
    on = (C > C.rolling(250).mean()).shift(1).fillna(False).values; sr = np.where(on, l3.fillna(0), .0001) - .001 * np.abs(np.diff(on.astype(int), prepend=0)); print("⑤ 잠근 5년: 규칙 전액", s_(eq[cut:]), "| SOXL 보유", s_(w[cut:]), "| 단순 250일선 SOXL", s_(np.cumprod(1 + sr)[cut:]), "| SOXX 보유", s_(c[cut:])); q = [(d[i].date(), f"{x[i]:+.1%}", J[i] - i) for i in np.flatnonzero(h[cut:]) + cut]; print("   진 것 최악", sorted(q, key=lambda z: float(z[1][:-1]))[:5], "보유 중앙", int(np.median([z[2] for z in q])), "일 | 해별", pd.Series([x[i] for i in np.flatnonzero(h[cut:]) + cut], d[np.flatnonzero(h[cut:]) + cut].year).groupby(level=0).agg(["size", "mean"]).round(3).T.to_dict())
