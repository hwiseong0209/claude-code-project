import sys, numpy as np, pandas as pd; SP = sys.argv[1]; R_ = "/home/user/claude-code-project/data/"
def run(t):
    d = pd.read_parquet(f"{R_}stock_{t}_5m.parquet"); d.index = d.index.tz_convert("America/New_York"); d = d.between_time("09:30", "15:55"); d = d[d.index.weekday < 5]; dt = d.index.normalize(); tm = d.index.strftime("%H:%M"); T = sorted(set(tm)); P = lambda s: pd.Series(s, index=pd.MultiIndex.from_arrays([dt, tm])).unstack().reindex(columns=T)
    c, h, l, v, o = (P(d[k].values) for k in ("close", "high", "low", "volume", "open")); ok = c.notna().sum(axis=1) >= 70; c = c.ffill(axis=1); op = o["09:30"]; cl = c.iloc[:, -1]; pc = cl.shift(1); mv = c.div(op, axis=0).sub(1).abs(); sg = mv.rolling(14).mean().shift(1); tp = ((h + l + c) / 3).ffill(axis=1); vw = (tp * v.fillna(0)).cumsum(axis=1) / v.fillna(0).cumsum(axis=1); up = (1 + sg).mul(np.maximum(op, pc), axis=0); dn = (1 - sg).mul(np.minimum(op, pc), axis=0); K = [x for x in T if x[3:] in ("25", "55") and "09:55" <= x <= "15:25"]; out = []
    dv = cl.pct_change().rolling(14).std().shift(1)
    for D in c.index[ok.values]:
        if np.isnan(up.at[D, "09:55"]): continue
        pos, e, te = 0, 0, None
        for x in K + ["END"]:
            p = c.at[D, T[-1]] if x == "END" else c.at[D, x]
            if x == "END":
                if pos: out.append((D, te, pos, pos * (p / e - 1), dv[D]))
                break
            U, L, V = up.at[D, x], dn.at[D, x], vw.at[D, x]
            if pos > 0 and p < max(U, V) or pos < 0 and p > min(L, V): out.append((D, te, pos, pos * (p / e - 1), dv[D])); pos = 0
            if pos == 0:
                if p > U and p > V: pos, e, te = 1, p, x
                elif p < L and p < V: pos, e, te = -1, p, x
    return pd.DataFrame(out, columns="d t sd g dv".split()), cl[ok]
def f(x, k): r = x.g - k; return f"{len(r):4d}번 승률 {(r > 0).mean():.0%} 손익비 {r[r > 0].mean() / -r[r <= 0].mean():.1f} 평균 {r.mean()*100:+.3f}% t{r.mean() / r.std() * len(r) ** .5:+.1f}"
if __name__ == "__main__":
    from multiprocessing import Pool; N = "QQQ SPY IWM DIA SOXX SMH".split()
    with Pool(4) as p: Z = dict(zip(N, p.map(run, N)))
    for t in N:
        x, cl = Z[t]; print(f"\n{t} {x.d.min().date()}~{x.d.max().date()} 그냥 보유 {cl.iloc[-1] / cl.iloc[14] - 1:+.0%}")
        for l, k in (("비용 0.01%", .0001), ("비용 0.067%", .00067)): print("  ", l, "롱", f(x[x.sd > 0], k), "| 숏", f(x[x.sd < 0], k))
        a = x.d < "2025-12-22"; print("   0.01% 앞해 롱", f(x[a & (x.sd > 0)], .0001), "숏", f(x[a & (x.sd < 0)], .0001)); print("        뒷해 롱", f(x[~a & (x.sd > 0)], .0001), "숏", f(x[~a & (x.sd < 0)], .0001))
        for l, k in (("선물 0.01%", .0001), ("0.067%", .00067)):
            w = np.minimum(4, .02 / x.dv); D = ((x.g - k) * w).groupby(x.d).sum().reindex(cl.index[15:]).fillna(0); q = (1 + D).cumprod(); print(f"   계좌(하루 변동 2% 맞춤, 최대 4배) {l}: 연 {q.iloc[-1] ** (252 / len(q)) - 1:+.1%} 낙폭 {(q / q.cummax() - 1).min():.0%} 샤프 {D.mean() / D.std() * 252 ** .5:.2f}")
    pd.to_pickle(Z, f"{SP}/pf/noise.pkl")
