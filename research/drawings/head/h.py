import sys, os, json, time, urllib.request, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor; SP = sys.argv[1]; exec(open(f"{SP}/ma5/day.py").read().split('if __name__')[0].replace("86400*365*7", "86400*365*YR")); YR = 28
def fred(s):
    try: r = json.load(urllib.request.urlopen(f"https://api.stlouisfed.org/fred/series/observations?series_id={s}&api_key={os.environ['FRED_API_KEY']}&file_type=json&observation_start=1999-01-01", timeout=20))["observations"]; return pd.Series({pd.Timestamp(o["date"]): float(o["value"]) for o in r if o["value"] != "."})
    except Exception as e: print("FRED", s, type(e).__name__); return pd.Series(dtype=float)
TK = "SOXX SMH QQQ SPY IWM XLK NVDA AMD MU AVGO TSM INTC MRVL QCOM AMAT LRCX KLAC ASML TXN ON MCHP TSLA AAPL MSFT META AMZN GOOGL NFLX".split()
with ThreadPoolExecutor(6) as ex: D = dict(zip(TK + ["^IXIC", "^NDX"], ex.map(get, TK + ["^IXIC", "^NDX"]))); Fd = dict(zip(("DGS2", "DFF", "DFEDTARU", "DGS10"), ex.map(fred, ("DGS2", "DFF", "DFEDTARU", "DGS10"))))
for k, v in Fd.items(): print(k, v.tail(3).to_dict() if len(v) else "없음", "3달 전", v[:v.index[-1] - pd.Timedelta(days=91)].iloc[-1] if len(v) else "")
for t in ("^IXIC", "QQQ", "SOXX"): d = D[t]; c = d.c; print(t, d.index[-1].date(), round(c.iloc[-1], 2), {k: f"{c.tail(k).mean():.2f} ({c.iloc[-1]/c.tail(k).mean()-1:+.1%})" for k in (5, 20, 60, 200)}); print("   최근 12일 고가/종가 vs 60, 200일선", [(q.strftime("%m/%d"), f"{d.h[q]/c.rolling(60).mean()[q]-1:+.1%}/{c[q]/c.rolling(60).mean()[q]-1:+.1%}", f"{d.h[q]/c.rolling(200).mean()[q]-1:+.1%}/{c[q]/c.rolling(200).mean()[q]-1:+.1%}") for q in d.index[-12:]])
X = D["^IXIC"]; X = X[X.index <= "2026-12-21"]; c = X.c; ma = {k: c.rolling(k).mean() for k in (60, 200)}; sx = D["SOXX"].c.reindex(X.index)
def fw(s, k): return s.shift(-k) / s - 1
hd = {}
for k, m in ma.items(): bl = c < m; hd[k] = bl & (bl.shift().rolling(10).sum() == 10) & (X.h >= m * .99); hd[f"{k}_평"] = bl & (bl.shift().rolling(10).sum() == 10)
hd["둘다"] = (hd[60] | hd[200]) & (c < ma[60]) & (c < ma[200]); hd["둘다_평"] = (c < ma[60]) & (c < ma[200])
for a, b in (("2000", "2030"), ("2021-12-22", "2030")):
    P = (X.index >= a) & (X.index < b); print(f"== {a}~")
    for k in (60, 200, "둘다"):
        for nm, s in (("나스닥", c), ("SOXX", sx)): print(f"  {k}{'일선' if k != '둘다' else ' 아래'} {nm}", f"막힘 {int((hd[k] & P).sum())}일", " | ".join(f"{n}일 {fw(s, n)[hd[k] & P].mean()*100:+.1f}% 하락확률 {(fw(s, n)[hd[k] & P].dropna() < 0).mean():.0%} (보통 {fw(s, n)[hd[f'{k}_평'] & P & ~hd[k]].mean()*100:+.1f}% {(fw(s, n)[hd[f'{k}_평'] & P & ~hd[k]].dropna() < 0).mean():.0%})" for n in (1, 5, 10, 20)))
below = hd["둘다_평"]; rec = (hd[60] | hd[200]).rolling(5).max().astype(bool); g2 = Fd["DGS2"].reindex(X.index, method="ffill"); ff = Fd["DFF"].reindex(X.index, method="ffill"); hike = g2 > ff if len(Fd["DGS2"]) else below * False; ris = (g2 - g2.shift(63)) >= .3 if len(Fd["DGS2"]) else below * False
rows = []
for t in TK:
    d = D[t][D[t].index <= "2026-12-21"]; cc = d.c; pc = cc.shift(); atr = (pd.concat([d.h - d.l, (d.h - pc).abs(), (d.l - pc).abs()], axis=1).max(axis=1).rolling(20).mean() / cc).values; dv = (cc / cc.rolling(5).mean() - 1).values; O, H, L, C = (d[k].values.astype(float) for k in "ohlc"); th = np.full(len(C), .04) if t == "SOXX" else 1.42 * atr
    for i, r, k in trade(O, H, L, C, np.flatnonzero(np.asarray(d.index >= "2001") & (dv <= -th)), 1, 2): rows.append((t, d.index[i], r))
T = pd.DataFrame(rows, columns=["t", "d", "r"]); 
for n, s in (("아래", below), ("막힘", rec), ("인상예상", hike), ("금리상승", ris)): T[n] = s.reindex(T.d, method="ffill").values.astype(bool)
for nm, q in (("SOXX 5년", T[(T.t == "SOXX") & (T.d >= "2021-12-22")]), ("SOXX 2001~", T[T.t == "SOXX"]), ("27종목 5년", T[(T.t != "SOXX") & (T.d >= "2021-12-22")])):
    print("==", nm, "전체", g(q.r))
    for n, m in (("나스닥 60·200 둘 다 아래", q.아래), ("  그 외", ~q.아래), ("최근 5일 안에 막힘", q.막힘), ("  둘 다 아래 + 막힘", q.아래 & q.막힘), ("2년물 > 기준금리", q.인상예상), ("2년물 3달 +0.3%p", q.금리상승), ("  아래 + 막힘 + 인상예상", q.아래 & q.막힘 & q.인상예상)): print("    ", n, g(q.r[m]))
pd.to_pickle(T, f"{SP}/head/T.pkl"); print("지금 상태: 아래", bool(c.iloc[-1] < ma[60].iloc[-1] and c.iloc[-1] < ma[200].iloc[-1]), "최근 막힘", bool(rec.iloc[-1]), "2년물-기준금리", round(float(g2.iloc[-1] - ff.iloc[-1]), 2) if len(Fd["DGS2"]) else "", "3달 변화", round(float(g2.iloc[-1] - g2.iloc[-64]), 2) if len(Fd["DGS2"]) else "")
