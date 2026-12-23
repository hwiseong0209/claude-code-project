import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/quant/src")
import final_engine as E
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/macro"
E.LOADER = lambda t: json.load(open(f"{D}/long_{t}.json"))
m = E.market("IXIC"); E.LOADER = None
k = int((m["idx"] <= "2026-11-27").sum())
m = {kk: (v.iloc[:k] if isinstance(v, pd.Series) else v) for kk, v in m.items()}; m["idx"] = m["idx"][:k]
P, r1, r3, c = m["P"], m["r1"], m["r3"], m["cash"]
PARAMS = dict(instr="tqqq_cash", exec_mode="loc_cash", dist_lag=1, rsi_exit="close")
FEE = 0.001

def sim(w, r):
    """w: 오늘 종가에 정한 비중(0~1) -> 다음 날 수익률 r에 적용, 바꿀 때 수수료"""
    w = w.fillna(0)
    wp = w.shift(1).fillna(0)
    ret = wp * r + (1 - wp) * c - (w - wp).abs() * FEE
    return (1 + ret).cumprod()

rv = r1.rolling(20).std() * np.sqrt(252)
ma200, ma50, ma10 = P.rolling(200).mean(), P.rolling(50).mean(), P.rolling(10).mean()
S = {}
S["나스닥 그냥 보유 (1배)"] = sim(pd.Series(1.0, index=P.index), r1)
S["3배 그냥 보유"] = sim(pd.Series(1.0, index=P.index), r3)
S["1배 · 200일선 위에서만"] = sim((P > ma200).astype(float), r1)
S["3배 · 200일선 위에서만"] = sim((P > ma200).astype(float), r3)
S["1배 · 50일선 위에서만"] = sim((P > ma50).astype(float), r1)
S["3배 · 50일선 위에서만"] = sim((P > ma50).astype(float), r3)
S["1배 · 변동성 목표 20%"] = sim((0.20 / rv).clip(upper=1), r1)
S["3배 · 200일선 위 + 변동성 목표(=v9 상승장 규칙만)"] = sim(((0.6 / rv).clip(upper=3) / 3).where(P > P.rolling(250).mean(), 0), r3)
S["3배 · 50일선 위 + 변동성 목표"] = sim(((0.6 / rv).clip(upper=3) / 3).where(P > ma50, 0), r3)

orig = E.main_target
def scaled(s):
    def f(ind, p):
        return (orig(ind, p) * s).round(1)
    return f
for lab, s, alloc in (("v9 규칙 그대로 (최대 3배)", 1.0, 1.0), ("v9 규칙 · 최대 1배로 축소", 1 / 3, 1 / 3)):
    E.main_target = scaled(s)
    try:
        S[lab] = E.run(m, alloc=alloc, **PARAMS)[0]
    finally:
        E.main_target = orig

def per(eq, a, b):
    e = eq[(eq.index >= a) & (eq.index <= b)]; e = e / e.iloc[0]
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    return (e.iloc[-1] ** (1 / yrs) - 1) * 100, (e / e.cummax() - 1).min() * 100, (e.iloc[-1] - 1) * 100
rows = []
for nm, eq in S.items():
    r = dict(전략=nm)
    _, d, tot = per(eq, "1986-12-31", "1987-12-31"); r["1987년"] = f"{tot:+.0f}% (낙폭 {d:.0f}%)"
    _, d, tot = per(eq, "1987-10-16", "1987-10-30"); r["87.10 폭락 2주"] = f"{tot:+.0f}%"
    cg, d, _ = per(eq, "1986-01-01", "1993-12-31"); r["1986~93"] = f"{cg:+.1f}% / {d:.0f}%"
    cg, d, _ = per(eq, "1994-01-01", "2026-11-27"); r["1994~2026"] = f"{cg:+.1f}% / {d:.0f}%"
    cg, d, _ = per(eq, "1986-01-01", "2026-11-27"); r["1986~2026 전체"] = f"{cg:+.1f}% / {d:.0f}%"
    rows.append(r)
pd.set_option("display.width", 260); pd.set_option("display.max_colwidth", 60)
print("(연복리 / 최대낙폭)  레버리지는 합성 (나스닥 종합 일일수익 x3 - 차입비용 - 보수), 수수료 0.1%")
print(pd.DataFrame(rows).set_index("전략").to_string())
print("나스닥 1987-10-19:", round(r1.loc["1987-10-19"] * 100, 1), "% / 3배:", round(r3.loc["1987-10-19"] * 100, 1), "%")
print("87년 10/16 종가 기준 200일선 위?", bool(P.loc["1987-10-16"] > ma200.loc["1987-10-16"]), " 50일선 위?", bool(P.loc["1987-10-16"] > ma50.loc["1987-10-16"]))
