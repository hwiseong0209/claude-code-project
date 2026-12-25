"""RSI 규칙을 시장별로. 결과 보기 전 정한 구분: (1) 살 때 기준 = 속스 직전 60거래일 변화 >+10% 상승 / -10~+10% 횡보 / <-10% 하락 (미래 안 봄) (2) 같은 분기 속슬 변화와 규칙 수익"""
import sys, os, json, urllib.request as U, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from both import sim
def y(t): r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=5y&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]; return pd.Series(r["indicators"]["adjclose"][0]["adjclose"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
X, L = y("SOXX"), y("SOXL"); J = pd.read_pickle(f"{SP}/x/J.pkl"); A = sim(J, "A"); f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%} 진 것 {(v <= 0).sum()} 전액복리 {np.prod(1 + v) - 1:+.0%}" if len(v) else "0번"
def lab(d, P, k=60, w=.10):
    ch = P.pct_change(k).shift(1); v = ch.reindex(pd.DatetimeIndex(d).normalize(), method="ffill").values; return np.where(v > w, "상승", np.where(v < -w, "하락", "횡보")), v
for k, w in ((60, .10), (60, .15), (20, .05)):
    g, v = lab(A.d, X, k, w); D = X[X.index >= "2024-12-24"]; gd, _ = lab(D.index, X, k, w); print(f"속스 직전 {k}일 ±{w:.0%}", {q: f"{(gd == q).mean():.0%}" for q in ("상승", "횡보", "하락")}); [print("   ", q, f(A.r[g == q].values), "| 큰 1번 빼면", f"{np.sort(A.r[g == q].values)[:-1].mean():+.2%}" if (g == q).sum() > 1 else "") for q in ("상승", "횡보", "하락")]
q = L[L.index >= "2024-12-20"].resample("QE").last(); x = X[X.index >= "2024-12-20"].resample("QE").last(); print("분기별"); 
for i in range(1, len(q)): p = q.index[i].to_period("Q"); r = A.r[A.d.dt.to_period("Q") == p].values; z = L[(L.index.to_period("Q") == p)]; print("  ", p, f"속슬 {q.iloc[i] / q.iloc[i - 1] - 1:+.0%} 속스 {x.iloc[i] / x.iloc[i - 1] - 1:+.0%} | 규칙 {f(r)}")
print("속슬 고점", L[L.index > "2026-01-01"].max().round(2), L[L.index > "2026-01-01"].idxmax().date(), "7월~지금", f"{L.iloc[-1] / L[:'2026-06-30'].iloc[-1] - 1:+.0%}")
O = pd.read_pickle(f"{SP}/x/others.pkl")[1:]; Y = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); B = []
for t, m in O: c = Y[t].c; c = c.groupby(c.index.tz_localize(None).normalize()).last(); a = m["A"].copy(); a["g"], a["v"] = lab(a.d, c); B.append(a)
B = pd.concat(B); B = B[B.v.notna()]; print("다른 39종목(자기 가격 60일 ±10%)"); [print("   ", k, len(v), f"승 {(v.r > 0).mean():.0%} 평균 {v.r.mean():+.2%}") for k, v in B.groupby("g")]
