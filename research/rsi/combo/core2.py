import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/rsi"); from rsi_bt import bars, rsi; FEE = .002
AG = dict(o="first", h="max", l="min", c="last"); TF = (5, 10, 15, 30, 60); WAIT = {5: 60, 10: 50, 15: 40, 30: 32, 60: 28}
def rs(z, m): return z.resample(f"{m}min").agg(AG).dropna()
def setups2(D, m, tol=0., pc=True, big=1.5, body=.35):
    """오더블럭만. pc = 시가 대신 앞 봉 종가"""
    o, h, l, c = (D[k].values.astype(float) for k in "ohlc"); n = len(c); T = D.index.tz_localize(None); q = o.copy()
    if pc: ct = np.r_[False, np.diff(D.index.as_unit("s").asi8) == m * 60]; q[ct] = c[np.where(ct)[0] - 1]; h = np.maximum(h, q); l = np.minimum(l, q)
    tr = np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]; A = pd.Series(tr).rolling(20).mean().values; b = c - q; out = []
    for i in np.where(b >= big * np.r_[np.nan, A[:-1]])[0]:
        if i < 25: continue
        for mm in range(i, i - 5, -1):
            k = mm - 1; a = A[k-1]; t_ = tol * a
            if b[k] < 0 and b[mm] > -b[k] and q[mm] <= c[k] + t_ + 1e-9 and c[mm] >= q[k] - t_ - 1e-9 and -b[k] >= body * a:
                if l[mm:i+1].min() >= l[k] and c[i] > h[k]: out.append((T[i] + pd.Timedelta(minutes=m), h[k], min(l[k], l[mm]), 0., i, 0., m))
                break
    return pd.DataFrame(out, columns="t px st tp e lowr m".split())
