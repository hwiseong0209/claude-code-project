import sys, numpy as np, pandas as pd; SP = sys.argv[1]; TK = sys.argv[2].split(",")
def dd(b):
    K = []
    for r in b.sort_values("d").itertuples():
        w = {"15m": 0, "10m": 1, "5m": 2, "30m": 3, "60mx": 4}[r.iv]; o = next((z for z in K if z[5] == r.tk and z[1] == r.sd and abs(z[2] - r.sig) <= pd.Timedelta("40min") and abs(z[3] - r.d) <= pd.Timedelta("60min")), None)
        if o is None: K.append([r.Index, r.sd, r.sig, r.d, w, r.tk])
        elif w < o[4]: o[0], o[4] = r.Index, w
    return b.loc[[z[0] for z in K]]
y = pd.concat([pd.read_pickle(f"{SP}/day/ov4_{t}.pkl") for t in TK]).reset_index(drop=True); y = y[~y.n & (y.cover >= .95)]; y = dd(y); k = np.where(y.tk.isin(["SOXX", "QQQ"]), 3, 1); y["R"] = ((y["깊닿"] + .002) * k - .002) * 100; y["rR"] = ((y["r깊닿"] + .002) * k - .002) * 100; y["rr"] = (y.tp - y.px).abs() / (y.px - y.z1).abs(); y["need"] = 1 / (1 + y.rr); y["u"] = y["깊닿"] / ((y.px - y.z1).abs() / y.px); y["ru"] = y["r깊닿"] / ((y.px - y.z1).abs() / y.px)
def f(b): 
    e = (b.R - b.rR); return f"{len(b):3d}번 승 {(b.R>0).mean():.0%} (손익비상 본전 {b.need.mean():.0%}) 평균 {b.R.mean():+.2f} (아무때 {b.rR.mean():+.2f}, 차이 t {e.mean()/(e.std()/np.sqrt(len(b))):.1f}) 이길때 {b.R[b.R>0].mean():+.1f} 질때 {b.R[b.R<=0].mean():+.1f} 손절폭 단위 {b.u.mean():+.2f} ({b.ru.mean():+.2f})" if len(b) > 1 else f"{len(b)}번"
if __name__ == "__main__":
    for l, m in (("전부", y.R > -99), ("속스만", y.tk == "SOXX"), ("속스 빼고", y.tk != "SOXX"), ("추세", y.trend), ("추세 반대", ~y.trend), ("이어진 캔들", y.full >= .95), ("이어진 캔들+추세", (y.full >= .95) & y.trend), ("오더블럭<=1.5배", y["size"] <= 1.5), ("1.5~3배", (y["size"] > 1.5) & (y["size"] <= 3)), ("3배 넘음", y["size"] > 3), ("<=2배+추세", (y["size"] <= 2) & y.trend), ("앞 1년", y.d < "2025-12-22"), ("최근 1년", y.d >= "2025-12-22")): print(f"{l:12s}", f(y[m]))
    print(y.groupby("tk").R.agg(["size", lambda v: (v > 0).mean(), "mean"]).round(2).to_string())
