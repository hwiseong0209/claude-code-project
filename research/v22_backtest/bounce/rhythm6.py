"""후보 '반등장: 3일+ 상승 뒤 2일 하락 → H일 TQQQ' 튼튼한지: 이웃 조건, 나스닥종합 엔진, 사건별 기여(연도), 반등 규칙(g-15%) 구간과 겹침"""
import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"; sys.path.insert(0, D); sys.path.insert(0, D + "/eng")
from strat import prep, hybrid, st
from swings import zigzag
import final_engine as EB
PER = (("2002-01-01", None, "02~"), ("2010-01-01", None, "10~"), ("2010-01-01", "2017-12-31", "10~17"), ("2018-01-01", None, "18~"), ("2024-12-01", None, "최근2년"))
def setup(mk):
    R = prep(mk); P = R["P"]; v = P.to_numpy(); n = len(v); r = P.pct_change().fillna(0).to_numpy(); ma = P.rolling(250).mean().to_numpy()
    reb = np.zeros(n, bool)
    for i0, tp in zigzag(P, 0.08):
        if tp != "L" or np.isnan(ma[i0]) or v[i0] >= ma[i0]: continue
        c = next((j for j in range(i0 + 1, min(i0 + 61, n)) if v[j] >= v[i0] * 1.08), None)
        if c is not None: reb[c:min(i0 + 61, n)] = True
    return R, P, v, n, r, reb
def sig(n, r, reb, K, m, H, lag, mask=None):
    s = np.full(n, np.nan); k = 0; ev = []
    for i in range(1, n - 1):
        k = k + 1 if r[i] > 0 else 0
        if k >= K and r[i + 1] <= 0 and reb[i]:
            j = i + m
            if j < n and all(r[i + 1:j + 1] <= 0) and (j + 1 >= n or True):
                if m < 5 and j + 1 < n and False: pass
                s[j:min(j + H, n)] = 3; ev.append(j)
    if lag: s = np.r_[np.nan, s[:-1]]
    if mask is not None: s[mask] = np.nan
    return s, ev
for mk in ("NDX", "IXIC"):
    R, P, v, n, r, reb = setup(mk); base = [st(R["eq"], a, b) for a, b, _ in PER]
    print(f"\n==== {mk} 엔진 기준: " + " ".join(f"{l} {c:.1f}" for (_, _, l), (c, _) in zip(PER, base)))
    for K in (2, 3, 4):
        for m in (2, 3):
            for H in (3, 5, 7, 10):
                s, ev = sig(n, r, reb, K, m, H, 1)
                rr = [st(hybrid(R, s), a, b) for a, b, _ in PER]
                d = [c - b[0] for (c, _), b in zip(rr, base)]
                print(f" {K}일+상승 → 하락{m}일 → {H:2d}일 TQQQ (lag1, {sum(P.index[j] >= pd.Timestamp('2002') for j in ev)}번): " + " ".join(f"{l} {x:+.2f}" for (_, _, l), x in zip(PER, d)) + f" | 낙폭 {rr[0][1] - base[0][1]:+.1f}" + ("  ★전부+" if min(d) > 0 else ""))
# 사건별 기여 (NDX, K3 m2 H5 lag1)
R, P, v, n, r, reb = setup("NDX")
s, ev = sig(n, r, reb, 3, 2, 5, 1)
rv = R["eq"].pct_change().fillna(0).to_numpy(); r3 = R["r3"].to_numpy()
rows = []
for j in ev:
    if P.index[j] < pd.Timestamp("2002"): continue
    a, b = j + 2, min(j + 7, n)                          # lag1: s[j+1..j+5] → 수익 j+2..j+6
    rows.append(dict(date=P.index[j].date(), tq=np.prod(1 + r3[a:b]) - 1, eng=np.prod(1 + rv[a:b]) - 1))
E_ = pd.DataFrame(rows); E_["diff"] = E_.tq - E_.eng
print("\n사건별(2002~):", len(E_), "번, 이긴 비율", f"{(E_['diff']>0).mean()*100:.0f}%", "차이 중앙", f"{E_['diff'].median()*100:+.1f}%", "평균", f"{E_['diff'].mean()*100:+.1f}%")
E_["yr"] = pd.to_datetime(E_.date).dt.year
print((E_.groupby("yr")["diff"].agg(["size", "sum"]).assign(sum=lambda x: (x["sum"] * 100).round(1))).T.to_string())
print("가장 큰 5개:", E_.nlargest(5, "diff")[["date", "diff"]].assign(diff=lambda x: (x["diff"]*100).round(1)).to_string(index=False))
print("가장 나쁜 5개:", E_.nsmallest(5, "diff")[["date", "diff"]].assign(diff=lambda x: (x["diff"]*100).round(1)).to_string(index=False))
# 반등 규칙(g-15%) 구간과 겹침
bon = EB.bounce_signal(v, dict(u=0.10, N=20, g=-0.15, hold=40, lag=1))
print("반등 규칙 켜진 날과 겹치는 사건:", sum(bool(bon[j]) for j in ev if P.index[j] >= pd.Timestamp('2002')), "/", len(E_))
s2, _ = sig(n, r, reb, 3, 2, 5, 1, mask=bon.astype(bool))
base = [st(R["eq"], a, b) for a, b, _ in PER]; rr = [st(hybrid(R, s2), a, b) for a, b, _ in PER]
print("반등 규칙 구간 빼고:", " ".join(f"{l} {c - b[0]:+.2f}" for (_, _, l), (c, _), b in zip(PER, rr, base)))
