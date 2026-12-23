import sys, json, time, urllib.request, numpy as np, pandas as pd; SP = sys.argv[1]; FEE = .0008
def get(t):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={int(time.time())-86400*365*7}&period2={int(time.time())}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)).dropna(); return d[~d.index.duplicated(keep="last")]
def touch(O, H, L, C, K=5):
    """i 뒤 k일 안에 5일선(앞 4일 종가 평균)에 닿는 첫 날"""
    n = len(C); m5 = pd.Series(C).rolling(5).mean().values; p4 = pd.Series(C).rolling(4).mean().values; dv = C / m5 - 1; T = np.full(n, 99)
    for k in range(K, 0, -1): i = np.arange(4, n - K); t = p4[i + k - 1]; hit = np.where(dv[i] < 0, H[i + k] >= t, L[i + k] <= t); T[i] = np.where(hit, k, T[i])
    return dv, T
B = [(-.99, -.06), (-.06, -.04), (-.04, -.02), (-.02, 0), (0, .02), (.02, .04), (.04, .06), (.06, .99)]
def tab(dv, T, ok): return np.array([[((T <= k) & s).sum() / max(s.sum(), 1) for k in (1, 2, 3, 5)] + [s.sum()] for a, b in B for s in [(dv >= a) & (dv < b) & ok]])
def trade(O, H, L, C, sel, sd, sm, dist=None):
    out = []; busy = -1; n = len(C); p4 = pd.Series(C).rolling(4).mean().values; m5 = pd.Series(C).rolling(5).mean().values
    for i in sel:
        if i <= busy or i >= n - 6: continue
        P = C[i]; D = abs(m5[i] / P - 1) if dist is None else dist; st = None if sm is None else P * (1 - sd * D * sm); r = None
        for k in range(1, 6):
            b = i + k; t = p4[b-1] if dist is None else P * (1 + sd * D)
            if st is not None and (L[b] <= st if sd > 0 else H[b] >= st): r = sd * ((min(O[b], st) if sd > 0 else max(O[b], st)) / P - 1); break
            if (H[b] >= t if sd > 0 else L[b] <= t): r = sd * ((max(O[b], t) if sd > 0 else min(O[b], t)) / P - 1); break
        if r is None: r = sd * (C[b] / P - 1)
        out.append((i, r - FEE, k)); busy = b
    return out
def g(r): r = np.asarray(r); w, l = r[r > 0], r[r <= 0]; return f"{len(r):4d}번 {len(w)/max(len(r),1):.0%} {w.mean()/-l.mean():.2f}:1 {r.mean()*100:+.2f}%" if len(w) > 2 and len(l) > 2 else f"{len(r)}번 {r.mean()*100 if len(r) else 0:+.2f}%"
if __name__ == "__main__":
    d = get("SOXX"); now = d.iloc[-1]; m = d.c.tail(5).mean(); print("지금 봉", d.index[-1].date(), round(now.c, 2), "5일선", round(m, 2), f"벌어짐 {now.c/m-1:+.1%}", "앞 4일 평균", round(d.c.iloc[-5:-1].mean(), 2)); d = d[d.index <= "2026-12-21"]; d = d[d.index >= "2021-12-01"]; O, H, L, C = (d[k].values.astype(float) for k in "ohlc"); I = d.index; ok = I >= "2021-12-22"
    dv, T = touch(O, H, L, C); R_ = tab(dv, T, ok & (np.arange(len(C)) < len(C) - 5)); rng = np.random.default_rng(1); pc = np.r_[O[0], C[:-1]]; o, h, l, c = O / pc, H / pc, L / pc, C / pc; Z = []
    for _ in range(400): p = rng.permutation(len(C)); cc = np.cumprod(c[p]); q = np.r_[1, cc[:-1]]; Z.append(tab(*touch(q * o[p], q * h[p], q * l[p], cc), np.arange(len(C)) < len(C) - 5))
    Z = np.array(Z); print("벌어진 정도 | 날수 | 1·2·3·5일 안에 닿은 비율 (섞은 차트 평균)")
    for (a, b), r, z, s in zip(B, R_, Z.mean(0), Z.std(0)): print(f"{a:+.0%}~{b:+.0%} | {int(r[4])} | " + " ".join(f"{r[k]:.0%}({z[k]:.0%})" for k in range(4)) + f" | 2일 차이 {(r[1]-z[1])/s[1]:+.1f}σ")
    cut = I.get_loc(I[I >= "2024-12-22"][0]); ma200 = None
    for sd in (1, -1):
        for x in (.01, .02, .03, .04, .05, .06):
            sel = np.flatnonzero(ok & (dv * sd <= -x))
            for sm in (1, 2, None):
                t = trade(O, H, L, C, sel, sd, sm); r = np.array([q[1] for q in t]); i = np.array([q[0] for q in t]); D = np.median(np.abs(dv[i])) if len(i) else .03; rr = [q[1] for q in trade(O, H, L, C, np.sort(rng.choice(np.flatnonzero(ok), 900, replace=False)), sd, sm, D)]; a, b = r[i < cut], r[i >= cut]
                print("롱" if sd > 0 else "숏", f"{x:.0%}", f"손절 {sm}배" if sm else "손절없음", g(r), "| 앞3년", g(a), "| 뒤2년", g(b), f"| 아무 날 {np.mean(rr)*100:+.2f} 최악 {r.min():.0%}", "★" if len(a) > 5 and len(b) > 5 and a.mean() > 0 and b.mean() > 0 and r.mean() > np.mean(rr) else "")
