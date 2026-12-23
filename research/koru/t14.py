"""사용자 실제 방식: 9:01~9:03 둘 다 +1.3%↑ 첫 분에 매수, 삼전·닉스 꺾이면 매도."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/fix/t5.py").read().split("days = [")[0]); M1 = lambda m: pd.Timedelta(minutes=m)
def sh(x):
    q = []
    for Z_, t in ((S, "005930.KS"), (H, "000660.KS")):
        w = Z_[T(x, "09:00"):T(x, "09:31")]
        if len(w) < 28 and (t, "1m") in Y: w = Y[t, "1m"][T(x, "09:00"):T(x, "09:31")]
        if len(w) < 20: return None
        w = w.reindex(pd.date_range(T(x, "09:00"), T(x, "09:31"), freq="1min")); w["c"] = w.c.ffill(); w["o"] = w.o.fillna(w.c); q.append(w[["o", "c"]] / w.o.iloc[0])
    return q
def trade(w, avg, a, tr, late=True, end="09:30"):
    """avg = 분 종가 기준 삼전·닉스 평균. a = 매수 시각."""
    p = w.o.get(a, np.nan); pk = avg.get(a - M1(1), np.nan); t = a; x = a.date()
    while t < T(x, end):
        v, u = avg.get(t, np.nan), avg.get(t - M1(1), np.nan); pk = np.nanmax([pk, v])
        if (tr and v <= pk * (1 - tr)) or (late and t >= T(x, "09:14") and v < u): break
        t += M1(1)
    s = w.o.get(min(t + M1(1), T(x, end)), np.nan); z = w[a:t]; return s / p - 1 - FEE, z.l.min() / p - 1, z.h.max() / p - 1, (t + M1(1) - a).seconds // 60
rows = []
for x in [x for x in G.index if x >= pd.Timestamp("2026-04-01").date()]:
    k = day(x, B) if x >= B.index[0].date() else None; k = day(x, yk) if k is None and x >= pd.Timestamp("2026-12-22").date() else k; w = k if k is not None else day(x, E, 3)
    if w is None: continue
    w = w.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill(); q = sh(x); gp = np.array([G.삼[x], G.닉[x]]); r = dict(d=x, gap=gp.min(), real=q is not None)
    mv = lambda t: np.array([z.o[t] - 1 for z in q]) if q is not None else np.array([0., 0.]); ent = lambda f: next((T(x, h) for h in ("09:01", "09:02", "09:03") if f(T(x, h))), None)
    avg = (q[0].c + q[1].c) / 2 if q is not None else (w.c - 1) / 3 + 1; now = lambda t: ((1 + gp) * (1 + mv(t)) - 1).min()
    for n, f in (("전날+1.3", lambda t: now(t) >= .013), ("전날+1.3&오르는중", lambda t: now(t) >= .013 and (mv(t).min() > 0 if q is not None else w.o[t] > 1)), ("9시+1.3", lambda t: q is not None and mv(t).min() >= .013), ("9시+0.3", lambda t: q is not None and mv(t).min() >= .003), ("아무날", lambda t: t.minute == 2)):
        a = ent(f)
        if a is None: continue
        r[n + "분"] = a.minute; r[n + "mv"] = mv(a).min()
        for m, tr, late in (("꺾0.3", .003, True), ("꺾0.2", .002, True), ("꺾0.5", .005, True), ("9:15", None, True)): r[n + m], r[n + m + "lo"], r[n + m + "hi"], r[n + m + "분"] = trade(w, avg, a, tr, late)
        z = w[a:T(x, "09:15")]; r[n + "15lo"] = z.l.min() / w.o[a] - 1; r[n + "15hi"] = z.h.max() / w.o[a] - 1
    rows.append(r)
R = pd.DataFrame(rows); R.to_pickle(f"{SP}/koru/R14.pkl"); V, W4 = R[R.real], R[~R.real]; mid = V.d.iloc[len(V) // 2]; N = ("전날+1.3", "전날+1.3&오르는중", "9시+1.3", "9시+0.3", "아무날")
for n in N:
    if n + "꺾0.3" not in V: continue
    q = V[V[n + "꺾0.3"].notna()]; v = q[n + "꺾0.3"]; print(f"== {n} {len(q)}일 월 {len(q)/6.7:.1f}번 |", " | ".join(f"{m} {g(q[n+m])}" for m in ("꺾0.3", "꺾0.2", "꺾0.5", "9:15")), f"| 이길때 {v[v>0].mean():+.2%} 질때 {v[v<=0].mean():+.2%} 최악 {v.min():+.1%} 최고 {v.max():+.1%} 보유 {q[n+'꺾0.3분'].median():.0f}분 t {v.mean()/v.std()*len(v)**.5:.2f}"); print("     앞/뒤", g(v[q.d < mid]), "/", g(v[q.d >= mid]), "| 9:15까지 산 값 아래로 -0.5% 넘게", f"{(q[n+'15lo']<=-.005).mean():.0%}", "-1%", f"{(q[n+'15lo']<=-.01).mean():.0%}", "| 산 뒤 +1% 닿음", f"{(q[n+'15hi']>=.01).mean():.0%}", "| 4~5월", g(W4[n + "꺾0.3"]) if n + "꺾0.3" in W4 else "")
u = R[R["전날+1.3꺾0.3"].notna() & (R.d >= pd.Timestamp("2026-11-01").date())]; f = u[["d", "gap", "전날+1.3분", "전날+1.3mv", "전날+1.3꺾0.3", "전날+1.3꺾0.3분", "전날+1.3꺾0.5", "전날+1.39:15", "전날+1.315lo", "전날+1.315hi"]].copy()
for c in f.columns:
    if c not in ("d", "전날+1.3분", "전날+1.3꺾0.3분"): f[c] = (f[c] * 100).round(1)
f.columns = ["날", "출발", "매수분", "9시뒤", "꺾0.3", "보유분", "꺾0.5", "9:15", "최저", "최고"]; print(f.to_string(index=False))
D5 = pd.read_pickle(f"{SP}/koru/kospi30.pkl"); a, b = [], []
for x in V.d:
    for t, Z_ in (("005930", S), ("000660", H)):
        d5 = D5[t]; o, c = d5.o.get(T(x, "09:00"), np.nan), d5.c.get(T(x, "09:10"), np.nan); a.append(c / o - 1); b.append(Z_.o.get(T(x, "09:15"), np.nan) / Z_.o.get(T(x, "09:00"), np.nan) - 1)
j = pd.DataFrame({"a": a, "b": b}).dropna(); print("선물 vs 실제 주식 9:00→9:15 상관", round(j.a.corr(j.b), 2), len(j))
