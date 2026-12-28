"""전략 1(속슬 RSI) + 전략 3(한 달 30% 하락)을 한 통장으로 번갈아 쓰기(12/28). 2024-12-24~2026-12-24. 방법은 alternate.py '나'와 같음: 돈이 비어 있을 때 온 신호를 전액, 들고 있는데 속슬 1차 신호가 오면 다음에 거래되는 가격에 팔고 속슬로 갈아탐.
결과 보기 전 정함: 전략 3은 4거래일 보유(사용자: 5일 안 넘게), 손절 -20%, 겹치면 거래대금 큰 종목. 합격 = 종목을 무작위로 골라도 중간값이 전략 1만보다 낫고 3분의 2 이상이 나음, 낙폭 -50%보다 얕음, 전략 3이 보탠 배수가 제일 좋은 3번을 빼도 1배 이상.
전략 2(볼린저)와 셋을 같이 쓰는 것도 봄(먼저 온 신호).
결과: 불합격. +809%/-50%지만 무작위 중간 +556%로 전략 1만(+618%)보다 낮고 나은 비율 40%. 전략 3만은 +42%/-57%."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from drop20 import *; START = pd.Timestamp("2024-12-24"); T930, T16 = pd.Timedelta("9h30min"), pd.Timedelta("16h")
def s3(D, m=4, n=20, k=-.3, st=.2):
    R = []
    for s, d in D.items():
        ok = cond(d, "2024-12-20") if len(d) > 260 else np.zeros(1, bool)
        if not ok.any(): continue
        dv = (d.c * d.v).rolling(20).mean(); g = (d.c / d.c.shift(n) - 1).values
        for r in run(d, np.flatnonzero(ok & (g <= k)), m, st): R.append((s, r[1] + T930, r[2] + T16, r[3], r[4], dv[r[0]], d.o[r[1]], 3))
    X = pd.DataFrame(R, columns="s d e r why dv p st".split()); return X[X.d >= START].sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True)
def alt(T1, X, key, C, O_, use1=True):
    ev = sorted(([(v[0][3], 0, 0., k) for k, v in T1.items()] if use1 else []) + [(d, 1, -z, i) for i, (d, z) in enumerate(zip(X.d, X[key]))]); R = list(X.itertuples()); eq = 1.; hold = None; free = pd.Timestamp("2000"); sx = C["SOXL"]; out = []
    for d, w, _, i in ev:
        if hold is not None and hold.e <= d: eq0 = eq; eq *= 1 + hold.r; out.append((hold.d, hold.e, eq0, hold.r, hold.st, hold.s, hold.p)); hold = None
        if w == 1:
            if d >= free and hold is None: hold = R[i]
            continue
        t = d
        if hold is not None:
            z = O_[hold.s]; j = min(z.index.searchsorted(d), len(z) - 1); t2 = max(z.index[j], d); r, e = (z.iloc[j] / hold.p - 1 - FEE, t2) if hold.e > t2 else (hold.r, hold.e); eq0 = eq; eq *= 1 + r; out.append((hold.d, e, eq0, r, hold.st, hold.s, hold.p)); hold = None; t = max(d, e)
        g = 0.; pn = sx.iloc[sx.index.searchsorted(t, side="right") - 1]
        for u in T1[i]:
            r = u[5] if u[3] >= t else (1 + u[5] + FEE) * u[9] / pn - 1 - FEE; b = max(u[3], t)
            if u[4] > b: g += .5 * r; out.append((b, u[4], eq * .5, r, 1, "SOXL", pn if u[3] < t else u[9]))
        eq *= 1 + g; free = max(u[4] for u in T1[i])
    if hold is not None: out.append((hold.d, hold.e, eq, hold.r, hold.st, hold.s, hold.p)); eq *= 1 + hold.r
    return pd.DataFrame(out, columns="d e a r st s p".split()), eq
def mtm(done, C):
    g = pd.date_range(START, "2026-12-25", freq="4h"); v = np.ones(len(g))
    for x in done.itertuples(): q = C[x.s].reindex(g, method="ffill").values; i, j = g.searchsorted(x.d), g.searchsorted(x.e); h = np.arange(i, min(j, len(g))); v[h] += x.a * (q[h] / x.p - 1); v[j:] += x.a * x.r
    return pd.Series(v, g)
def rep(n, T, eq, C):
    v = mtm(T, C); w = v / v.cummax() - 1; y = v.resample("YE").last(); mo = v.resample("ME").last().pct_change().dropna(); o = T[T.st != 1]; n1 = T[T.st == 1].groupby("e").ngroups; b = np.sort(o.r.values) if len(o) else np.zeros(4); hh = o.assign(h=o.d.dt.year.astype(str) + "-" + ((o.d.dt.month + 5) // 6).astype(str)); print(f"{n}: {eq - 1:+.0%} 낙폭 {w.min():.0%} ({w.idxmin():%y-%m-%d}) | 2025 {y.iloc[1] - 1:+.0%} 2026 {y.iloc[-1] / y.iloc[1] - 1:+.0%} | 월 {(n1 + len(o)) / 24:.1f}번(속슬 {n1}, 다른 전략 {len(o)}) 마이너스 달 {(mo < 0).sum()}/{len(mo)} 최악 {mo.min():+.0%}\n     다른 전략 몫 {np.prod(1 + o.r):.2f}배 한 번 {o.r.mean():+.2%} 승 {(o.r > 0).mean():.0%} 보유 {((o.e - o.d).dt.total_seconds() / 86400).mean():.1f}일, 제일 좋은 3번 빼면 {np.prod(1 + b[:-3]):.2f}배, 5번 빼면 {np.prod(1 + b[:-5]):.2f}배 | 반년마다", {k: f"{np.prod(1 + z):.2f}({len(z)})" for k, z in hh.groupby("h").r})
if __name__ == "__main__":
    D = data(); Z = pd.read_pickle(f"{SP}/bb/h1.pkl"); Z.update(pd.read_pickle(f"{SP}/bb/fill.pkl")[0]); T1, X2, Y2, C0, O0 = pd.read_pickle(f"{SP}/bb/alt.pkl"); from boll_4h import bars; V = {m: s3(D, m) for m in (3, 4, 5)}; C, O_ = {"SOXL": C0["SOXL"]}, {}
    for s in {*X2.s, *(q for x in V.values() for q in x.s)}:
        if s in Z: b = bars(Z[s]); C[s] = pd.Series(b.c.values, b.index + pd.Timedelta("4h")); O_[s] = b.o
        else: d = D[s]["2024-12-01":]; C[s] = pd.Series(d.c.values, d.index + T16); O_[s] = pd.Series(d.o.values, d.index + T930)
    X = V[4]; X2 = X2.assign(st=2, p=[C[s].iloc[max(C[s].index.searchsorted(d, side="right") - 1, 0)] for s, d in zip(X2.s, X2.d)])[X.columns]; both = pd.concat([X, X2]).sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True); pd.to_pickle((T1, V, X2, C, O_), f"{SP}/bb/alt3.pkl")
    ov = X.merge(X2, on="s", suffixes=("", "2")); print("전략 3 신호", len(X), f"{X.r.mean():+.2%} 하루 평균 겹침 {X.groupby('d').size().mean():.1f}개", "| 볼린저와 같은 종목·3일 안", f"{ov[(ov.d - ov.d2).abs() <= pd.Timedelta('3D')].groupby(['s', 'd']).ngroups / len(X):.0%}")
    none = X.iloc[:0]; base = alt(T1, none, "dv", C, O_)[1]; rep("전략 1만", *alt(T1, none, "dv", C, O_), C); rep("전략 3만", *alt(T1, X, "dv", C, O_, False), C)
    for n, x in (("1+3 (4거래일)", X), ("1+3 (3거래일)", V[3]), ("1+3 (5거래일)", V[5]), ("1+2 볼린저", X2), ("1+2+3", both)): rep(n, *alt(T1, x, "dv", C, O_), C)
    g = np.random.default_rng(3)
    for n, x in (("1+3 (4거래일)", X), ("1+3 (3거래일)", V[3]), ("1+3 (5거래일)", V[5]), ("1+2 볼린저", X2), ("1+2+3", both)): w = np.array([alt(T1, x.assign(z=g.random(len(x))), "z", C, O_)[1] for _ in range(60)]); print(f"무작위 60번 {n}: 중간 {np.median(w) - 1:+.0%} 하위10% {np.quantile(w, .1) - 1:+.0%} 상위10% {np.quantile(w, .9) - 1:+.0%} 전략 1만보다 나음 {(w > base).mean():.0%}")
