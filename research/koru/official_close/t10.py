"""같이 오르나 / 산 뒤에 더 오르나. 4월~, 코루 없는 날은 EWY 선물 x3."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/fix/t5.py").read().split("days = [")[0]); print("삼전·닉스 선물 1분 자료", S.index[0], H.index[0])
def at(W, t, lag=5): w = W[t - pd.Timedelta(minutes=lag):t]; return w.c.iloc[-1] if len(w) else np.nan
rows = []; prev = None
for x in [x for x in G.index if x >= pd.Timestamp("2026-03-31").date()]:
    W, mul = (B, 1) if x >= pd.Timestamp("2026-06-23").date() else (E, 3)
    if prev and x >= pd.Timestamp("2026-04-01").date() and len(W[T(x, "09:00"):T(x, "09:30")]) > 20:
        p = {h: W.o.get(T(x, h), np.nan) for h in ("09:00", "09:02", "09:05", "09:15", "09:30")}; c0 = at(W, T(prev, "15:30")); us = at(W, T(x, "05:00") if x < pd.Timestamp("2026-11-02").date() else T(x, "06:00"))
        r = dict(d=x, lo=min(G.삼[x], G.닉[x]), 어제한국종가대비=mul * (p["09:02"] / c0 - 1), 새벽미국종가대비=mul * (p["09:02"] / us - 1), 밤새=mul * (p["09:00"] / c0 - 1), 뒤15=mul * (p["09:15"] / p["09:02"] - 1), 뒤30=mul * (p["09:30"] / p["09:02"] - 1))
        for n, z in (("S", S), ("H", H)): r[n + "15"] = z.o.get(T(x, "09:15"), np.nan) / z.o.get(T(x, "09:02"), np.nan) - 1
        rows.append(r)
    prev = x
R = pd.DataFrame(rows); up = R[R.lo > 0]; pc = lambda v: f"{(v.dropna()>0).mean():.0%}({len(v.dropna())}일) 평균 {v.mean():+.2%}"
for n, q in (("둘 다 올라 출발", up), ("둘 다 +1%↑", R[R.lo >= .01]), ("둘 다 +2%↑", R[R.lo >= .02])):
    print("==", n, len(q)); print("  9:02 코루가 어제 한국 마감 때보다 오름", pc(q.어제한국종가대비), "| 그중 9시 전에 이미 오른 몫", pc(q.밤새)); print("  9:02에 산 뒤 9:15 코루", pc(q.뒤15), "| 9:30", pc(q.뒤30)); print("  9:02 뒤 9:15까지 삼전", pc(q.S15), "닉스", pc(q.H15), "둘 다 더 오름", f"{((q.S15>0)&(q.H15>0))[q.S15.notna()&q.H15.notna()].mean():.0%}")
z = R.dropna(subset=["S15", "H15"]); u = z[(z.S15 > 0) & (z.H15 > 0)]; dn = z[(z.S15 < 0) & (z.H15 < 0)]; print("== 9:02~9:15 같은 시간에: 둘 다 오르는 동안 코루", pc(u.뒤15), "| 둘 다 내리는 동안 코루 오른 비율", pc(dn.뒤15), "| 상관", round(((z.S15 + z.H15) / 2).corr(z.뒤15), 2)); bad = up[up.뒤15 < -.01].sort_values("d"); print("둘 다 올라 출발했는데 9:02→9:15 코루 -1% 넘게 빠진 날", len(bad)); print(bad.tail(8)[["d", "lo", "어제한국종가대비", "뒤15", "S15", "H15"]].assign(**{k: (bad[k] * 100).round(1) for k in ("lo", "어제한국종가대비", "뒤15", "S15", "H15")}).to_string(index=False))
