import sys, json, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22")
import sweep as SW
S = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
r = json.load(open(f"{S}/v22/data/IRX_long.json"))["chart"]["result"][0]
ir = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna(); ir = ir[~ir.index.duplicated(keep="last")]
irf = ir.reindex(SW.idx, method="ffill"); d3 = (irf - irf.shift(63)).fillna(0).to_numpy()
def sig_block(p, thr):
    import numpy as np
    a = pd.Series(p).rolling(250).mean().to_numpy(); n = len(p); gpk = pd.Series(p / a - 1).rolling(250, min_periods=1).max().to_numpy()
    s = np.zeros(n, bool); j = 20; st = None
    while j < n:
        if st is None:
            lo_i = j - 19 + int(np.argmin(p[j - 19:j + 1])); lo = p[lo_i]
            ok = not np.isnan(a[lo_i]) and lo < a[lo_i] and p[j] >= lo * 1.1 and lo_i < j and lo / a[lo_i] - 1 > -0.2
            if ok: ok = not np.isnan(a[j - 20]) and a[j] / a[j - 20] - 1 >= -0.005
            if ok and gpk[j] > 0.4: ok = False
            if ok and thr is not None and d3[j] >= thr: ok = False
            if ok: st = (j, lo)
        if st is not None:
            if j - st[0] >= 40 or p[j] <= st[1]: st = None
            else: s[j] = True
        j += 1
    return np.r_[False, s[:-1]]
for t in (None, 0.25, 0.30, 0.35, 0.40, 0.50):
    ev = SW.events(sig_block(SW.p, t))
    print(f"단기금리3개월≥{t} | 전체 {SW.summ(ev)} | 86~09 {SW.summ(ev, '1900', '2010')} | 10~ {SW.summ(ev, '2010')}")
print("최근 단기금리 3개월 변화:", " ".join(f"{d:%m/%d} {v:+.2f}" for d, v in (ir - ir.shift(63)).dropna().iloc[-8:].items()))
