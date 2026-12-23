import sys, numpy as np, pandas as pd; SP = sys.argv[1]; S = pd.Timestamp("2021-12-22"); src = open(f"{SP}/all/acct3.py").read().split("for nm in")[0]; exec(src)
def g(r): return f"{len(r):5d}번 {(r>0).mean():.0%} {r[r>0].mean()/-r[r<=0].mean():.2f}:1 {r.mean()*100:+.2f}%"
D = pd.read_pickle(f"{SP}/flag/daily.pkl"); D = D[D.d >= S]; D["mu"] = up.reindex(D.d, method="ffill").values
for (sd, k), a in D[D.x == "2배"].groupby(["sd", "k"], sort=False): print("일봉", sd, k, g(a.r), f"아무 때 {a.z.mean()*100:+.2f} | 시장 200일선 아래", g(a.r[~a.mu]), "|", {y: (len(q), round(q.mean() * 100, 1)) for y, q in a.r.groupby(a.d.dt.year)})
A = A[A.d >= S]; days = days[days >= S]
def ac(x, extra=0, slot=5):
    by = {d: z.sort_values("rk") for d, z in x.groupby("d")}; cur = 1.; op = []; c = []; rr = []
    for i, d in enumerate(days):
        for o in [o for o in op if o[0] <= i]: cur += o[1] * o[2]; op.remove(o)
        if d in by and len(op) < slot:
            for q in by[d].head(slot - len(op)).itertuples(): op.append((i + q.n, cur / slot, q.r + extra)); rr.append(q.r + extra)
        c.append(cur)
    c = pd.Series(c, days); return f"계좌 5종목 1년 {len(rr)/5:.0f}번 연 {((c.iloc[-1])**(1/5)-1)*100:.1f}%/{(c/c.cummax()-1).min()*100:.0f}%"
for nm in ("가 볼린저", "다 RSI2", "나 3일하락"):
    for top in (15, 30, 100, 300):
        x = A[(A.k == nm) & (A.ent == "종가") & (A.rk <= top)]; b = A[(A.k == nm[:2] + "아무") & (A.ent == "종가") & (A.rk <= top)]; print(f"{nm} 상위{top}", g(x.r), f"아무 날 {b.r.mean()*100:+.2f} |", ac(x), "| 0.08%", ac(x, .0012)[10:] if top <= 100 else "", {y: (len(q), round(q.mean() * 100, 1)) for y, q in x.r.groupby(x.d.dt.year)} if top == 30 else "")
q = E["QQQ"].c; q = q[q.index >= S]; print("QQQ 보유 5년", f"연 {((q.iloc[-1]/q.iloc[0])**(1/5)-1)*100:.1f}%/{(q/q.cummax()-1).min()*100:.0f}%", q.index[0].date(), q.index[-1].date())
L = pd.read_pickle(f"{SP}/all/luk_all.pkl"); L = L[(L.d >= S) & (L.adr > .04)]; print("룩 전 종목", g(L.r), "| 상위300", g(L.r[L.rk <= 300]))
B = sum([X.sim((t, E[t][E[t].index >= "2020-06"], ("볼린저아래", "추세위", "종가", "2ATR", "전봉저점따라"))) for t in ("QQQ", "SPY", "SOXX")], []); r = pd.Series([(z[4] + .002) / 3 - .0008 for z in B if z[1] >= S]); print("볼린저 QQQ·SPY·SOXX 본주", g(r)); r = pd.Series([(z[4] + .002) / 3 - .0008 for z in B if z[1] >= S and z[0] == "QQQ"]); print("  QQQ만", g(r))
