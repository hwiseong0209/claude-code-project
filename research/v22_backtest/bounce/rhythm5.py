"""'3일+ 상승 뒤 m일 하락하면 산다'를 v18 엔진(나스닥100)에 덮어쓰기: lag0 = 그날 조건부 LOC(어제 종가 이하일 때만 체결), lag1 = 다음날 LOC"""
import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"; sys.path.insert(0, D)
from strat import prep, hybrid, st
from swings import zigzag
R = prep("NDX"); P = R["P"]; v = P.to_numpy(); n = len(v); r = P.pct_change().fillna(0).to_numpy(); ma = P.rolling(250).mean().to_numpy()
reb = np.zeros(n, bool)
for i0, tp in zigzag(P, 0.08):
    if tp != "L" or np.isnan(ma[i0]) or v[i0] >= ma[i0]: continue
    c = next((j for j in range(i0 + 1, min(i0 + 61, n)) if v[j] >= v[i0] * 1.08), None)
    if c is not None: reb[c:min(i0 + 61, n)] = True
PER = (("2002-01-01", None, "02~"), ("2010-01-01", None, "10~"), ("2010-01-01", "2017-12-31", "10~17"), ("2018-01-01", None, "18~"), ("2024-12-01", None, "최근2년"))
row = lambda e: [st(e, a, b) for a, b, _ in PER]; base = row(R["eq"])
for scope in ("반등장", "전체"):
    for m in (1, 2, 3):
        for H in (1, 3, 5):
            for lag in (0, 1):
                s = np.full(n, np.nan); k = 0; cnt = 0
                for i in range(1, n - 1):
                    k = k + 1 if r[i] > 0 else 0
                    if k >= 3 and r[i + 1] <= 0 and (reb[i] or scope == "전체"):
                        j = i + m
                        if j < n and all(r[i + 1:j + 1] <= 0):
                            s[j:min(j + H, n)] = 3; cnt += P.index[j] >= pd.Timestamp("2002")
                if lag: s = np.r_[np.nan, s[:-1]]
                rr = row(hybrid(R, s))
                print(f"{scope} 하락{m}일 뒤 {H}일 TQQQ lag{lag} ({cnt}번): " + " ".join(f"{l} {c - b[0]:+.2f}" for (_, _, l), (c, _), b in zip(PER, rr, base)) + f" | 낙폭 {rr[0][1] - base[0][1]:+.1f}")
