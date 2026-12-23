"""한 번 3% 노리기, 주 1회쯤 나오는 조건. 같은 봉에서 둘 다 닿으면 손절 먼저."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/fix/t5.py").read().split("days = [")[0])
rows = []
for x in [x for x in G.index if x >= pd.Timestamp("2026-04-01").date()]:
    k = day(x, B) if x >= B.index[0].date() else None; k = day(x, yk) if k is None and x >= pd.Timestamp("2026-12-22").date() else k; src = "코루" if k is not None else "EWY3"; w = k if k is not None else day(x, E, 3)
    if w is None: continue
    r = dict(d=x, src=src, lo=min(G.삼[x], G.닉[x]), hi=max(G.삼[x], G.닉[x]), k2=px(w, x, "09:02") / px(w, x, "09:00") - 1, k5=px(w, x, "09:05") / px(w, x, "09:00") - 1)
    for a in ("09:02", "09:05"):
        z = w[T(x, a):T(x, "09:29")]; r["m" + a] = z.h.max() / z.o.iloc[0] - 1
        for e in ("09:14", "09:29", "09:59"):
            for sl in (.015, .02, .03): r[f"{sl}_{e}_{a}"] = ex(w, x, a, .03, sl, end=e)
    rows.append(r)
R = pd.DataFrame(rows); R.to_pickle(f"{SP}/koru/fix/R8.pkl"); m = R.src == "EWY3"; mon = 8.75
C = {"아무 날": (R.lo > -9, "09:02"), "둘 다 0~2% 출발": ((R.lo > 0) & (R.lo < .02), "09:02"), "둘 다 플러스+코루 따라": ((R.lo > 0) & (R.k2 >= .002), "09:02"), "거꾸로: 둘 다 -1%↓+코루↓": ((R.hi <= -.01) & (R.k2 <= -.002), "09:02"), "둘 다 -1%↓ 전부": (R.hi <= -.01, "09:02"), "코루 9:05까지 -1.5%↓": (R.k5 <= -.015, "09:05"), "아무 날(9:05)": (R.lo > -9, "09:05")}
for n, (c, a) in C.items():
    q = R[c]; print(f"== {n} 월 {len(q)/mon:.1f}번 | 9:30까지 +3% 닿음 {(q['m'+a]>=.03).mean():.0%}")
    for e in ("09:14", "09:29", "09:59"): print("   ", {"09:14": "9:15", "09:29": "9:30", "09:59": "10:00"}[e], "정리", " | ".join(f"손{s*100:g} {g(q[f'{s}_{e}_{a}'])} (4~6월 {g(R[c & m][f'{s}_{e}_{a}'])} / 뒤 {g(R[c & ~m][f'{s}_{e}_{a}'])})" for s in (.015, .02, .03)))
