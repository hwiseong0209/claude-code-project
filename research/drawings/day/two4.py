"""몸통이 몸통을 완전히 감싼 오더블럭만(추세+같은 색+진짜 겹침+오더블럭<=FVG)을 2년치 5종목으로 다시. 같은 코드(tri3.run)"""
import sys, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri4 as T3, eng as E
def job(a): D, iv, t, hi = a; r = T3.run(D, iv, t, hi=hi); r["cap"] = hi; return r
if __name__ == "__main__":
    from multiprocessing import Pool
    X = pd.read_pickle(f"{SP}/day/bars5.pkl"); J = []
    for t in ("SOXL", "MU", "SNDK", "TQQQ", "QQQ"):
        for iv, ru in (("5m", None), ("10m", "10min"), ("15m", "15min"), ("30m", "30min"), ("60m", "h")): D = X[(t, iv)] if iv in ("5m", "60m") else T3.rs(X[(t, "5m")], ru); J += [(D, iv, t, hi) for hi in (1., 99)]
    J.sort(key=lambda a: -len(a[0]))
    with Pool(4) as p: x = pd.concat(p.map(job, J, chunksize=1)).reset_index(drop=True)
    x["day"] = [a.date() for a in x.d]; x.to_pickle(f"{SP}/day/two4.pkl"); T = ("닿으면", "종가"); y = x[x.touch & (x.cnt >= 3)]
    for l, q in (("크기 제한, 추세+같은색+겹침", y[(y.cap == 1) & y.trend & y.three & y.strict]), ("   같은 조건, 지난번 본 석 달 이전만", y[(y.cap == 1) & y.trend & y.three & y.strict & (y.d < "2026-09-29")]), ("크기 제한 없음, 추세+같은색+겹침", y[(y.cap == 99) & y.trend & y.three & y.strict]), ("크기 제한, 추세+같은색", y[(y.cap == 1) & y.trend & y.three]), ("크기 제한, 추세", y[(y.cap == 1) & y.trend]), ("크기 제한, 추세 반대", y[(y.cap == 1) & ~y.trend]), ("지지저항 없음, 추세", x[x.touch & (x.cnt < 3) & (x.cap == 1) & x.trend])):
        q = q.reset_index(drop=True); print(l, E.g(q, T)); 
        if "이전" in l or l.startswith("크기 제한, 추세+같은색+"): print("     봉별", {iv: E.g(q[q.iv == iv].reset_index(drop=True), ("종가",)) for iv in ("5m", "10m", "15m", "30m", "60m")}); print("     속슬", E.g(q[q.tk == "SOXL"].reset_index(drop=True), T))
