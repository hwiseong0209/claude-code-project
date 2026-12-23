import sys, json, time, urllib.request, numpy as np, pandas as pd; from multiprocessing import Pool; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/pf"); import relax as X, eng; g = X.g; K = ("볼린저아래", "추세위", "종가", "2ATR", "전봉저점따라")
MAP = dict(SOXX="SOXL", QQQ="TQQQ", SPY="UPRO", DIA="UDOW", IWM="TNA", MDY="MIDU", XLK="TECL", XLF="FAS", XLV="CURE", XLI="DUSL", XLY="WANT", XLU="UTSL", XBI="LABU", KRE="DPST", IYR="DRN", IYT="TPOR", XHB="NAIL", OIH=None)
def get(t):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=1200000000&period2={int(time.time())}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.Series(q["close"], pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)).dropna(); return d[~d.index.duplicated(keep="last")]
if __name__ == "__main__":
    E = X.DEV; per = lambda a: " | ".join(f"{n} {g(a[(a.d >= u) & (a.d < v)])}" for n, (u, v) in zip(("00~12", "13~24", "최근2년"), X.PER))
    with Pool(4) as p: f = lambda ts, k: (lambda a: a[a.d >= "2000"])(pd.DataFrame(sum(p.map(X.sim, [(t, E[t][E[t].index >= "1999"], k) for t in ts]), []), columns=["t", "d", "e", "n", "r", "risk"])); L3 = [t for t in MAP if MAP[t]]; A = f(L3, K); V = {k: f(L3, k) for k in [K[:3] + (s, K[4]) for s in ("1.5ATR", "3ATR")] + [K[:2] + ("다음시가",) + K[3:]]}; B = f(L3, ("아무때나",) + K[1:])
    for t in ("QQQ", "SOXX"): print(MAP[t], g(A[A.t == t]), "|", per(A[A.t == t]))
    a = A[A.t.isin(["QQQ", "SOXX"])]; print("둘 합", g(a), "|", per(a)); print("17개 전부", g(A), f"1년 {len(A)/27:.0f}번", "신호 뜬 날", A.d.nunique(), "|", per(A), "| 아무 날", g(B))
    w = A[A.r > 0].r; l = A[A.r <= 0].r; print("  이길때", f"{w.mean()*100:+.1f} 질때 {l.mean()*100:+.1f} 최악 {A.r.min()*100:.0f}% 보유 {A.n.mean():.1f}일"); print("  종목별", {MAP[t]: f"{len(z)} {(z.r>0).mean():.0%} {z.r[z.r>0].mean()/-z.r[z.r<=0].mean():.1f} {z.r.mean()*100:+.1f}" for t, z in A.groupby("t")}); u = A.groupby("d").r.mean(); print("  날짜로 묶으면", len(u), f"플러스 {(u>0).mean():.0%} 평균 {u.mean()*100:+.2f} t {u.mean()/(u.std()/np.sqrt(len(u))):.1f}"); y = A.groupby(A.d.dt.year).r.mean() * 100; print("  해마다 평균", y.round(1).to_dict())
    for k, v in V.items(): print("  변형", k[2:4], g(v), "| 티큐", g(v[v.t == "QQQ"]), "| 속슬", g(v[v.t == "SOXX"]))
    for t in ("QQQ", "SOXX"):
        s, D = get(MAP[t]), E[t]; q = A[(A.t == t) & (A.d >= s.index[0])]; r = []
        for z in q.itertuples(): i = D.index.get_loc(z.e); pv = D.index[i-1]; x = D.c[z.d] * (1 + (z.r + .002) / 3); r.append(s[pv] * (1 + 3 * (x / D.c[pv] - 1)) / s[z.d] - 1.002)
        print("실제 가격", MAP[t], f"{q.d.min():%Y}~", g(q.assign(r=r)), "(계산값", g(q) + ")")
    acc = {}
    for nm, ts, slot in (("티큐+속슬, 자리당 절반", ["QQQ", "SOXX"], 2), ("17개, 자리당 1/5 최대 5개", L3, 5)):
        z = A[A.t.isin(ts)].sort_values(["d", "t"]); op, eqv, cur, n = [], [], 1., 0; days = E["SPY"].index; days = days[days >= "2000"]; by = {d: list(q.itertuples()) for d, q in z.groupby("d")}
        for d in days:
            for o in [o for o in op if o[0] <= d]: cur += o[1] * o[2]; op.remove(o)
            for q in by.get(d, []):
                if len(op) < slot: op.append((q.e, cur / slot, q.r)); n += 1
            eqv.append(cur)
        s = pd.Series(eqv, days); yr = (days[-1] - days[0]).days / 365.25; print("계좌", nm, f"연 {s.iloc[-1]**(1/yr)-1:.1%} 최대낙폭(판 시점) {(s/s.cummax()-1).min():.0%} 1년 {n/yr:.0f}번")
    for t in ("QQQ", "SOXX"): c = E[t].c; print("지금", t, c.index[-1].date(), round(c.iloc[-1], 2), "볼린저 하단", round(c.rolling(20).mean().iloc[-1] - 2 * c.rolling(20).std(ddof=0).iloc[-1], 2), "200일선", round(c.rolling(200).mean().iloc[-1], 2))
    print(A[A.t == "QQQ"].tail(6)[["d", "e", "n", "r"]].to_string(index=False))
