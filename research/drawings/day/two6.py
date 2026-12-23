"""정석 오더블럭으로 전부 다시. 봉 5·10·15·30·60분(장외 포함) 2년. 진입 = 겹친 곳 위(붙기만 해도), 손절 = 오더블럭 저점"""
import sys, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri6 as T3, eng as E
T3.LIM["60mx"] = T3.LIM["60m"]
def job(a):
    D, iv, t, hi, sw = a; T3.SWEEP = sw; r = T3.run(D, iv, t, hi=hi, ming=.3); r["cap"] = hi; r["sweep"] = sw; return r
if __name__ == "__main__":
    from multiprocessing import Pool
    X = pd.read_pickle(f"{SP}/day/bars5.pkl"); J = []; TK = sorted({t for t, _ in X})
    for t in TK:
        for iv, ru in (("5m", None), ("10m", "10min"), ("15m", "15min"), ("30m", "30min"), ("60mx", "h")): D = X[(t, iv)] if ru is None or iv == "60mx" else T3.rs(X[(t, "5m")], ru); J += [(D, iv, t, 99., sw) for sw in (True, False)]
    J.sort(key=lambda a: -len(a[0]))
    with Pool(4) as p: x = pd.concat(p.map(job, J, chunksize=1)).reset_index(drop=True)
    x["day"] = [a.date() for a in x.d]; x.to_pickle(f"{SP}/day/two6.pkl"); T = ("닿으면", "종가"); print(TK)
    for sw in (True, False):
        y = x[x.touch & (x.sweep == sw)]; print("######", "정석 셋 다" if sw else "저점 깨기 빼고")
        for l, q in (("전부", y), ("지지저항", y[y.cnt >= 3]), ("지지저항+추세", y[(y.cnt >= 3) & y.trend]), ("지지저항+추세+같은색", y[(y.cnt >= 3) & y.trend & y.three]), ("지지저항+추세+FVG 이하", y[(y.cnt >= 3) & y.trend & (y["size"] <= 1)]), ("지지저항+추세+FVG 이하+틈 0.7", y[(y.cnt >= 3) & y.trend & (y["size"] <= 1) & (y.gap >= .7)]), ("지지저항 추세반대", y[(y.cnt >= 3) & ~y.trend]), ("속슬 지지저항", y[(y.cnt >= 3) & (y.tk == "SOXL")]), ("속슬 지지저항+추세", y[(y.cnt >= 3) & (y.tk == "SOXL") & y.trend])): print(l, E.g(q.reset_index(drop=True), T))
        q = y[(y.cnt >= 3) & y.trend]; print("   봉별", {iv: E.g(q[q.iv == iv].reset_index(drop=True), ("종가",)) for iv in ("5m", "10m", "15m", "30m", "60mx")})
