"""알림 기준(결과 보기 전): 오르는 쪽 레버리지, 최근 20일 하루 움직임 평균 4% 이상, 5일 평균 거래대금이 속슬의 50% 이상이면 알림(100% 넘으면 한 번 더). 30% 아래로 내려가면 다시 셈. 인버스는 규칙이 안 통해서 뺌.
그리고 그런 종목에서 속슬 RSI 규칙(지금 봇)이 통했나: 알림 상태일 때 산 것 vs 아닐 때 산 것. 60분봉 2024-02~."""
import sys, os, re, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; R = "/home/user/claude-code-project/research"; sys.path[:0] = [f"{R}/rsi/validate"]; from early_tp import *
V, C, N = pd.read_pickle(f"{SP}/hot/v.pkl"); bear = re.compile(r"bear|short|inverse|-[123]x|vix", re.I); BE = {"TZA", "SQQQ", "SOXS", "UVXY", "UVIX", "SPXS", "SPXU", "FAZ", "LABD", "QID", "SDS", "NVD", "NVDQ", "TSLQ", "TSLZ", "TSLS", "MSTZ", "KOLD", "SCO", "ZSL", "GLL", "DUST", "JDST", "YANG", "TECS", "ERY", "DRIP", "SDOW", "SRTY", "TMV", "EDZ", "HIBS", "WEBS", "FNGD", "BERZ", "DRV"}
up = [s for s in V if s != "SOXL" and s not in BE and not bear.search(N[s])]; F, W = V.rolling(5, min_periods=3).mean(), V.rolling(20, min_periods=10).mean(); mv = C.pct_change(fill_method=None).abs().rolling(20, min_periods=10).mean(); Q = F.div(F.SOXL, axis=0); Q20 = W.div(W.SOXL, axis=0); E = []; HOT = {}
for s in up:
    on = False; full = False; h = []
    for d, q, m in zip(Q.index, Q[s].values, mv[s].values):
        if not on and q >= .5 and m >= .04: on, full = True, q >= 1; E.append((d, s, "50%" if q < 1 else "100%", q, m))
        elif on and not full and q >= 1: full = True; E.append((d, s, "100%", q, m))
        elif on and q < .3: on = False
        h.append(on)
    HOT[s] = pd.Series(h, Q.index)
E = pd.DataFrame(E, columns="d s k q m".split()); e = E[E.d >= "2021-12-24"]; print("오르는 쪽", len(up), "| 5년 알림", len(e), e.groupby(e.d.dt.year).size().to_dict()); print(e.assign(d=e.d.dt.date, q=e.q.round(2), m=e.m.round(3)).to_string(index=False))
for s in ("TSLL", "NVDL", "AGQ"): a = Q20[s]; f = a[a >= .5]; print(s, "20일 평균 50% 넘은 날", f.index[0].date() if len(f) else None, "| 알림", [str(x.date()) for x in e.d[e.s == s]][:4])
print("지금 켜져 있는 것", [(s, f"{Q[s].iloc[-1]:.0%}") for s in up if HOT[s].iloc[-1]], "| 다음 순위", [(s, f"{Q[s].iloc[-1]:.0%}", f"{mv[s].iloc[-1]:.1%}") for s in Q[up].iloc[-1].sort_values(ascending=False).index[:6]])
T = sorted({s for s in up if HOT[s]["2024-02-01":].any()} | {"KORU"})
with X(4) as p: P2 = {s: q for s, q in p.map(one, T) if q is not None}
hot, cold = [], []
for s, q in P2.items():
    g = g3(q, 40, None, 1, 26); h = HOT[s].reindex(pd.DatetimeIndex(g.d).normalize(), method="ffill").fillna(False).values.astype(bool); hot.append(g.r[h]); cold.append(g.r[~h]); print(f"  {s:5s} 몰렸을 때 {int(h.sum())}번 {g.r[h].mean() if h.any() else 0:+.2%} | 아닐 때 {int((~h).sum())}번 {g.r[~h].mean():+.2%}")
f = lambda x: f"{len(x)}번 승 {(x > 0).mean():.0%} 평균 {x.mean():+.2%} 최악 {x.min():+.0%}"; print("합: 몰렸을 때", f(pd.concat(hot)), "| 아닐 때", f(pd.concat(cold)))
