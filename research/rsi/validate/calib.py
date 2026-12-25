"""F4 보정: 하루 두 점 흉내(old.go)가 진짜 240분봉 규칙보다 얼마나 다르게 나오나. 같은 상품·같은 기간(2024-02~)에서 비교. 흉내 손절을 종가로만 보는 것도 같이."""
import sys, os, json, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X; sys.dont_write_bytecode = True; SP = sys.argv[1]; h = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [h, h + "/../both"]; from core import *; import old; from others import dl
def day(s):
    j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&period1=1262304000&period2=1798300000", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()); return d.dropna()
D = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); TK = ["SOXL", "KORU", "TECL", "TQQQ", "FAS", "TNA", "YINN", "LABU", "NVDL", "TSLL", "UPRO", "SPXL"]
def one(s):
    try: return s, D[s] if s in D else dl(s)[1], day(s)
    except Exception as e: return s, None, repr(e)[:80]
A, B = [], []; Z = list(X(6).map(one, TK))
for s, z, d in Z:
    if z is None: print(s, d); continue
    p = P(z); T = go(p); a = R(T); g = old.go(d); t0 = pd.Timestamp(p.t[30]).normalize(); b = g.r[g.d >= t0].values; g2 = old.go(d.assign(l=np.minimum(d.o, d.c))); b2 = g2.r[g2.d >= t0].values; k = np.where(p.h)[0]; k = k[(k > 30) & (k < p.n - 5)][::3]; rn = R(go(p, ent=k)).mean(); A.append(a); B.append(b); pre = g.r[(g.d < "2024")]; print(f"{s:5s} 진짜 {len(a)}번 승{(a > 0).mean():.0%} {a.mean():+.2%} (아무 때 {rn:+.2%}) | 흉내 {len(b)}번 승{(b > 0).mean():.0%} {b.mean():+.2%} | 흉내(종가 손절) {b2.mean():+.2%} || 2010~2023 흉내 {len(pre)}번 {pre.mean():+.2%}, 종가 손절 {g2.r[g2.d < '2024'].mean():+.2%}")
m = lambda x: np.mean(np.concatenate(x)); print("합 진짜", f"{m(A):+.2%}", "흉내", f"{m(B):+.2%}", "흉내가 낮게 나오는 정도", f"{m(A) - m(B):+.2%}", "| 상품별 차이", [f"{x.mean() - y.mean():+.2%}" for x, y in zip(A, B)])
