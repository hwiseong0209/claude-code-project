import sim_p as sim, pandas as pd, sys
from multiprocessing import Pool
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
def one(a):
    A, k, px = a
    df, ev = sim.run(None) if A is None else sim.run(dict(sym="QID", mode="protect", A=A, k=k, px=px))
    e = df["eq"]
    return A, k, px, len(ev), [st(e, "2010-02-12"), st(e, "2010-02-12", "2017-12-31"), st(e, "2018-01-01"), st(e, "2024-12-01")]
if __name__ == "__main__":
    jobs = [(None, None, None)] + [(A, k, px) for A in (0.03, 0.05, 0.08, 0.12) for k in (0.0, 0.3, 0.5, 0.7) for px in ("open", "close")]
    out = []
    with Pool(8) as P:
        for A, k, px, n, r in P.imap_unordered(one, jobs):
            lab = "v15 그대로" if A is None else f"이익 +{A*100:.0f}% 찍은 뒤 최고 이익의 {k*100:.0f}% 이하로 줄면 {'다음날 낮' if px=='open' else '다음날 종가'} 전량"
            out.append((lab, n, r)); print(f"{lab:45s} {n:3d}번 | 2010~ {r[0][0]:.2f}/{r[0][1]:.0f} | ~2017 {r[1][0]:.2f} | 2018~ {r[2][0]:.2f}/{r[2][1]:.0f} | 최근2년 {r[3][0]:.1f}/{r[3][1]:.0f}", flush=True)
    pd.to_pickle(out, "protect.pkl")
