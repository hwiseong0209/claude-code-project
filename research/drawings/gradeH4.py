import sys, json, urllib.request, pandas as pd, numpy as np
SP = sys.argv[1]; FEE = .001; D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl"); net = lambda p, r: r * (1 - FEE) / (p * (1 + FEE)) - 1
z = D["2022-09-01":"2023-05-05"]; hi = z[z.h >= 12270 * .99]; print("가로선 -1% 안에 온 날:", [(str(t.date()), round(h), round(c)) for t, h, c in zip(hi.index, hi.h, hi.c)])
u = f"https://query1.finance.yahoo.com/v8/finance/chart/TQQQ?period1={int(pd.Timestamp('2023-04-15').timestamp())}&period2={int(pd.Timestamp('2023-09-30').timestamp())}&interval=1d"
j = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]; q = j["indicators"]["quote"][0]
T = pd.DataFrame(dict(o=q["open"], h=q["high"], l=q["low"], c=q["close"]), index=pd.to_datetime(j["timestamp"], unit="s").normalize())
lo = lambda t: 10207.47 + (10982.8 - 10207.47) / np.busday_count("2022-12-28", "2023-03-13") * np.busday_count("2022-12-28", t.date())
y = D["2023-05-05":"2023-08-10"].copy(); y["tq"] = [net(T.o["2023-05-08"], T.c[t]) * 100 if t >= pd.Timestamp("2023-05-08") else np.nan for t in y.index]; y["low_line"] = [lo(t) for t in y.index]
print(y.iloc[:32].round(1).to_string()); print("TQQQ 5/8 시가", T.o["2023-05-08"], "13,181 닿은 날", y[y.h >= 13181].index[0].date(), f"{net(T.o['2023-05-08'], T.c[y[y.h >= 13181].index[0]])*100:+.1f}", "13주 최고", y.h.idxmax().date(), round(y.h.max()), f"{y.tq.max():+.1f}", "중간 최저 종가", f"{y.tq.min():+.1f}", y.tq.idxmin().date(), "13주 끝 8/4", round(D.c["2023-08-04"]), f"{y.tq['2023-08-04']:+.1f}"); print("저점선 이탈일", y[y.l < y.low_line].index[:2])
