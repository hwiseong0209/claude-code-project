import sys, json, urllib.request, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/flag"); import flag as F
def y(t):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=1mo&interval=15m&includePrePost=true", headers={"User-Agent": "Mozilla/5.0"}), timeout=15))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("Asia/Seoul")).dropna(); return d[~d.index.duplicated()]
b = pd.read_parquet(f"{SP}/flag/SOXL_bn15.parquet")[list("ohlc")]
for t in ("SOXL", "SOXX", "SOXL바낸+야후"):
    d = y(t[:4]); 
    if "바낸" in t: d = pd.concat([b, d[d.index > b.index[-1]]])
    d.to_parquet(f"{SP}/flag/today_{t[:4] + ('b' if '바낸' in t else '')}.parquet"); O, H, L, C = (d[k].values for k in "ohlc"); A = F.atr(H, L, C); I = d.index; print("==", t, len(d), I[-1], C[-1].round(2))
    for k, i, S, T, rt, lg, k0, q in F.events(O, H, L, C, A):
        if I[i] >= I[-1] - pd.Timedelta(days=4): P = O[i+1]; print("  ", k, I[i].strftime("%m-%d %H:%M"), f"숏 {P:.2f} 손절 {S:.2f} 목표 {T:.2f} | L0 {I[k0]:%m-%d %H:%M} {L[k0]:.2f} 닿은 점 {I[q]:%m-%d %H:%M} {L[q]:.2f} 되돌림 {rt:.0%} 하락폭 {lg:.1f}ATR | 그 뒤 최저 {L[i+1:].min():.2f} 최고 {H[i+1:].max():.2f}")
A = pd.read_pickle(f"{SP}/flag/flag.pkl"); D = pd.read_pickle(f"{SP}/flag/daily.pkl"); print("== 숏 ③ 2배, 나눠 보기(탐색)")
for n, a in (("15분", A[(A.iv == "15min")]), ("60분", A[A.iv == "60min"]), ("일봉", D)):
    a = a[(a.sd == "숏") & (a.k == "이탈") & (a.x == "2배")]; print(n, "하락폭 8ATR 이상", F.g(a[a.lg >= 8]), "| 되돌림 50% 미만", F.g(a[a.rt < .5]), "| 50% 이상", F.g(a[a.rt >= .5]))
