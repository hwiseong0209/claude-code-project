"""하락장 바닥 반등 전략을 v15/v18 엔진 위에 덮어쓰기(신호 켜진 날만 대체) — 3개 시장, 두 기간"""
import sys, itertools, warnings, pickle, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/bot"); sys.path.insert(0, "/home/user/quant/src")
import final_engine as E, nasdaq_bot as NB
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
FEE = 0.001
def prep(mk):
    m = E.market(mk); eq, info = E.run(m, **NB.PARAMS)
    return dict(m=m, eq=eq, P=m["P"], r3=m["r3"], ri=m["ri"], cv=m["cash"], ma=m["P"].rolling(250).mean())
def signals(P, ma, u, N, g, Hd, K, mild, lag=0):
    """s[j]: j일 종가에 정한 포지션(다음 날 수익에 적용). nan=v15 그대로, 3=TQQQ, -2=QID, 0=현금"""
    p, a = P.to_numpy(), ma.to_numpy(); n = len(p); s = np.full(n, np.nan)
    j = N; state = None
    while j < n:
        if state is None:
            lo_i = j - N + 1 + int(np.argmin(p[j - N + 1:j + 1])); lo = p[lo_i]
            if not np.isnan(a[lo_i]) and lo < a[lo_i] and p[j] >= lo * (1 + u) and lo_i < j and p[j] < a[j] * 1.0 + 1e9:
                gap = lo / a[lo_i] - 1
                state = dict(t=j, lo=lo, deep=gap <= g)
        if state is not None:
            age = j - state["t"]
            if state["deep"]:
                if age < Hd and p[j] > state["lo"]: s[j] = 3
                elif K > 0 and age < Hd + K and p[j] > state["lo"]: s[j] = -2
                else: state = None; j += 1; continue
            else:
                if mild == "defer": state = None; j += 1; continue
                if mild == "ma":
                    if p[j] < a[j] and p[j] > state["lo"]: s[j] = 3
                    else: state = None; j += 1; continue
                else:   # 숫자 = 보유 일수
                    if age < mild and p[j] > state["lo"]: s[j] = 3
                    else: state = None; j += 1; continue
        j += 1
    if lag: s = np.r_[np.full(lag, np.nan), s[:-lag]]
    return s
def hybrid(R, s):
    rv = R["eq"].pct_change().fillna(0).to_numpy(); r3, ri, cv = R["r3"].to_numpy(), R["ri"].to_numpy(), R["cv"].to_numpy()
    out = rv.copy(); prev = np.nan
    for j in range(1, len(rv)):
        x = s[j - 1]
        if np.isnan(x): out[j] = rv[j]
        else: out[j] = r3[j] if x == 3 else (ri[j] * 1.0 if x == -2 else cv[j])
        if not (np.isnan(x) and np.isnan(prev)) and x != prev: out[j] -= FEE
        prev = x
    return pd.Series(np.cumprod(1 + out), index=R["eq"].index)
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
if __name__ == "__main__":
    MK = {mk: prep(mk) for mk in ("NDX", "IXIC", "SPX")}
    pickle.dump({k: dict(eq=v["eq"]) for k, v in MK.items()}, open(f"{D}/v15eng.pkl", "wb"))
    base = {mk: [st(R["eq"], "2002-01-01"), st(R["eq"], "2002-01-01", "2013-12-31"), st(R["eq"], "2014-01-01"), st(R["eq"], "2024-12-01")] for mk, R in MK.items()}
    print("v15/v18 엔진:", " | ".join(f"{mk} 02~ {b[0][0]:.1f}/{b[0][1]:.0f} 02~13 {b[1][0]:.1f} 14~ {b[2][0]:.1f} 최근2년 {b[3][0]:.1f}" for mk, b in base.items()), flush=True)
    rows = []
    grid = list(itertools.product((0.05, 0.08, 0.10), (20, 40), (-0.2, -0.25, -0.3), (5, 7, 10, 15), (0, 5, 10, 20), ("defer", "ma", 40, 60), (0, 1)))
    for u, N, g, Hd, K, mild, lag in grid:
        res = {}
        for mk, R in MK.items():
            e = hybrid(R, signals(R["P"], R["ma"], u, N, g, Hd, K, mild, lag))
            res[mk] = [st(e, "2002-01-01"), st(e, "2002-01-01", "2013-12-31"), st(e, "2014-01-01"), st(e, "2024-12-01")]
        rows.append(dict(u=u, N=N, g=g, Hd=Hd, K=K, mild=mild, lag=lag, **{f"{mk}_{i}": res[mk][i][0] - base[mk][i][0] for mk in MK for i in range(4)},
                         **{f"{mk}_dd": res[mk][0][1] - base[mk][0][1] for mk in MK}))
    df = pd.DataFrame(rows); df.to_pickle(f"{D}/grid.pkl")
    cols = [f"{mk}_{i}" for mk in MK for i in (1, 2)]
    df["min6"] = df[cols].min(axis=1); df["avg02"] = df[[f"{mk}_0" for mk in MK]].mean(axis=1)
    print(f"조합 {len(df)}개 · 3시장×두 기간 모두 +인 것 {int((df.min6 > 0).sum())}개 · 모두 +0.5%p 이상 {int((df.min6 > 0.5).sum())}개")
    print(df.sort_values("min6", ascending=False).head(15).round(2).to_string(index=False))
