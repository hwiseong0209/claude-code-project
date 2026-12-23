"""사용자가 좋다고 한 네 장의 기준: 몸통이 몸통을 완전히 감쌈 + 왼쪽 몸통이 눈에 보임(평소 캔들의 35%) + 오더블럭<=FVG + 진짜 겹침 + 지지저항 + 추세. (색 3개는 조건 아님: 3번 그림이 색 다름)"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri5 as T3, eng as E
T3.LIM["60mx"] = T3.LIM["60m"]
def job(a): D, iv, t = a; r = T3.run(D, iv, t, hi=1.); return r
if __name__ == "__main__":
    from multiprocessing import Pool
    X = pd.read_pickle(f"{SP}/day/bars5.pkl"); J = []
    for t in sorted({t for t, _ in X}):
        for iv, ru in (("5m", None), ("10m", "10min"), ("15m", "15min"), ("30m", "30min"), ("60mx", "h")): J.append((X[(t, iv)] if ru is None or iv == "60mx" else T3.rs(X[(t, "5m")], ru), iv, t))
    J.sort(key=lambda a: -len(a[0]))
    with Pool(4) as p: x = pd.concat(p.map(job, J, chunksize=1)).reset_index(drop=True)
    x["day"] = [a.date() for a in x.d]; x.to_pickle(f"{SP}/day/fin.pkl"); T = ("닿으면", "종가"); y = x[x.touch & (x.cnt >= 3)]
    for l, q in (("네 장 기준", y[y.trend & y.strict]), ("  속슬", y[y.trend & y.strict & (y.tk == "SOXL")]), ("  속슬 말고", y[y.trend & y.strict & (y.tk != "SOXL")]), ("  롱", y[y.trend & y.strict & (y.sd == 1)]), ("  숏", y[y.trend & y.strict & (y.sd == -1)]), ("겹치지 않고 붙기만", y[y.trend & ~y.strict]), ("추세 반대", y[~y.trend & y.strict]), ("지지저항 없음", x[x.touch & (x.cnt < 3) & x.trend & x.strict])): q = q.reset_index(drop=True); w = E.nolap(q, "닿으면")["닿으면"].sort_values() * 100; print(l, E.g(q, T), "상위3 빼면", round(w[:-3].mean(), 2))
    q = y[y.trend & y.strict]; print("   봉별", {iv: E.g(q[q.iv == iv].reset_index(drop=True), ("닿으면",)) for iv in ("5m", "10m", "15m", "30m", "60mx")})
    for iv, t in (("15m", "2025-09-24 11:45"), ("5m", "2025-12-10 14:00"), ("30m", "2025-08-11 08:00"), ("5m", "2026-07-14 07:10")):
        r = x[(x.tk == "SOXL") & (x.iv == iv) & (x.sig == pd.Timestamp(t, tz="America/New_York"))].iloc[0]; D = X[("SOXL", "5m")] if iv == "5m" else T3.rs(X[("SOXL", "5m")], iv[:-1] + "min"); a, b = D.iloc[int(r.k)], D.iloc[int(r.m)]; s = r.sd
        print(iv, t, "종가가 앞 캔들 끝 넘음", (b.c > a.h) if s > 0 else (b.c < a.l), "앞 캔들 반대 끝 깸", (b.l < a.l) if s > 0 else (b.h > a.h), "색", r.three)
