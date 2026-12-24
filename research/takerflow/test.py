"""순매수량 + 체결강도(1시간봉)가 강하면 반등하나. 인자: 자료 폴더"""
import sys, glob, os, numpy as np, pandas as pd; D = sys.argv[1]; HZ = (1, 4, 12, 24); FEE = .0008
def load():
    X = {os.path.basename(f)[:-4]: pd.read_pickle(f) for f in sorted(glob.glob(f"{D}/*.pkl"))}
    for s in ("BTC", "ETH", "SOL"):
        p = f"/home/user/claude-code-project/data/{s}USDT_1m.parquet"; g = pd.read_parquet(p).resample("1h"); k = g.agg({"open": "first", "high": "max", "low": "min", "close": "last", "quote_volume": "sum", "taker_buy_quote_volume": "sum"}).dropna(); k.columns = "o h l c v tb".split(); f = p.replace("_1m", "_oi5m")
        if os.path.exists(f): oi = pd.read_parquet(f).oi; oi = oi[~oi.index.duplicated()].sort_index(); k["oi0"] = oi.reindex(k.index, method="ffill", tolerance=pd.Timedelta("15min")).values; k["oi1"] = oi.reindex(k.index + pd.Timedelta("1h"), method="ffill", tolerance=pd.Timedelta("15min")).values
        else: k["oi0"] = k["oi1"] = np.nan
        X[s] = k
    return X
def prep(k, q=.9, W=336, n=1):
    k = k[k.v > 0].copy(); v, tb = (k.v.rolling(n).sum(), k.tb.rolling(n).sum()); k["net"] = 2 * tb - v; k["st"] = tb / (v - tb).clip(lower=1e-9) * 100
    k["hot"] = (k.net >= k.net.shift(1).rolling(W, min_periods=168).quantile(q)) & (k.st >= k.st.shift(1).rolling(W, min_periods=168).quantile(q)); k["cold"] = (k.net <= k.net.shift(1).rolling(W, min_periods=168).quantile(1 - q)) & (k.st <= k.st.shift(1).rolling(W, min_periods=168).quantile(1 - q))
    k["low"] = k.c.shift(1) < k.c.rolling(20).mean().shift(1); k["oiup"] = k.oi1 > k.oi0; k["in"] = k.c / k.o - 1; k["ok"] = k.net.shift(1).rolling(W, min_periods=168).count() >= 168
    for h in HZ: k[f"f{h}"] = k.c.shift(-h) / k.c - 1
    c, H, L = k.c.values, k.h.values, k.l.values; r = np.full(len(k), np.nan)
    for i in range(len(k) - 1):
        for j in range(i + 1, min(i + 400, len(k))):
            d_, u_ = L[j] <= c[i] * .97, H[j] >= c[i] * 1.03
            if d_ or u_: r[i] = -.03 if d_ else .03; break
    k["tp"] = r; return k
def one(r): r = r.dropna(); return f"{len(r):4d}번 오름 {(r > 0).mean():.0%} {r.mean():+.2%}"
def show(n, k):
    b = k[k.ok & k.low]; a = b[b.hot]; o = a[a.oiup]; print(f"\n[{n}] {k.index[0].date()}~{k.index[-1].date()}")
    for nm, g in (("자리만(아무 봉)", b), ("순매수+강도", a), ("+OI 증가", o), ("반대(순매도 강함)", b[b.cold])): print(f"  {nm:12s} 신호봉 안 {g['in'].mean():+.2%} | " + " | ".join(f"{h}h {one(g[f'f{h}'])}" for h in HZ) + f" | +3/-3 승 {(g.tp.dropna() > 0).mean():.0%} ({g.tp.notna().sum()}) 평균 {g.tp.mean() - FEE:+.2%}")
if __name__ == "__main__":
    X = load(); P = {s: prep(k) for s, k in X.items()}; pd.to_pickle(P, f"{D}/../prep.pkl"); print("종목", len(P), {s: len(k) for s, k in P.items()}); show("SOXL", P["SOXL"])
    for s in ("BTC", "ETH", "SOL"): show(s, P[s])
    ST = [s for s in P if s not in ("SOXL", "BTC", "ETH", "SOL")]; INV = {"SOXS", "SQQQ"}; print("\n[다른 주식 선물", len(ST), "개] 아무 봉 대비 차이")
    for nm, cond in (("순매수+강도", lambda b: b.hot), ("+OI 증가", lambda b: b.hot & b.oiup)):
        for h in HZ:
            E, w = [], 0
            for s in ST: b = P[s][P[s].ok & P[s].low]; g = b[cond(b)][f"f{h}"].dropna(); m = b[f"f{h}"].mean(); E.append(g - m); w += g.mean() > m
            E = pd.concat(E); dy = E.groupby(E.index.floor("D")).mean(); print(f"  {nm:8s} {h:2d}h {len(E)}번 {E.mean():+.2%} t(날짜묶음) {dy.mean() / dy.std() * len(dy) ** .5:+.1f} 나은 종목 {w}/{len(ST)}")
        T = [(P[s][P[s].ok & P[s].low]) for s in ST]; g = pd.concat([b[cond(b)].tp for b in T]).dropna(); a = pd.concat([b.tp for b in T]).dropna(); print(f"  {nm:8s} +3/-3 승 {(g > 0).mean():.1%} ({len(g)}) vs 아무 봉 {(a > 0).mean():.1%}")
    print("\n[튼튼한지: SOXL]")
    for q, n in ((.8, 1), (.95, 1), (.9, 3)): k = prep(X["SOXL"], q, n=n); b = k[k.ok & k.low]; print(f"  상위 {1 - q:.0%} {n}시간 합:", " | ".join(f"{h}h {one(b[b.hot][f'f{h}'])}" for h in HZ), f"| +3/-3 승 {(b[b.hot].tp.dropna() > 0).mean():.0%}")
