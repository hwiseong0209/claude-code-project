"""봉 길이별 FVG 롱: 조건 없음 / 양옆 각각 가운데의 40% 이하(1/3 정도). 겹침 = 앞 100봉의 스윙 고·저점 3개 이상이 ATR 0.5배 안에 모인 가격이 FVG 구간(±ATR 0.25배)에 있음.
처음 닿을 때부터 3분할, 손절 첫 캔들 저점, 익절 FVG 뒤 고점, 최대 100봉. 수수료 0.1%씩. 아무 때 = ±1000봉 안 같은 폭"""
import sys, json, time, urllib.request, numpy as np, pandas as pd
SP, mode = sys.argv[1], sys.argv[2]; F = .001
def get(t, rng, iv, pp):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?{rng}&interval={iv}&includePrePost={pp}"; r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    return pd.DataFrame({k: q[n] for k, n in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"))}, index=pd.to_datetime(r["timestamp"], unit="s")).dropna()
def walk(O, H, L, C, k, lv, st, tp, lim=100):
    pos = []; n = len(lv)
    for j in range(k, min(len(C), k + lim)):
        new = False
        for m, q in enumerate(lv):
            if len(pos) == m and L[j] <= q:
                p = min(O[j], q)
                if p <= st: return None
                pos.append(p); new = True
        pn = lambda x: sum(x * (1 - F) / (p * (1 + F)) - 1 for p in pos) / n
        if L[j] <= st: return pn(st if new else min(O[j], st))
        if not new and H[j] >= tp: return pn(max(O[j], tp))
    return pn(C[j])
def test(D, lev=1):
    O, H, L, C = (D[k].values for k in "ohlc"); n = len(C); b = np.abs(C - O); tr = np.maximum(H[1:], C[:-1]) - np.minimum(L[1:], C[:-1]); atr = pd.Series(np.r_[H[0] - L[0], tr]).rolling(20).mean().values
    sw = np.array(sorted([(i, H[i]) for i in range(3, n-3) if H[i] == H[i-3:i+4].max()] + [(i, L[i]) for i in range(3, n-3) if L[i] == L[i-3:i+4].min()])); si, sp = sw[:, 0], sw[:, 1]; rng = np.random.default_rng(1); out = []
    for i in range(110, n - 103):
        top, bot = L[i+1], H[i-1]
        if top <= bot or top - bot < .15 * atr[i]: continue
        k = next((j for j in range(i + 2, min(n - 101, i + 60)) if L[j] <= top), None)
        if k is None: continue
        tp = H[i:k+1].max(); st = L[i-1]; w = walk(O, H, L, C, k, [top, (top + bot) / 2, bot], st, tp)
        if w is None or tp <= top: continue
        a = np.searchsorted(si, i - 100); z = np.searchsorted(si, i - 4, side="right"); ps = sp[a:z]; near = ps[(ps >= bot - .25 * atr[i]) & (ps <= top + .25 * atr[i])]; ov = any((np.abs(ps - p) <= .5 * atr[i]).sum() >= 3 for p in near); q = []
        for m in rng.integers(max(110, k - 1000), min(n - 102, k + 1000), 6): f = C[m] / top; v = walk(O, H, L, C, m + 1, [1e12, (top + bot) / 2 * f, bot * f], st * f, tp * f); q.append(v) if v is not None else None
        out.append((k, w * lev, np.mean(q) * lev if q else np.nan, np.mean(np.array(q) > 0) if q else np.nan, ov, max(b[i-1], b[i+1]) <= .4 * b[i]))
    x = pd.DataFrame(out, columns=["k", "p", "r", "rw", "ov", "third"]); x["d"] = D.index[x.k]; return x
def show(nm, x):
    f = lambda z: f"{len(z)}번 {(z.p>0).mean():.0%} {z.p.mean()*100:+.2f} (아무 때 {z.rw.mean():.0%} {z.r.mean()*100:+.2f})" if len(z) > 4 else f"{len(z)}번"
    print(f"{nm}: 전체 {f(x)} | 겹침 {f(x[x.ov])} | 1/3 {f(x[x.third])} | 1/3+겹침 {f(x[x.third & x.ov])}")
if mode in ("5m", "15m"): xs = {t: test(get(t, "range=60d", mode, "true")) for t in ("SOXL", "TQQQ")}
if mode == "60m": xs = {t: test(get(t, "range=730d", "60m", "false")) for t in ("SOXL", "TQQQ")}
if mode == "1d":
    X = pd.read_pickle(f"{SP}/set4/idx.pkl"); X["IXIC"] = pd.read_pickle(f"{SP}/tl/ixic_now.pkl"); xs = {t: test(X[t]["1999-06-01":], 3) for t in X}
for t, x in xs.items(): show(f"[{mode}] {t}", x)
al = pd.concat(xs.values()); show(f"[{mode}] 합", al)
if mode == "1d": show("   2013~", al[al.d >= "2013"])
