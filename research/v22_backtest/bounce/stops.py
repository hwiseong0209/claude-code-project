"""반등 규칙 + 가짜 반등 손절 장치 (나스닥100 엔진 덮어쓰기)"""
import sys, pickle, itertools, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore"); sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce")
import strat, final_engine as E
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
def sig2(P, ma, u, N, g, hold, lag, sdd=None, tD=None, cool=0):
    """sdd: 매수 종가 대비 나스닥100 −sdd 이하 종가면 정리(TQQQ 약 3배 손실). tD: tD일 지나도 매수 종가 아래면 정리. cool: 정리 후 재진입 금지 일수"""
    p, a = P.to_numpy(), ma.to_numpy(); n = len(p); s = np.full(n, np.nan); j = N; state = None; block = -1
    while j < n:
        if state is None and j > block:
            lo_i = j - N + 1 + int(np.argmin(p[j - N + 1:j + 1])); lo = p[lo_i]
            if not np.isnan(a[lo_i]) and lo < a[lo_i] and p[j] >= lo * (1 + u) and lo_i < j and lo / a[lo_i] - 1 > g:
                state = dict(t=j, lo=lo, px=p[j])
        if state is not None:
            age = j - state["t"]; out = age >= hold or p[j] <= state["lo"]
            if sdd is not None and p[j] <= state["px"] * (1 - sdd): out = True
            if tD is not None and age >= tD and p[j] < state["px"]: out = True
            if out: state = None; block = j + cool
            else: s[j] = 3
        j += 1
    if lag: s = np.r_[np.full(lag, np.nan), s[:-lag]]
    return s
if __name__ == "__main__":
    V = pickle.load(open(f"{D}/v15eng.pkl", "rb")); m = E.market("NDX"); P = m["P"]; ma = P.rolling(250).mean()
    R = dict(eq=V["NDX"]["eq"], P=P, r3=m["r3"], ri=m["ri"], cv=m["cash"], ma=ma)
    PER = [("2002-01-01", None), ("2002-01-01", "2013-12-31"), ("2014-01-01", None), ("2024-12-01", None)]
    b = [strat.st(R["eq"], a, c) for a, c in PER]
    rows = []
    for g, sdd, tD, cool in itertools.product((-0.10, -0.15), (None, 0.04, 0.05, 0.07), (None, 5, 10, 15), (0, 20)):
        s = sig2(P, ma, 0.10, 20, g, 40, 1, sdd, tD, cool); e = strat.hybrid(R, s); r = [strat.st(e, a, c) for a, c in PER]
        rows.append(dict(g=g, sdd=sdd, tD=tD, cool=cool, **{f"d{i}": r[i][0] - b[i][0] for i in range(4)}, dd=r[0][1]))
    df = pd.DataFrame(rows); df["min3"] = df[["d1", "d2", "d3"]].min(axis=1)
    pd.to_pickle(df, f"{D}/stops.pkl")
    for g in (-0.10, -0.15):
        print(f"\n바닥 {g*100:.0f}% 이내 · 기준(손절 없음): ", df[(df.g == g) & df.sdd.isna() & df.tD.isna() & (df.cool == 0)][["d0", "d1", "d2", "d3", "dd"]].round(2).to_string(index=False, header=False))
        print(df[df.g == g].sort_values("min3", ascending=False).head(10).round(2).to_string(index=False))
