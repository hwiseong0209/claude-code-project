import sys, numpy as np, pandas as pd; SP = sys.argv[1]; y = pd.read_pickle(f"{SP}/day/part.pkl"); x = pd.read_pickle(f"{SP}/day/les.pkl"); y = y.join(x[["j", "e닿으면", "e종가"]]); y["bosj"] = y.bosj.astype(bool)
def nolap(q):
    keep = []
    for g, z in q.sort_values("j").groupby(["tk", "iv", "sd"]):
        last = -1
        for r in z.itertuples():
            if r.j > last: keep.append(r.Index); last = getattr(r, "_" + str(z.columns.get_loc("e종가") + 1), r.j) if hasattr(r, "_" + str(z.columns.get_loc("e종가") + 1)) else z.loc[r.Index, "e종가"]
    return q.loc[keep]
def g(q, n): v = q[n].astype(float) * 100; d = (v - q["r" + n] * 100).groupby(q.day).mean(); s = v.sort_values(); return f"{(v>0).mean():.0%} {v.mean():+.2f} ({q['r'+n].mean()*100:+.2f}) 익{v[v>0].mean():+.1f} 손{v[v<=0].mean():+.1f} t{d.mean()/d.std()*len(d)**.5:.1f} 상위3빼면{s[:-3].mean():+.2f}"
b = y.trend & (y.cnt >= 3)
for l, q in (("확정 모양", y[y.strict & b]), ("확정+강의 둘 다", y[y.strict & b & y.fresh & y.bosj]), ("붙기만 포함", y[b]), ("넓게 전부", y), ("속슬 넓게", y[y.tk == "SOXL"])):
    q = nolap(q); print("==", l, len(q))
    for n in ("그대로", "절반", "2배", "1배"): print("   ", n, "| 닿으면", g(q, n), "| 종가", g(q, n + "종"))
q = y[(y.tk == "SOXL") & (y.sig == pd.Timestamp("2025-03-12 08:30", tz="America/New_York")) & (y.iv == "10m")]; print((q[["그대로", "그대로종", "절반", "절반종", "2배", "2배종", "1배", "1배종"]] * 100).round(2).to_string())
q = y[(y.tk == "SNDK") & (y.sig == pd.Timestamp("2026-09-01 11:30", tz="America/New_York")) & (y.iv == "15m")]; print((q[["그대로", "그대로종", "절반", "절반종", "2배", "2배종", "1배", "1배종"]] * 100).round(2).to_string())
