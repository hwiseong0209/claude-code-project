import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.argv = ["x", SP, "none"]; sys.path.insert(0, f"{SP}/day"); import confree as Z
Y = Z.Y; q = Y[(Y.kind == "털기 없이") & Y.tk.isin(["QQQ", "SPY"])]
for t in ("QQQ", "SPY"):
    for l, c in (("5개 이상", q.cnt >= 5), ("0~4개", q.cnt <= 4)): z = q[(q.tk == t) & c]; print(t, l, "앞해", Z.h(z[z.d < Z.K.CUT], .0001), "| 뒷해", Z.h(z[z.d >= Z.K.CUT], .0001), "| 롱", Z.h(z[z.sd > 0], .0001), "| 숏", Z.h(z[z.sd < 0], .0001))
z = q[q.cnt >= 5]; m = z.d.dt.strftime("%Y-%m"); r = (z.r2 - .0001) * 100; print("달 플러스", (r.groupby(m).sum() > 0).sum(), "/", m.nunique(), "큰 5개 빼면", round(r.sort_values()[:-5].mean(), 3), "손절폭", f"{z.risk.median()*100:.2f}%"); print("개수별", {k: Z.h(q[q.cnt == k], .0001) for k in range(1, 8)})
print("체결 밀림 본주 0.02% 더", Z.h(z, .0003), "| 0.05%", Z.h(z, .0005))
