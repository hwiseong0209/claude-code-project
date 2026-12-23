"""주봉 5년. 깨진 지지선은 더 앞쪽(저점이 높아지기 시작한) 저점까지 포함해 세 점 이상 맞으면 그 선을 씀(사용자 교정). 지수 이름도 가림. 답이 다른 그림에 보이지 않게 뽑음"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; src = open(f"{SP}/set2/wgen.py").read(); g = {"__name__": "x"}; exec(src, g); draw, cands, N = g["draw"], g["cands"], 260
def two(x):
    cs, at = cands(x); L, C = x.l.values, x.c.values; n = len(x); c = C[-1]; v = lambda z: at(z[1], n-1) / c - 1; out = []
    lows = [i for i in range(4, n - 4) if L[i] == L[i-4:i+5].min()]
    for z in cs:
        if z[0] == "깨진":
            _, _, a2, p2 = z[1]
            for a1 in sorted([i for i in lows if a2 - 104 <= i < a2 and L[i] < L[a2] and L[i+1:a2].min() > L[i]]):
                m = (L[p2] - L[a1]) / (p2 - a1); r = (L[a1], m, a1, p2); k = np.arange(a1, p2 + 1)
                if abs(L[a2] / at(r, a2) - 1) <= .025 and (L[k] >= at(r, k) * .975).all(): z = ("깨진", r, [a1, a2, p2]); break
            r = z[1]
            if (C[-8:] > at(r, np.arange(n-8, n)) * 1.0).any(): continue                    # 이미 되찾은 선은 저항이 아님
        out.append(z)
    up = sorted([z for z in out if z[0] != "지지" and -.005 <= v(z) <= .12], key=lambda z: (round(v(z) / .015), -(len(z[2]) if len(z) > 2 else 0))); dn = sorted([z for z in out if z[0] == "지지" and -.15 <= v(z) <= .005], key=lambda z: -v(z))
    return up[:1] + dn[:1], v
if __name__ == "__main__":
    I = pd.read_pickle(f"{SP}/set4/idx.pkl"); WK = {k: d.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna() for k, d in I.items()}; WK['IXIC'] = pd.read_pickle(f'{SP}/tl/ixic_now.pkl')['1995-01-01':].resample('W-FRI').agg(dict(o='first', h='max', l='min', c='last')).dropna(); rng = np.random.default_rng(); got, tr = [], 0
    while len(got) < 9 and tr < 1500:
        tr += 1; t = list(WK)[rng.integers(len(WK))]; W = WK[t]; e = int(rng.integers(N + 5, len(W) - 27)); d = W.index[e-1]
        if d < pd.Timestamp("2001-06-01") or pd.Timestamp("2020-01-01") <= d or any(abs((d - pd.Timestamp(z)).days) < 230 for z in ("2008-07-11", "2006-10-06", "2014-06-06", "2016-04-01", "2016-07-29", "2018-01-26", "2011-07-29", "2012-11-23", "2004-05-07")) or sum(q["t"] == t for q in got) >= 3 or any(abs((d - q["d"]).days) < 330 for q in got): continue
        if any(q["t"] == t and not (d + pd.Timedelta(weeks=26) < q["d"] - pd.Timedelta(weeks=N) or q["d"] + pd.Timedelta(weeks=26) < d - pd.Timedelta(weeks=N)) for q in got): continue
        w = W.iloc[e-N:e]; s = 1000 / w.c.iloc[0] * rng.uniform(.6, 1.8); x = (w * s).reset_index(drop=True); ls, v = two(x)
        if len(ls) < 2 or min(abs(v(z)) for z in ls) > .025 or x.h.max() / x.l.min() > 3.2: continue
        got.append(dict(t=t, e=e, d=d, s=s, x=x, ls=ls))
    pd.to_pickle(got, f"{SP}/set4/pool.pkl"); print("뽑음", len(got), "시도", tr)
    for i, q in enumerate(got): print(i, round(q["x"].c.iloc[-1]), [(z[0], len(z[2]) if len(z) > 2 else "") for z in q["ls"]], draw(q["x"], q["ls"], str(i), f"{SP}/set4/p{i}.png", 60))
    from PIL import Image
    ims = [Image.open(f"{SP}/set4/p{i}.png") for i in range(len(got))]; w, h = ims[0].size; M = Image.new("RGB", (w * 3, h * 3), "white")
    for i, im in enumerate(ims): M.paste(im, ((i % 3) * w, (i // 3) * h))
    M.save(f"{SP}/set4/pool.png")
