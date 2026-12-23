import sys, io, contextlib, runpy, numpy as np, pandas as pd
SP = sys.argv[1]; sys.argv = ["flip.py", SP, "0.001"]
with contextlib.redirect_stdout(io.StringIO()): g = runpy.run_path(f"{SP}/tp/flip.py")
R, C, D, TQ, dates, le, B, H, L = (g[k] for k in ("R", "C", "D", "TQ", "dates", "long_exit", "B", "H", "L"))
R = R[(R.buf == 0.01) & (R.d0 >= "2000")]
pd.set_option("display.width", 220)
x = R[R.rule.isin(["보유", "전고점"]) & R.lg.notna()].pivot_table(index=["type", "db"], columns="rule", values="lg").join(R[(R.rule == "보유") & R.lg.notna()].groupby(["type", "db"]).agg(de=("de", "first"), bull=("bull", "first"), 자리수=("lg", "size")))
print("돌파 롱 목록(같은 돌파일 묶음)"); print((x.assign(보유=x.보유 * 100, 전고점=x.전고점 * 100)).round(1).to_string())
print()
rng = np.random.default_rng(0)
for nm in ("하락선", "깨진지지선", "둘 다"):
    for rule in ("전고점", "TQ+30%", "보유"):
        y = R[(R.rule == rule) & R.lg.notna() & ((R.type == nm) | (nm == "둘 다"))].drop_duplicates("db")
        ii = [dates.get_loc(d) for d in y.db]
        S0 = [None] * len(ii)
        flat = np.array([le(i, C[i], (lambda v: (lambda j: v))(C[i] * 0.98), rule, TQ[i])[0] for i in ii])   # 종가 매수 + 수평 -2% 손절 (아무 날과 같은 조건)
        b = B[rule]["2000":].values; bs = np.array([rng.choice(b, len(ii)).mean() for _ in range(20000)])
        v = np.sort(y.lg.values)[::-1]
        print(f"{nm} {rule}: 서로 다른 돌파 {len(y)}번 승률 {(v>0).mean():.0%} 평균 {v.mean()*100:+.1f} | 최고 2번 빼면 {v[2:].mean()*100:+.1f} | 같은 조건 비교: 돌파 {flat.mean()*100:+.1f} vs 아무날 {b.mean()*100:+.1f} (우연히 이만큼 나올 확률 {(bs>=flat.mean()).mean():.0%})"
              + f" | 250일선 위 {y[y.bull].lg.mean()*100:+.1f}({y.bull.sum()}) 아래 {y[~y.bull].lg.mean()*100:+.1f}({(~y.bull).sum()})")
import json, urllib.request
u = "https://query1.finance.yahoo.com/v8/finance/chart/%5EIXIC?range=5d&interval=1d"
j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]
q = j["indicators"]["quote"][0]
for t, o, h, l, c in zip(j["timestamp"], q["open"], q["high"], q["low"], q["close"]): print(pd.Timestamp(t, unit="s", tz="America/New_York").strftime("%m/%d %H:%M"), *(f"{v:,.0f}" for v in (o, h, l, c)))
