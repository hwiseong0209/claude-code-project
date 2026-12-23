"""15분 안에 +1%만 먹고 나오기. 9:15 정리, 같은 봉에서 둘 다 닿으면 손절 먼저."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/fix/t5.py").read().split("days = [")[0])
rows = []
for x in [x for x in G.index if x >= pd.Timestamp("2026-04-01").date()]:
    k = day(x, B) if x >= B.index[0].date() else None; k = day(x, yk) if k is None and x >= pd.Timestamp("2026-12-22").date() else k; src = "코루" if k is not None else "EWY3"; w = k if k is not None else day(x, E, 3)
    if w is None: continue
    r = dict(d=x, src=src, lo=min(G.삼[x], G.닉[x]), hi=max(G.삼[x], G.닉[x]), k2=px(w, x, "09:02") / px(w, x, "09:00") - 1)
    for a in ("09:01", "09:02", "09:03"):
        z = w[T(x, a):T(x, "09:15")]; p = z.o.iloc[0]; hit = np.flatnonzero(z.h.values >= p * 1.01); r["닿음" + a] = len(hit) > 0; r["분" + a] = hit[0] if len(hit) else np.nan; r["전저점" + a] = z.l.values[:(hit[0] if len(hit) else len(z))].min() / p - 1 if (hit[0] if len(hit) else 1) else 0.
        for tp in (.01, .015):
            for sl in (.01, .015, .02, .9): r[f"{tp}_{sl}_{a}"] = ex(w, x, a, tp, sl, end="09:14")
    rows.append(r)
R = pd.DataFrame(rows); R.to_pickle(f"{SP}/koru/fix/R7.pkl"); m = R.src == "EWY3"
C = {"아무 날": R.lo > -9, "둘 다 플러스": R.lo > 0, "둘 다 +1%↑": R.lo >= .01, "둘 다 0~2%": (R.lo > 0) & (R.lo < .02), "둘 다 +2%↑": R.lo >= .02, "둘 다 플러스+코루 따라": (R.lo > 0) & (R.k2 >= .002), "둘 다 0~2%+코루 따라": (R.lo > 0) & (R.lo < .02) & (R.k2 >= .002)}
for n, c in C.items():
    q = R[c]; print(f"== {n} {len(q)}일 | 15분 안 +1% 닿음 " + " ".join(f"{a[-2:]}분 {q['닿음'+a].mean():.0%}" for a in ("09:01", "09:02", "09:03")), f"| 닿는 데 {q['분09:02'].median():.0f}분 | 닿기 전 최저 {q['전저점09:02'][q['닿음09:02']].median():+.1%}")
    for a in ("09:01", "09:02", "09:03"): print("  ", a, " | ".join(f"익1손{'없음' if s > .5 else f'{s*100:g}'} {g(q[f'0.01_{s}_{a}'])}" for s in (.01, .015, .02, .9)), "|| 익1.5손1.5", g(q[f"0.015_0.015_{a}"]))
    print("   구간(9:02) 4~6월 익1손1.5", g(R[c & m]["0.01_0.015_09:02"]), "손없음", g(R[c & m]["0.01_0.9_09:02"]), "| 6/22~ 익1손1.5", g(R[c & ~m]["0.01_0.015_09:02"]), "손없음", g(R[c & ~m]["0.01_0.9_09:02"]))
v = R["0.01_0.9_09:02"]; print("손절 없이: 이길 때", f"{v[v>0].mean():+.2%}", "질 때", f"{v[v<=0].mean():+.2%}", "최악 5번", (v.nsmallest(5) * 100).round(1).tolist(), "| -3%보다 크게 잃은 날", int((v < -.03).sum())); L = R[R.d >= pd.Timestamp("2026-12-01").date()]; print("12월", len(L), "일 아무 날", g(L["0.01_0.9_09:02"]), "손1.5", g(L["0.01_0.015_09:02"]), "플러스 출발", g(L["0.01_0.9_09:02"][L.lo > 0]), "월별 손없음 둘 다 플러스", {k: g(z) for k, z in R[R.lo > 0].groupby([f"{x:%y-%m}" for x in R.d[R.lo > 0]])["0.01_0.9_09:02"]})
