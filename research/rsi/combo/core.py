import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/rsi"); from rsi_bt import bars, rsi; FEE = .002
AG = dict(o="first", h="max", l="min", c="last"); TF = (5, 10, 15, 30, 60); WAIT = {5: 60, 10: 50, 15: 40, 30: 32, 60: 28, 240: 30, 1440: 30}
def rs(z, m): return z.resample(f"{m}min" if m < 1440 else "1D").agg(AG).dropna()
def setups(D, m, kind, big=1.5, body=.35):
    """롱 자리. 돌려주는 값: 완성 시각(셋째 캔들 끝), 살 값, 손절, 익절, 칸 위아래"""
    o, h, l, c = (D[k].values for k in "ohlc"); n = len(c); tr = np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]; A = pd.Series(tr).rolling(20).mean().values; b = c - o; r = rsi(D.c).values; T = D.index; end = (T + pd.Timedelta(minutes=m)).tz_localize(None); out = []
    eng = np.zeros(n, bool); eng[1:] = (b[:-1] < 0) & (b[1:] > 0) & (o[1:] <= c[:-1] + 1e-9) & (c[1:] >= o[:-1] - 1e-9) & (b[1:] > -b[:-1]); eng[2:] &= -b[1:-1] >= body * A[:-2]
    lowr = pd.Series(r).rolling(5, min_periods=1).min().values
    th = np.r_[np.nan, A[:-1]] * (big if kind == 'D' else 1.)
    for i in np.where(b >= th)[0]:
        if i < 25 or i >= n - 1: continue
        a = A[i-1]
        if kind == "D":
            if not (b[i] >= big * a): continue
            q = [x for x in range(i, i - 5, -1) if eng[x]]
            if not q: continue
            mm = q[0]; k = mm - 1
            if l[mm:i+1].min() < l[k]: continue
            px, st = h[k], min(l[k], l[mm]); tp = px + 2 * (px - st); e = i
            if c[i] <= px: continue
        else:
            bot, top = h[i-1], l[i+1]; g = top - bot; strict = kind == "A"
            if g < (.7 if strict else .3) * a or b[i] < (1.5 if strict else 1.) * a or not (b[i-1] > 0 and b[i+1] > 0) or b[i] <= b[i-1] + b[i+1]: continue
            if max(0, min(h[i], top) - max(l[i], bot)) / g < .95 or T[i-1].date() != T[i+1].date() and m < 240: continue
            e = i + 1; k = None
            if kind == "A":
                if not eng[i-1] or h[i-2] <= bot or h[i-2] - l[i-2] > 1.5 * g: continue
                k = i - 2
            elif kind == "B":
                q = [x for x in range(i, i - 5, -1) if eng[x] and l[x:i+1].min() >= l[x-1] - 1e-9 and h[x-1] >= bot - .25 * a and l[x-1] < top]
                if not q: continue
                k = q[0] - 1
            px = min(top, max(h[k], bot)) if k is not None else top; st = min(l[i-1], l[k]) if k is not None else l[i-1]; tp = bot + 2 * g
            if tp <= px: tp = px + 2 * g
        out.append((end[e], px, st, tp, e, lowr[k if kind != "C" else i-1] if kind != "C" else lowr[i-1], m))
    return pd.DataFrame(out, columns="t px st tp e lowr m".split())
