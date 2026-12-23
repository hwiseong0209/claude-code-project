import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.argv = ["x", SP, "none"]; sys.path.insert(0, f"{SP}/day"); import confsum as K
Y = pd.concat([K.Y.assign(g="원래19"), K.prep("new8").assign(g="새8")]); Y[K.F] = Y[K.F].fillna(False).astype(bool); Y["cnt"] = Y[K.S7].sum(axis=1); Y["per"] = np.where(Y.g == "새8", "새8", np.where(Y.d < K.CUT, "앞해", "뒷해"))
def h(z, cost, k3=False):
    k = np.where(z.tk.isin(K.X3), 3, 1) if k3 else 1; r = ((z.r2 * k - cost) * 100).dropna(); 
    if len(r) < 8: return f"{len(r)}번"
    dd = r.groupby(z.d.dt.date.reindex(r.index)).mean(); w, l = r[r > 0], r[r <= 0]; return f"{len(r):4d}번 {len(w)/len(r):3.0%} {w.mean()/-l.mean():.2f}:1 {r.mean():+.3f}% t{dd.mean()/(dd.std()/np.sqrt(len(dd))):+.1f}"
for kd in ("털기 없이", "시간 제한 없음"):
    q = Y[Y.kind == kd]; print("##", kd, "본주 1배, 선물 수준 비용 0.01%")
    for a, b in ((0, 2), (3, 4), (5, 8), (6, 8)): z = q[q.cnt.between(a, b)]; print(f"  {a}~{b}개", " | ".join(f"{p} {h(z[z.per == p], .0001)}" for p in ("앞해", "뒷해", "새8")), "| 합", h(z, .0001))
    z = q[q.tk.isin(["QQQ", "SPY"])]; print("  지수만 0~4개", h(z[z.cnt <= 4], .0001), "| 5개 이상", h(z[z.cnt >= 5], .0001), "| 토스 티큐로", h(z[z.cnt >= 5], .002, True)); r = q.br2 * 100; print("  아무 날(비용 0.01%)", f"{(r - .01).mean():+.3f}%", "손절폭 중간값", f"{q.risk.median()*100:.2f}%")
