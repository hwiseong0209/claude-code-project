import sys, json, urllib.request, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0])
def yh(t, rg, iv):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range={rg}&interval={iv}", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; return pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(Z)).dropna()
x = pd.Timestamp("2026-12-23").date(); L = {}
for t in ("005930.KS", "000660.KS"): d, m = yh(t, "10d", "1d"), yh(t, "5d", "1m"); pc = d.c[d.index < T(x, "00:00")].iloc[-1]; m = m[T(x, "09:00"):T(x, "09:31")]; L[t] = m; print(t, "전날 공식 종가", pc, d.index[d.index < T(x, "00:00")][-1].date(), "오늘 등락률", {f"{i:%H:%M}": f"{m.o[i]/pc-1:+.1%}" for i in m.index if i.minute in (0, 1, 2, 3, 5, 10, 15, 20, 30)})
k = yk[T(x, "09:00"):T(x, "09:31")]; p = k.o[T(x, "09:03")]; print("오늘 코루 9:03", round(p, 3), {f"{i:%H:%M}": f"{k.o[i]/p-1:+.1%}" for i in k.index if i.minute in (0, 5, 8, 10, 12, 15, 18, 20, 25, 30)}, "9:03 뒤 최저", f"{k[T(x,'09:03'):].l.min()/p-1:+.1%}")
rows = []
for x in [x for x in G.index if x >= pd.Timestamp("2026-06-02").date()]:
    kk = day(x, B) if x >= B.index[0].date() else day(x, E, 3); kk = day(x, yk) if kk is None else kk; q = sh(x)
    if kk is None or q is None: continue
    w = kk.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill(); gp = np.array([G.삼[x], G.닉[x]]); avg = (q[0].c + q[1].c) / 2
    for h in ("09:01", "09:02", "09:03"):
        a = T(x, h); mv = np.array([z.o[a] - 1 for z in q]); nw = (1 + gp) * (1 + mv) - 1; e = trade(w, avg, a, None); z = w[a:T(x, "09:15")]; r = dict(d=x, h=h, mn=nw.min(), av=nw.mean(), mx=nw.max(), up=mv.mean(), 끝=e[0], 일프로=ex(w, x, h, .01, .9, end="09:14"), lo=z.l.min() / w.o[a] - 1, hi=z.h.max() / w.o[a] - 1); rows.append(r)
R = pd.DataFrame(rows); R.to_pickle(f"{SP}/koru/R15.pkl"); first = lambda c: R[c].drop_duplicates("d")
for t in (.01, .013, .015, .02):
    for n, c in (("둘 다", R.mn >= t), ("평균", R.av >= t), ("하나라도", R.mx >= t)):
        q, u = first(c), first(c & (R.up > 0)); print(f"{t:.1%} {n:5s} | 전부 9:15뒤꺾임 {g(q.끝)}, 익1 손절없음 {g(q.일프로)} | 9시보다 평균이 오르는 중 {g(u.끝)}, 익1 {g(u.일프로)} | 산 뒤 -1% 넘게 빠진 날 {(q.lo<=-.01).mean():.0%} / {(u.lo<=-.01).mean():.0%}")
u = first(R.av >= .013); u = u[u.d >= pd.Timestamp("2026-12-01").date()]; print((u.set_index(["d", "h"]) * 100).round(1).to_string())
u = first((R.av >= .013) & (R.up > 0)); v = u.끝; print("평균 1.3 & 오르는 중: 이길때", f"{v[v>0].mean():+.2%} 질때 {v[v<=0].mean():+.2%} 최악 {v.min():+.1%} t {v.mean()/v.std()*len(v)**.5:.2f} 월 {len(u)/6.7:.1f}", {k_: g(z_) for k_, z_ in u.groupby([f"{d:%m}" for d in u.d]).끝})
