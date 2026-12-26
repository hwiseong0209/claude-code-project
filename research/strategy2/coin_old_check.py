"""검사 B 재확인: 따로 짠 계산(하루씩 진행)과 거래가 똑같은지, 안 본 2019~24년에 이웃 숫자(1.5배, 2.5배, 이틀)도 같은 결론인지, 매수를 당일 종가로 해도 같은지."""
import sys; src = open("/home/user/claude-code-project/research/strategy2/coin_old.py").read().split("Z = pd.concat([run(s)")[0]; exec(src)
def alt(s, W=1, th=2., close=False):
    d = D[s][ST[s]:]; bt = [B.asof(pd.Timestamp(f"{t:%Y-%m-%d} 16:00", tz="America/New_York").tz_convert("UTC").tz_localize(None)) for t in d.index]; rs = np.diff(np.log(d.c.values), prepend=np.nan); rc = np.diff(np.log(bt), prepend=np.nan); n = len(d); g = np.full(n, np.nan); T = []; pos = None; act = None
    for i in range(n):
        if act == "buy" and pos is None: pos = [d.index[i], d.o.iloc[i], i]
        elif act == "sell" and pos: T.append((pos[0], d.o.iloc[i] / pos[1] - 1 - FEE)); pos = None
        act = None
        if i >= 21: a, b = rc[i - 20:i], rs[i - 20:i]; be = np.cov(a, b)[0, 1] / a.var(ddof=1); g[i] = be * rc[i - W + 1:i + 1].sum() - rs[i - W + 1:i + 1].sum()
        z = g[i] / np.std(g[i - 20:i], ddof=1) if i >= 42 and not np.isnan(g[i - 20:i]).any() else np.nan
        if pos and d.l.iloc[i] <= pos[1] * .8: q = pos[1] * .8 if i == pos[2] else min(d.o.iloc[i], pos[1] * .8); T.append((pos[0], q / pos[1] - 1 - FEE)); pos = None; act = None; continue
        if pos and z <= 0: act = "sell"
        elif pos is None and z >= 2 * th / 2 and i < n - 1:
            if close: pos = [d.index[i], d.c.iloc[i], -1]
            else: act = "buy"
    return pd.DataFrame(T, columns=["d", "r"]).assign(s=s)
A = pd.concat([alt(s) for s in D]); M = pd.concat([run(s) for s in D]); j = A.merge(M, on=["s", "d"], how="outer", suffixes=("", "2")); print("거래 수", len(A), len(M), "둘 다 있는 것", int((j.r.notna() & j.r2.notna()).sum()), "값이 다른 것", int(((j.r - j.r2).abs() > 1e-6).sum()))
for n, k in (("기본", {}), ("1.5배", {"th": 1.5}), ("2.5배", {"th": 2.5}), ("이틀", {"W": 2}), ("당일 종가 매수", {"close": True})):
    Q = pd.concat([alt(s, **k) for s in D]); o, r = Q[Q.d < "2025"], Q[Q.d >= "2025"]; print(f"{n:10s} 2019~24 {len(o)}번 승 {(o.r > 0).mean():.0%} 평균 {o.r.mean():+.2%} | 2025~26 {len(r)}번 승 {(r.r > 0).mean():.0%} 평균 {r.r.mean():+.2%}", flush=True)
