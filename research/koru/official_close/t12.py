"""9:03에 삼전·닉스 둘 다 전날보다 +1.5% 이상이면 코루 매수."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/fix/t5.py").read().split("days = [")[0]); rows = []; EX = {"익1손1": (.01, .01), "익1손1.5": (.01, .015), "익2손1.5": (.02, .015), "익3손2": (.03, .02)}
for x in [x for x in G.index if x >= pd.Timestamp("2026-04-01").date()]:
    k = day(x, B) if x >= B.index[0].date() else None; k = day(x, yk) if k is None and x >= pd.Timestamp("2026-12-22").date() else k; w = k if k is not None else day(x, E, 3)
    if w is None: continue
    for a in ("09:02", "09:03", "09:05"):
        q = np.array([Z_.o.get(T(x, a), np.nan) / Z_.o.get(T(x, "09:00"), np.nan) - 1 for Z_ in (S, H)]); gp = np.array([G.삼[x], G.닉[x]]); now = (1 + gp) * (1 + q) - 1
        r = dict(d=x, a=a, gap=gp.min(), now=now.min(), mn=q.min(), mx=q.max(), k=px(w, x, a) / px(w, x, "09:00") - 1); z = w[T(x, a):T(x, "09:14")]; r["hi"] = z.h.max() / z.o.iloc[0] - 1; r["lw"] = z.l.min() / z.o.iloc[0] - 1
        for e in ("09:14", "09:29"):
            for n, (tp, sl) in EX.items(): r[n + e] = ex(w, x, a, tp, sl, end=e)
        rows.append(r)
R = pd.DataFrame(rows); R.to_pickle(f"{SP}/koru/fix/R12.pkl"); V = R[(R.a == "09:03") & R.now.notna()]; mid = V.d.iloc[len(V) // 2]
def show(n, q):
    print(f"== {n} {len(q)}일 | 탈 때 코루 9시보다 {q.k.mean():+.2%} | 15분까지 +1% 닿음 {(q.hi>=.01).mean():.0%} -1.5% 닿음 {(q.lw<=-.015).mean():.0%}")
    for e in ("09:14", "09:29"): print("    ", "9:15" if e == "09:14" else "9:30", " | ".join(f"{m} {g(q[m+e])}" for m in EX))
    print("     앞/뒤 절반 익1손1.5", g(q[q.d < mid]["익1손1.509:14"]), "/", g(q[q.d >= mid]["익1손1.509:14"]), " 익2손1.5", g(q[q.d < mid]["익2손1.509:14"]), "/", g(q[q.d >= mid]["익2손1.509:14"]))
c = V.now >= .015; show("9:03에 둘 다 전날보다 +1.5%↑", V[c]); show("  〃 9시 이후에도 둘 다 오르는 중(>0)", V[c & (V.mn > 0)]); show("  〃 둘 다 +0.3%↑ 오르는 중", V[c & (V.mn >= .003)]); show("  〃 하나라도 9시보다 내림", V[c & (V.mn <= 0)]); show("전날보다 1.5% 미만인데 9시 이후 둘 다 +0.3%↑", V[(V.now < .015) & (V.mn >= .003)]); show("9시 시가보다 둘 다 +1.5%↑", V[V.mn >= .015])
for t in (.01, .02, .03, .05): q = V[(V.now >= t) & (V.mn > 0)]; print(f"  기준 {t:.0%} & 오르는 중: 익1손1.5 {g(q['익1손1.509:14'])} 익2손1.5 {g(q['익2손1.509:14'])}")
print("다른 시각(+1.5%↑ & 오르는 중)", {a: (g(z["익1손1.509:14"]), g(z["익2손1.509:14"])) for a, z in R[(R.now >= .015) & (R.mn > 0)].groupby("a")})
m = (R.a == "09:03") & (R.d < pd.Timestamp("2026-06-02").date()) & (R.gap >= .015); print("4~5월 출발 +1.5%↑", g(R[m]["익1손1.509:14"]), g(R[m]["익2손1.509:14"]), "| 코루도 9:03까지 오름", g(R[m & (R.k > 0)]["익1손1.509:14"]), g(R[m & (R.k > 0)]["익2손1.509:14"]))
s = V[c & (V.mn > 0)]; v = s["익1손1.509:14"]; print("t", round(v.mean() / v.std() * len(v) ** .5, 2) if len(v) > 2 else ""); print(s[["d", "now", "mn", "k", "hi", "lw", "익1손1.509:14", "익2손1.509:14"]].assign(**{k_: (s[k_] * 100).round(1) for k_ in ("now", "mn", "k", "hi", "lw", "익1손1.509:14", "익2손1.509:14")}).to_string(index=False))
n = Y["005930.KS", "1m"] if ("005930.KS", "1m") in Y else None
for t_ in ("005930.KS", "000660.KS"):
    try: d = Y[t_, "1m"]; pc = Y[t_, "60m"].c; pc = pc[pc.index < T("2026-12-23", "00:00")].iloc[-1]; print("오늘 9:03", t_, f"{d.o.get(T('2026-12-23', '09:03'))/pc-1:+.1%}", "9:00", f"{d.o.get(T('2026-12-23', '09:00'))/pc-1:+.1%}")
    except Exception as e_: print(t_, "오늘 자료 없음", str(e_)[:40])
