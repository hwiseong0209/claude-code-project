import sys, numpy as np, pandas as pd
SP, key = sys.argv[1], sys.argv[2]; sys.argv = ["x", SP, "x"]; sys.path.insert(0, f"{SP}/sf"); import brk as B; R = B.R; KS = ("IXIC", "GSPC", "DJI", "RUT", "SOX")
def clus(x, t):
    y = x[(x.ret == True) & x["r" + t].notna()].sort_values("d"); g = (y.d.diff().dt.days > 14).cumsum().values; z = (y[t] - y["r" + t]).groupby(g).mean(); return f"{t}: 묶어서 {len(z)}번 차 {z.mean()*100:+.1f} t {z.mean()/z.std()*len(z)**.5:.1f}, 익 {y[y[t]>0][t].mean()*100:+.0f} 손 {y[y[t]<=0][t].mean()*100:+.0f}, 최고 5개 빼면 {y[t].sort_values()[:-5].mean()*100:+.1f}"
def full(nm, x): print(B.line(nm, x)); print(B.line("     2013~", x[x.d >= "2013"])); print("     ", clus(x, "10%"), "|", clus(x, "26주"), "| 지수별 26주", {k: (len(z), f"{z['26주'].mean()*100:+.1f}/{z['r26주'].mean()*100:+.1f}") for k, z in x[x.ret == True].groupby("k")})
def run(fn, win=60, tf="d"):
    xs = []
    for k in KS: D, W, _ = R.load(SP, k); Bz = W if tf == "w" else D[D.index >= "1998"]; x = B.trades(D, Bz, fn(Bz), win); x["k"] = k; xs.append(x)
    return pd.concat(xs)
def near_sup(W, side):                                                     # tf.py의 겹침(앞 100봉 스윙 3개 이상)
    o, h, l, c = (W[k].values for k in "ohlc"); b = np.abs(c - o); n = len(c); tr = np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]; atr = pd.Series(tr).rolling(20).mean().values
    sw = np.array(sorted([(i, h[i]) for i in range(3, n-3) if h[i] == h[i-3:i+4].max()] + [(i, l[i]) for i in range(3, n-3) if l[i] == l[i-3:i+4].min()])); si, sp = sw[:, 0], sw[:, 1]; out = []
    for i in range(110, n - 1):
        top, bot = l[i+1], h[i-1]
        if top - bot < .15 * atr[i] or (side and max(b[i-1], b[i+1]) > side * b[i]): continue
        ps = sp[np.searchsorted(si, i - 100):np.searchsorted(si, i - 4, side="right")]; ne = ps[(ps >= bot - .25 * atr[i]) & (ps <= top + .25 * atr[i])]
        if any((np.abs(ps - p) <= .5 * atr[i]).sum() >= 3 for p in ne): out.append((i, top, bot, l[i-1], float(ne[0]), 3))
    return out
if key == "a": full("[일봉 저항돌파 2번 1%]", run(lambda W: B.setups(W, 250, .01, None)))
if key == "b": full("[일봉 저항돌파 2번 2%]", run(lambda W: B.setups(W, 250, .02, None)))
if key == "c": full("[일봉 저항돌파 3번 1%]", run(lambda W: B.setups(W, 250, .01, None, nt=3)))
if key == "d": full("[일봉 저항돌파 2번 1%, 가운데>양옆합/2]", run(lambda W: B.setups(W, 250, .01, 1.0)))
if key == "e": full("[주봉 저항돌파 2번 1.5%]", run(lambda W: B.setups(W, 104, .015, None), 130, "w")); full("[주봉 저항돌파 2번 3%]", run(lambda W: B.setups(W, 104, .03, None), 130, "w"))
if key == "f": full("[일봉 지지대 겹침]", run(lambda W: near_sup(W, None)))
if key == "g": full("[일봉 지지대 겹침 + 1/3(0.4)]", run(lambda W: near_sup(W, .4))); full("[일봉 지지대 겹침 + 1/3(0.33)]", run(lambda W: near_sup(W, 1/3))); full("[일봉 지지대 겹침 + 0.5]", run(lambda W: near_sup(W, .5)))
if key == "h":
    D, W, _ = R.load(SP, "IXIC"); O, H, L, C = (D[k] for k in "ohlc"); lv = [24199, 23605, 23012]; z = D["2026-04-25":]
    for v in lv: d = z.index[z.l <= v]; print("나스닥 4월 FVG", v, d[0].date() if len(d) else None)
    d0 = z.index[z.l <= lv[0]][0]; print("그 전 고점", round(z.h[:d0].max()), "그 뒤 저점", round(z.l[d0:].min()), z.l[d0:].idxmin().date(), "지금", round(C.iloc[-1])); P = C.shift(1); v = 1.0; pos = []
    for d in z.index[z.index >= d0]:
        for m, q in enumerate(lv):
            if len(pos) == m and L[d] <= q: pos.append(v * (1 + 3 * (min(O[d], q) / P[d] - 1))); 
        v *= 1 + 3 * (C[d] / P[d] - 1)
    print("3분할 지금까지 (3배, 수수료 뺌)", f"{sum(v*.999/(p*1.001)-1 for p in pos)/3*100:+.1f}%", len(pos))
