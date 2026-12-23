"""국룰 결과를 우리 전략(v18 엔진, 나스닥100)에 덮어써 보기: 반등장 3일+ 연속상승이 끝난 걸 확인한 날(다음날 하락 종가) 기준, 하루 늦게(LOC) 실행.
 A 약한 반등(RSI<50 또는 250선 -20%↓)이면 H일 현금/QID,  B 5일+ 연속상승이면 H일 TQQQ"""
import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"; sys.path.insert(0, D)
from strat import prep, hybrid, st
from swings import zigzag
from rhythm2 import rsi
R = prep("NDX"); P = R["P"]; v = P.to_numpy(); n = len(v); r = P.pct_change().fillna(0).to_numpy()
ma = P.rolling(250).mean().to_numpy(); RS = rsi(P).to_numpy()
reb = np.zeros(n, bool)
for i0, tp in zigzag(P, 0.08):
    if tp != "L" or np.isnan(ma[i0]) or v[i0] >= ma[i0]: continue
    c = next((j for j in range(i0 + 1, min(i0 + 61, n)) if v[j] >= v[i0] * 1.08), None)
    if c is not None: reb[c:min(i0 + 61, n)] = True
ends = []; k = 0
for i in range(1, n - 1):
    k = k + 1 if r[i] > 0 else 0
    if k >= 3 and r[i + 1] <= 0 and reb[i]: ends.append((i, k))
def sig(kind, H, x):
    s = np.full(n, np.nan)
    for i, kk in ends:
        weak = RS[i] < 50 or v[i] / ma[i] - 1 < -0.20
        if (kind == "A" and weak) or (kind == "B" and kk >= 5): s[i + 1:min(i + 1 + H, n)] = x
    return np.r_[np.nan, s[:-1]]                          # 하루 늦게 (토스 LOC)
PER = (("2002-01-01", None, "02~"), ("2010-01-01", None, "10~"), ("2010-01-01", "2017-12-31", "10~17"), ("2018-01-01", None, "18~"), ("2024-12-01", None, "최근2년"))
def row(e): return [st(e, a, b) for a, b, _ in PER]
base = row(R["eq"])
print("v18 엔진:", " ".join(f"{l} {c:.1f}" for (_, _, l), (c, _) in zip(PER, base)), f"낙폭02~ {base[0][1]:.1f}")
print("2002~ 발동 수: A", sum(1 for i, _ in ends if P.index[i] >= pd.Timestamp('2002') and (RS[i] < 50 or v[i]/ma[i]-1 < -0.2)), " B", sum(1 for i, kk in ends if P.index[i] >= pd.Timestamp('2002') and kk >= 5))
for kind, xs in (("A", ((0, "현금"), (-2, "QID"))), ("B", ((3, "TQQQ"),))):
    for x, xl in xs:
        for H in (5, 10, 20):
            e = hybrid(R, sig(kind, H, x)); rr = row(e)
            print(f"{kind} {xl:4s} {H:2d}일: " + " ".join(f"{l} {c - b[0]:+.2f}" for (_, _, l), (c, _), b in zip(PER, rr, base)) + f" | 낙폭02~ {rr[0][1] - base[0][1]:+.1f}")
