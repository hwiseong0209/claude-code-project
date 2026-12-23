"""배운 규칙 추가: 직전 고점 돌파(BOS), 한 번도 안 닿은 오더블럭(fresh). 바탕 = 사용자 승인 모양(tri5)"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri7 as T3, eng as E
T3.LIM["60mx"] = T3.LIM["60m"]
def job(a): D, iv, t, hi = a; r = T3.run(D, iv, t, hi=hi); r["cap"] = hi; return r
if __name__ == "__main__":
    from multiprocessing import Pool
    X = pd.read_pickle(f"{SP}/day/bars5.pkl"); J = []; TK = sorted({t for t, _ in X})
    for t in TK:
        for iv, ru in (("5m", None), ("10m", "10min"), ("15m", "15min"), ("30m", "30min"), ("60mx", "h")): J += [(X[(t, iv)] if ru is None or iv == "60mx" else T3.rs(X[(t, "5m")], ru), iv, t, hi) for hi in (1., 99.)]
    J.sort(key=lambda a: -len(a[0]))
    with Pool(4) as p: x = pd.concat(p.map(job, J, chunksize=1)).reset_index(drop=True)
    x["day"] = [a.date() for a in x.d]; x.to_pickle(f"{SP}/day/les.pkl"); print(len(TK), "종목")
