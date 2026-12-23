import sys, numpy as np, pandas as pd; from collections import Counter; SP = sys.argv[1]; Z = "Asia/Seoul"; FEE = .002; T = lambda x, h: pd.Timestamp(f"{x} {h}", tz=Z); N, D = pd.read_pickle(f"{SP}/koru/top3/data.pkl"); K = pd.read_pickle(f"{SP}/koru/KORU_real_1m.pkl"); B = pd.read_pickle(f"{SP}/koru/KORUUSDT.pkl"); B.columns = [c[0].lower() for c in B.columns]; B = B.loc[:, ~B.columns.duplicated()]
def path(k, x):
    k = k[T(x, "08:50"):T(x, "09:59")]
    if len(k[T(x, "09:00"):T(x, "09:15")]) < 10: return None
    k = k.reindex(pd.date_range(T(x, "08:50"), T(x, "09:59"), freq="1min")); k = k.assign(c=k.c.ffill()); return k.assign(**{q: k[q].fillna(k.c) for q in "ohl"})[T(x, "09:00"):][["o", "h", "l", "c"]].values
days = sorted(set(D["005930.KS", "5m"].index.date)); PC = {t: D[t, "1d"].c.groupby(D[t, "1d"].index.date).last() for t in N}; pc = lambda t, x: (lambda s: s.iloc[-1] if len(s) else np.nan)(PC[t][PC[t].index < x]); WR = {x: path(K, x) for x in days}; WF = {x: (WR[x] if WR[x] is not None else path(B, x)) for x in days}; WR = {x: w for x, w in WR.items() if w is not None}; WF = {x: w for x, w in WF.items() if w is not None}; print("실제 코루 날", len(WR), "선물까지", len(WF), days[0], days[-1])
def bars(x, iv):
    o = {}
    for t in N:
        d = D[t, iv]; d = d[T(x, "09:00"):T(x, "09:59")]
        if len(d) and d.index[0] == T(x, "09:00"): o[t] = d
    return o
def sell(w, i, m, a=None):
    p, on, j = w[i, 0], False, i
    if m == "15": return w[15, 0] / p - 1 - FEE
    while j < 15 or (on and j < 30):
        if (a[j, 1] / a[i, 0] - 1 >= .005) if m == "신호" else (w[j, 1] >= p * 1.01): on = True
        b = (a[j, 1] < a[j, 0]) if m == "신호" else (w[j, 3] < w[j, 0]); j += 1
        if on and b: break
    return w[j, 0] / p - 1 - FEE
g = lambda v: f"{len(v):2d}번 {(np.array(v) > 0).mean():4.0%} {np.mean(v):+.2%}" if len(v) else " 0번"; SH = ["005930.KS", "000660.KS"]; rk1, rk5, rows = Counter(), Counter(), []
for x in days:
    if x not in WF: continue
    b5 = bars(x, "5m"); b1 = bars(x, "1m")
    for iv, b, ii in (("5m", b5, (5,)), ("1m", b1, (1, 2, 3))):
        if len(b) < 50 or not all(t in b for t in SH): continue
        for i in ii:
            e = T(x, f"09:{i:02d}"); val, st = {}, {}
            for t, d in b.items():
                q = d[d.index < e]; val[t] = (q.c * q.v).sum(); st[t] = (q.c.iloc[-1] / pc(t, x) - 1, q.c.iloc[-1] / d.o.iloc[0] - 1)
            top = sorted(val, key=val.get, reverse=True)[:3]
            if i in (3, 5): (rk1 if iv == "1m" else rk5).update(N[t] for t in top)
            for nm, S in (("거래대금 1~3등", top), ("거래대금 1등만", top[:1]), ("삼전·닉스", SH), ("삼전·닉스·현대차", SH + ["005380.KS"])):
                ch = np.array([st[t][0] for t in S]); up = np.array([st[t][1] for t in S]); r = dict(d=x, iv=iv, i=i, nm=nm, ch=ch.mean(), mn=ch.min(), up=up.mean(), umn=up.min(), real=x in WR, S=[N[t] for t in S]); w = WF[x]; r["15"] = sell(w, i, "15"); r["코루"] = sell(w, i, "코루")
                if iv == "1m": a = np.mean([d.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).assign(c=lambda z: z.c.ffill()).pipe(lambda z: z.assign(o=z.o.fillna(z.c)))[["o", "c"]].values / d.o.iloc[0] for d in (b[t] for t in S)], 0); r["신호"] = sell(w, i, "신호", a)
                rows.append(r)
R = pd.DataFrame(rows); R.to_pickle(f"{SP}/koru/top3/R32.pkl"); print("9:05까지 거래대금 1~3등에 든 횟수", rk5.most_common(12)); print("9:03까지", rk1.most_common(10)); q = R[(R.nm == "거래대금 1~3등") & (R.i == 5)]; print("삼전·닉스가 둘 다 3등 안", f"{np.mean([('삼성전자' in s and 'SK하이닉스' in s) for s in q.S]):.0%}")
for iv, lab in (("5m", "9:05 매수 (5분봉)"), ("1m", "9:01~9:03 첫 신호 (1분봉)")):
    for real in (True, False):
        A = R[(R.iv == iv) & (R.real | (not real))]; print("==", lab, "실제 코루만" if real else "선물 날까지", A.d.nunique(), "일")
        for cn, f in (("아무 날", lambda z: z.ch > -9), ("평균 1.3↑+모두 9시 위", lambda z: (z.ch >= .013) & (z.umn > 0)), ("평균 1.3↑+평균 9시 위", lambda z: (z.ch >= .013) & (z.up > 0)), ("모두 +1%↑+모두 9시 위", lambda z: (z.mn >= .01) & (z.umn > 0)), ("평균 9시보다 +0.3%↑", lambda z: z.up >= .003)):
            for nm in R.nm.unique():
                z = A[(A.nm == nm)]; z = z[f(z)].sort_values("i").drop_duplicates("d"); print(f"   {cn:16s} {nm:10s} 9:15 {g(z['15'])} | 코루음봉 {g(z['코루'])}" + (f" | 신호음봉 {g(z['신호'])}" if iv == "1m" else ""))
