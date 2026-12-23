"""9시 이후 삼전·닉스가 오르는 걸 보고 9:03에 타기."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t5.py").read().split("days = [")[0]); rows = []; EX = {"익1손1": (.01, .01), "익1손1.5": (.01, .015), "익2손1.5": (.02, .015), "익3손2": (.03, .02)}
for x in [x for x in G.index if x >= pd.Timestamp("2026-04-01").date()]:
    k = day(x, B) if x >= B.index[0].date() else None; k = day(x, yk) if k is None and x >= pd.Timestamp("2026-12-22").date() else k; w = k if k is not None else day(x, E, 3)
    if w is None: continue
    for a in ("09:02", "09:03", "09:04", "09:05"):
        r = dict(d=x, a=a, lo=min(G.삼[x], G.닉[x]), k=px(w, x, a) / px(w, x, "09:00") - 1); q = [Z_.o.get(T(x, a), np.nan) / Z_.o.get(T(x, "09:00"), np.nan) - 1 for Z_ in (S, H)]; r["mn"] = min(q) if not np.isnan(q).any() else np.nan; r["mx"] = max(q) if not np.isnan(q).any() else np.nan
        z = w[T(x, a):T(x, "09:14")]; r["hi15"] = z.h.max() / z.o.iloc[0] - 1
        for e in ("09:14", "09:29"):
            for n, (tp, sl) in EX.items(): r[n + e] = ex(w, x, a, tp, sl, end=e)
        rows.append(r)
R = pd.DataFrame(rows); R.to_pickle(f"{SP}/koru/R11.pkl"); V = R[(R.a == "09:03") & R.mn.notna()]; mid = V.d.iloc[len(V) // 2]; print("삼전·닉스 자료 있는 날", len(V), V.d.iloc[0], V.d.iloc[-1], "가운데", mid)
def show(n, q):
    print(f"== {n} {len(q)}일, 탈 때 코루 이미 {q.k.mean():+.2%}, 15분 안 +1% 닿음 {(q.hi15>=.01).mean():.0%}")
    for e in ("09:14", "09:29"): print("    ", "9:15 정리" if e == "09:14" else "9:30 정리", " | ".join(f"{m} {g(q[m+e])}" for m in EX))
    print("     앞절반", g(q[q.d < mid]["익2손1.509:14"]), g(q[q.d < mid]["익1손1.509:14"]), "| 뒤절반", g(q[q.d >= mid]["익2손1.509:14"]), g(q[q.d >= mid]["익1손1.509:14"]))
show("아무 날 9:03", V)
for t in (.001, .003, .005): show(f"9:03까지 둘 다 +{t:.1%}↑", V[V.mn >= t])
show("9:03까지 둘 다 +0.3%↑ & 어제보다 올라 출발", V[(V.mn >= .003) & (V.lo > 0)]); show("9:03까지 둘 다 +0.3%↑ & 출발 0~2%", V[(V.mn >= .003) & (V.lo > 0) & (V.lo < .02)]); show("9:03까지 둘 다 +0.3%↑ & 내려 출발", V[(V.mn >= .003) & (V.lo < 0)]); show("9:03까지 둘 다 -0.3%↓", V[V.mx <= -.003])
print("다른 시각, 둘 다 +0.3%↑, 익2손1.5 / 익1손1.5 (9:15 정리)", {a: (g(z["익2손1.509:14"]), g(z["익1손1.509:14"])) for a, z in R[R.mn >= .003].groupby("a")})
K3 = R[R.a == "09:03"]; m = K3.d < pd.Timestamp("2026-06-02").date(); print("코루 자신이 9:03까지 +0.5%↑: 4~5월", {n: g(K3[m & (K3.k >= .005)][n + "09:14"]) for n in EX}, "| 6월~", {n: g(K3[~m & (K3.k >= .005)][n + "09:14"]) for n in EX}); z = K3[K3.k >= .005]; print("   +0.3% 신호와 겹침", int(((V.mn >= .003) & (V.k >= .005)).sum()), "/", int((V.mn >= .003).sum()))
s = V[V.mn >= .003]; v = s["익2손1.509:14"]; print("t", round(v.mean() / v.std() * len(v) ** .5, 2), "월", round(len(s) / 6.7, 1), "번 월별", {k_: g(z_) for k_, z_ in s.groupby([f"{d:%m}" for d in s.d])["익2손1.509:14"]})
n = Y["KORU", "1m"]; t = n[T("2026-12-23", "08:59"):T("2026-12-23", "09:31")]; p = t.o.get(T("2026-12-23", "09:03")); print("오늘 9:00", t.o.get(T("2026-12-23", "09:00")), "9:03", p, "15분까지 최고", f"{t[T('2026-12-23','09:03'):T('2026-12-23','09:15')].h.max()/p-1:+.1%}", "최저", f"{t[T('2026-12-23','09:03'):T('2026-12-23','09:15')].l.min()/p-1:+.1%}", "30분까지 최고", f"{t[T('2026-12-23','09:03'):].h.max()/p-1:+.1%}")
import json, urllib.request
for q in ("SOXX", "SOXL", "SOXS", "%5EIXIC"):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{q}?range=10d&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; c = pd.Series(r["indicators"]["quote"][0]["close"], [f"{z:%m-%d}" for z in pd.to_datetime(r["timestamp"], unit="s")]).dropna(); s4 = c.iloc[-4:].sum(); print(q, c.tail(5).round(2).to_dict(), f"다음 마감 기준 속슬 {.192*s4/.808:.2f} 이하 / SOXS {.21*s4/.79:.2f} 이상" if q == "SOXX" else "")
