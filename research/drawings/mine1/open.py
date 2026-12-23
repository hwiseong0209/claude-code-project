import sys, json, urllib.request, numpy as np, pandas as pd
SP = sys.argv[1]; K = pd.read_pickle(f"{SP}/mine/key.pkl"); D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["2000-01-01":]; e, s = K["e"], K["s"]; N = 170; z = D.iloc[e-N:e+90]; x = z * s
print("구간", z.index[0].date(), "~", K["end"].date(), "실제 종가", round(z.c.iloc[N-1], 1)); assert z.index[N-1] == K["end"]
H, L, C = x.h.values, x.l.values, x.c.values; ln = lambda v, a, b: (lambda i: v[a] + (v[b] - v[a]) / (b - a) * (i - a))
dn, bk, sp = ln(H, 4, 131), ln(L, 52, 120), ln(L, 52, 146); top = H[4]
p = lambda t: int(t.timestamp()); T = {}
for t in ("TQQQ", "SQQQ"):
    j = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p(z.index[N-1])}&period2={p(z.index[-1])+86400}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=30))["chart"]["result"][0]; q = j["indicators"]["quote"][0]
    T[t] = pd.DataFrame(dict(o=q["open"], h=q["high"], l=q["low"], c=q["close"]), index=pd.to_datetime(j["timestamp"], unit="s").normalize())
for i in range(N - 1, N + 86):
    d = z.index[i]; print(i - N + 1, d.date(), f"고 {H[i]:.1f} 저 {L[i]:.1f} 종 {C[i]:.1f} | ① {H[i]/top-1:+.2%} ② {bk(i):.0f} 저{L[i]/bk(i)-1:+.2%} ③ {dn(i):.0f} 저{L[i]/dn(i)-1:+.2%} ④ {sp(i):.0f} | TQ {T['TQQQ'].c[d]:.3f} SQ {T['SQQQ'].o[d]:.2f} {T['SQQQ'].h[d]:.2f} {T['SQQQ'].l[d]:.2f} {T['SQQQ'].c[d]:.2f}")
pd.to_pickle(dict(x=x, T=T), f"{SP}/mine/after.pkl")
