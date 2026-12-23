import sim_c as sim, pandas as pd
from multiprocessing import Pool
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
def one(a):
    X, px = a
    df, ev = sim.run(None) if X is None else sim.run(dict(sym="QID", ladder=[(X, 1.0)], basis="day", trig="qqq", px=px))
    e = df["eq"]; r = [st(e, "2010-02-12"), st(e, "2014-01-01"), st(e, "2018-01-01")]
    return X, px, len(ev), r
if __name__ == "__main__":
    jobs = [(x, p) for x in (0.048,) for p in ("open", "close")]
    with Pool(5) as P:
        for X, px, n, r in P.map(one, jobs):
            lab = "v15 그대로" if X is None else f"QID 시가 +{X*100:.1f}% 이상이면 {'시가(지금)' if px=='open' else '그날 종가'}에 전량 매도"
            print(f"{lab:32s} {n:3d}번 | 2010~ {r[0][0]:.2f}%/{r[0][1]:.1f}% | 2014~ {r[1][0]:.2f}%/{r[1][1]:.1f}% | 2018~ {r[2][0]:.2f}%/{r[2][1]:.1f}%", flush=True)
