import sys, numpy as np, pandas as pd; SP = sys.argv[1]; X = pd.read_pickle(f"{SP}/day/bars5.pkl"); T = ["SOXL", "TQQQ", "QQQ", "NVDA", "AMD", "AVGO", "MU", "SNDK"]
def show(a, b, tk=T):
    print("==", a)
    for t in tk: D = X[(t, "5m")].tz_convert("America/New_York")[a:b]; print("  ", t, " | ".join(f"{i:%H:%M} {r.o:.2f} {r.h:.2f} {r.l:.2f} {r.c:.2f}" for i, r in D.iterrows()))
show("2026-11-19 17:40", "2026-11-19 17:55"); show("2026-03-10 07:50", "2026-03-10 08:05"); show("2025-04-01 07:50", "2025-04-01 08:05", ["SOXL", "QQQ", "NVDA", "AMD", "AVGO"]); show("2025-09-25 07:50", "2025-09-25 08:05", ["SOXL", "QQQ", "NVDA", "AMD", "AVGO"]); show("2026-11-30 18:00", "2026-11-30 18:10", ["AMD", "NVDA", "QQQ"])
# 한 봉만 튀고 바로 돌아온 봉: 앞 봉 종가와 다음 봉 시가 둘 다에서 봉평균 3배 넘게 벗어난 꼬리/종가, 시간대별 비율
R = []
for t in T:
    D = X[(t, "5m")].tz_convert("America/New_York"); a = (D.h - D.l).rolling(20).median().shift(1); hi = np.maximum(D.c.shift(1), D.o.shift(-1)); lo = np.minimum(D.c.shift(1), D.o.shift(-1)); s = ((D.h - hi) > 5 * a) | ((lo - D.l) > 5 * a); h = D.index.strftime("%H:%M"); R.append(pd.DataFrame(dict(t=h, s=s.values)))
R = pd.concat(R); g = R.groupby("t").s.agg(["mean", "size"]); print("튄 봉 비율 상위 시간"); print((g.sort_values("mean", ascending=False).head(12)["mean"] * 100).round(1).to_dict())
m = R.t.values; reg = (m >= "09:30") & (m < "16:00"); print("정규장", f"{R.s[reg].mean():.2%}", "프리", f"{R.s[m < '09:30'].mean():.2%}", "애프터", f"{R.s[m >= '16:00'].mean():.2%}")
