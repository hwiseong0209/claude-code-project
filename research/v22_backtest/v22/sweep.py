"""반등 규칙 변형: maxd = 바닥에서 +10%까지 걸린 거래일 상한 (빠른 반등만)"""
import sys, json, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
S = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
def ld(path):
    r = json.load(open(path))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    return s[~s.index.duplicated(keep="last")]
def sig(p, u=0.10, N=20, g=-0.20, hold=40, slope=-0.005, bubble=0.40, maxd=None, lag=1):
    a = pd.Series(p).rolling(250).mean().to_numpy(); n = len(p)
    gpk = pd.Series(p / a - 1).rolling(250, min_periods=1).max().to_numpy()
    s = np.zeros(n, bool); j = N; st = None
    while j < n:
        if st is None:
            lo_i = j - N + 1 + int(np.argmin(p[j - N + 1:j + 1])); lo = p[lo_i]
            ok = not np.isnan(a[lo_i]) and lo < a[lo_i] and p[j] >= lo * (1 + u) and lo_i < j and lo / a[lo_i] - 1 > g
            if ok and slope is not None: ok = j >= 20 and not np.isnan(a[j - 20]) and a[j] / a[j - 20] - 1 >= slope
            if ok and bubble is not None and gpk[j] > bubble: ok = False
            if ok and maxd is not None and j - lo_i > maxd: ok = False
            if ok: st = (j, lo)
        if st is not None:
            if j - st[0] >= hold or p[j] <= st[1]: st = None
            else: s[j] = True
        j += 1
    return np.r_[np.zeros(lag, bool), s[:-lag]] if lag else s
ndx = ld(f"{S}/bounce/data/%5ENDX.json"); irx = ld("/home/user/quant/data/raw/yahoo/%5EIRX.json")
idx = ndx.index; p = ndx.to_numpy(); n = len(p)
rate = (irx / 100).reindex(idx, method="ffill").fillna(0.04); r1 = ndx.pct_change().fillna(0); tq = 3 * r1 - (2 * rate + 0.0095) / 252
def events(bon, start_day=3):
    out = []; i = 1
    while i < n:
        if bon[i] and not bon[i - 1]:
            j = i
            while j < n and bon[j]: j += 1
            days = list(range(i, j)); ex = min(j, n - 1)
            ent = next((d for d in days[start_day - 1:] if r1.iloc[d] <= 0), None)
            if ent is not None and j < n: out.append((idx[i], (1 + tq.iloc[ent + 1:ex + 1]).prod() - 1))
            i = j
        i += 1
    return out
def summ(ev, a="1900", b="2100"):
    v = np.array([g for d, g in ev if pd.Timestamp(a) <= d < pd.Timestamp(b)])
    if not len(v): return "0번"
    return f"{len(v):2d}번 {int((v > 0).sum()):2d}승 {(v > 0).mean() * 100:3.0f}% 평균{v.mean() * 100:+5.1f} 최악{v.min() * 100:+5.1f} 합계x{np.prod(1 + v):.1f}"
if __name__ == "__main__":
    for md in (None, 20, 18, 17, 16, 15, 14, 12, 10):
        ev = events(sig(p, maxd=md))
        print(f"maxd {str(md):4s} | 전체 {summ(ev)} | 86~09 {summ(ev, '1900', '2010')} | 10~ {summ(ev, '2010')}")
    ev = events(sig(p, maxd=16)); print("maxd16 사건:", " ".join(f"{d:%Y-%m}{g * 100:+.0f}" for d, g in ev))
