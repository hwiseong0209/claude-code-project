import sys, os, numpy as np, pandas as pd; SP = sys.argv[1]; Y = pd.read_pickle(f"{SP}/koru/y.pkl"); D = pd.read_pickle(f"{SP}/koru/kospi30.pkl"); K, S, H = (pd.read_pickle(f"{SP}/koru/{s}.pkl") for s in ("KORUUSDT", "SAMSUNGUSDT", "SKHYNIXUSDT")); FEE = .002; Z = "Asia/Seoul"; T = lambda x, h: pd.Timestamp(f"{x} {h}", tz=Z)
def g(v): v = pd.Series(v, dtype=float).dropna(); return f"{len(v)}번 {(v>0).mean():.0%} {v.mean():+.2%}" if len(v) else "0번"
def ex(x, a, tp, sl, tr=None, W=K, end="09:30"):
    w = W[T(x, a):T(x, end)]
    if len(w) < 4: return np.nan
    P = pk = w.o.iloc[0]
    for o, h, l, c in w[["o", "h", "l", "c"]].values:
        s = max(P * (1 - sl), pk * (1 - tr)) if tr else P * (1 - sl)
        if l <= s: return min(o, s) / P - 1 - FEE
        if tp and h >= P * (1 + tp): return max(o, P * (1 + tp)) / P - 1 - FEE
        pk = max(pk, h)
    return w.c.iloc[-1] / P - 1 - FEE
gap = {}
for t in ("005930.KS", "000660.KS"):
    d = Y[t, "60m"]; o = d.o.groupby(d.index.date).first(); c = d.c.groupby(d.index.date).last(); gap[t] = o / c.shift() - 1
G = pd.DataFrame(gap).dropna(); G["m"] = G.min(axis=1); br = {}
for x in sorted(set(D["005930"].index.date)):
    v = []
    for t, d in D.items():
        a = d.loc[:T(x, "08:00")].c; b = d.loc[T(x, "09:00"):T(x, "09:04")]
        if len(a) and len(b): v.append(b.c.iloc[0] / a.iloc[-1] - 1)
    if len(v) > 20: br[x] = np.mean(np.array(v) > 0)
br = pd.Series(br); days = [x for x in G.index if K.index[0].date() <= x <= pd.Timestamp("2026-12-21").date()]
sets = {"아무 날": days, "삼전닉스 둘 다 +1% 출발": [x for x in days if G.m[x] >= .01], "둘 다 +2% 출발": [x for x in days if G.m[x] >= .02], "둘 다 +1% & 9:02까지 더 오름": [x for x in days if G.m[x] >= .01 and T(x, "09:02") in S.index and min(S.o[T(x, "09:02")] / S.o[T(x, "09:00")], H.o[T(x, "09:02")] / H.o[T(x, "09:00")]) > 1.001], "30종목 70%+ & 둘 다 +1% (60일)": [x for x in days if br.get(x, 0) >= .7 and G.m[x] >= .01], "30종목 80%+ & 둘 다 +1% (60일)": [x for x in days if br.get(x, 0) >= .8 and G.m[x] >= .01], "둘 다 -1% 출발": [x for x in days if G[["005930.KS", "000660.KS"]].loc[x].max() <= -.01]}
for n, q in sets.items():
    print("==", n, len(q), "일")
    for a in ("09:01", "09:02", "09:03", "09:05"):
        P = {m: np.nanmean([K.o.get(T(x, a) + pd.Timedelta(minutes=m), np.nan) / K.o.get(T(x, a), np.nan) - 1 for x in q]) if q else np.nan for m in (1, 3, 5, 10, 20)}; print("  ", a, "탄 뒤(수수료 전)", " ".join(f"{m}분 {v:+.2%}" for m, v in P.items()), "| 익1손1", g([ex(x, a, .01, .01) for x in q]), "| 익2손1.5", g([ex(x, a, .02, .015) for x in q]), "| 고점-1% 따라가기", g([ex(x, a, None, .015, .01) for x in q]))
mv = [(K[T(x, "09:00"):T(x, "09:29")].h.max() / K.o[T(x, "09:00")] - 1, K[T(x, "09:00"):T(x, "09:29")].l.min() / K.o[T(x, "09:00")] - 1) for x in days if T(x, "09:00") in K.index]; mv = np.array(mv); print("9시~9시반 코루: 위로 2% 이상 간 날", f"{(mv[:,0]>=.02).mean():.0%}", "아래로 2% 이상 간 날", f"{(mv[:,1]<=-.02).mean():.0%}", "최근 20일", f"{(mv[-20:,0]>=.02).mean():.0%} / {(mv[-20:,1]<=-.02).mean():.0%}")
k = Y["KORU", "5m"]; w = k[T("2026-12-23", "08:55"):]; print("오늘 삼전/닉스 출발", [f"{G.loc[pd.Timestamp('2026-12-23').date(), t]:+.1%}" for t in gap] if pd.Timestamp("2026-12-23").date() in G.index else None, "코루 9:00", w.o.iloc[1], "9:05", w.o.iloc[2], "9:30까지 최고", w.h.iloc[1:7].max(), "마지막", w.c.iloc[-1])
