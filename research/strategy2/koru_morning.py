"""KORU 아침 매매 다시 확인(12/26). 사용자 규칙 그대로(12/23에 직접 답한 것): 9:01~9:03에 삼전·닉스가 둘 다 전날 종가보다 +1.3% 이상(그리고 9시 가격보다 위)인 첫 분에 KORU 매수, 9:15 뒤 삼전·닉스가 꺾이면(1분 음봉) 매도, 늦어도 9:30. 손절 없음(사용자 답). 수수료 0.2%. 비교: 아무 날 9:03 매수.
바이낸스 선물 1분봉(KORU·삼전·하이닉스)만 씀. 전날 종가는 야후 일봉."""
import sys, io, json, zipfile, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X; SP = sys.argv[1]; H = {"User-Agent": "Mozilla/5.0"}; FEE = .002
def cz(u):
    for k in range(2):
        try: z = zipfile.ZipFile(io.BytesIO(U.urlopen(U.Request(u, headers=H), timeout=20).read())); return pd.read_csv(z.open(z.namelist()[0]), header=None, low_memory=False).iloc[:, :6]
        except Exception as e:
            if "404" in str(e): return None
    return None
def fut(s):
    B = "https://data.binance.vision/data/futures/um"; us = [f"{B}/monthly/klines/{s}/1m/{s}-1m-{m}.zip" for m in pd.period_range("2026-04", "2026-11", freq="M")] + [f"{B}/daily/klines/{s}/1m/{s}-1m-{d:%Y-%m-%d}.zip" for d in pd.date_range("2026-12-01", "2026-12-25")]
    with X(12) as p: L = [x for x in p.map(cz, us) if x is not None]
    d = pd.concat(L); t = pd.to_numeric(d[0], errors="coerce"); d = d[t.notna()]; d.index = pd.to_datetime(t.dropna().astype("int64"), unit="ms", utc=True).dt.tz_convert("Asia/Seoul"); d = d.iloc[:, 1:].astype(float); d.columns = list("ohlcv"); d = d[~d.index.duplicated()].sort_index(); d.to_pickle(f"{SP}/koru/{s}.pkl"); return d
def ks(t): j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?interval=1d&range=1y", headers=H), timeout=20))["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({"o": q["open"], "c": q["close"]}, index=[x.date() for x in pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert("Asia/Seoul")]).dropna(); return d[~d.index.duplicated(keep="last")]
K, S, N = (fut(s) for s in ("KORUUSDT", "SAMSUNGUSDT", "SKHYNIXUSDT")); D = {"S": ks("005930.KS"), "N": ks("000660.KS")}; print("자료 시작", K.index[0].date(), S.index[0].date(), N.index[0].date(), "끝", K.index[-1]); T = lambda x, h: pd.Timestamp(f"{x} {h}", tz="Asia/Seoul"); R = []
for x in [d for d in D["S"].index if d >= max(K.index[0], S.index[0], N.index[0]).date() and d in D["N"].index]:
    r = pd.date_range(T(x, "09:00"), T(x, "09:31"), freq="1min"); k, s, n = (z.reindex(r) for z in (K, S, N))
    if k.c.isna().sum() > 3 or s.c.isna().sum() > 3 or n.c.isna().sum() > 3: continue
    k, s, n = (z.assign(c=z.c.ffill()).assign(o=lambda q: q.o.fillna(q.c), l=lambda q: q.l.fillna(q.c), h=lambda q: q.h.fillna(q.c)) for z in (k, s, n)); prev = lambda q: D[q].c[:x].iloc[-2] if x in D[q].index else D[q].c[:x].iloc[-1]; gs, gn = D["S"].o[x] / prev("S"), D["N"].o[x] / prev("N"); a = (s.c / s.o.iloc[0] + n.c / n.o.iloc[0]) / 2; ao = (s.o / s.o.iloc[0] + n.o / n.o.iloc[0]) / 2
    def sell(i, cut=None):
        j = i; p = k.o.iloc[i]
        while j < 30:
            if cut and k.l.iloc[j] <= p * (1 - cut): return (1 - cut) - 1 - FEE
            if j >= 15 and a.iloc[j] < ao.iloc[j]: j += 1; break
            j += 1
        return k.o.iloc[j] / p - 1 - FEE
    up = lambda i: min(s.o.iloc[i] / s.o.iloc[0], n.o.iloc[i] / n.o.iloc[0]); lv = lambda i: min(gs * s.o.iloc[i] / s.o.iloc[0], gn * n.o.iloc[i] / n.o.iloc[0]) - 1; e = next((i for i in (1, 2, 3) if up(i) > 1 and lv(i) >= .013), None); hi = max(k.h.iloc[3:15]) / k.o.iloc[3] - 1
    R.append(dict(d=x, e=e, r=sell(e) if e else np.nan, r2=sell(e, .015) if e else np.nan, any=sell(3), lo=k.l.iloc[e:15].min() / k.o.iloc[e] - 1 if e else np.nan, hi=k.h.iloc[e:15].max() / k.o.iloc[e] - 1 if e else np.nan, vol=(k.v * k.c).iloc[1:4].sum()))
R = pd.DataFrame(R).set_index("d"); q = R[R.e.notna()]; f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%} 이길 때 {v[v > 0].mean():+.2%} 질 때 {v[v <= 0].mean():+.2%} 최악 {v.min():+.1%} t {v.mean() / v.std() * len(v) ** .5:.1f} 전액 {np.prod(1 + v) - 1:+.0%}"; m = len(q) // 2
print("날", len(R), R.index[0], R.index[-1]); print("내 규칙", f(q.r)); print("  앞 절반", f(q.r[:m])); print("  뒤 절반", f(q.r[m:])); print("  -1.5% 손절 붙이면", f(q.r2)); print("아무 날 9:03", f(R["any"])); print("산 뒤 -1% 넘게 밀린 비율", f"{(q.lo <= -.01).mean():.0%}", "+1% 닿은 비율", f"{(q.hi >= .01).mean():.0%}"); print("월별", {str(k): f"{len(v)}번 {v.mean():+.2%}" for k, v in q.r.groupby([f"{d:%y-%m}" for d in q.index])}); print("최근 8번", [(f"{d:%m-%d}", f"{v:+.1%}") for d, v in q.r.tail(8).items()])
