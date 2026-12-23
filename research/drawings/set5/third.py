"""양옆 캔들이 각각 가운데의 X 이하일 때만 FVG. 겹침/FVG만. 확률(5% 먼저) + 손익(첫 캔들 저점 손절, 직전 고점 익절): 3분할 / 처음 닿을 때 전부"""
import sys, numpy as np, pandas as pd
SP, k = sys.argv[1], sys.argv[2]; src = open(f"{SP}/sf/ov.py").read(); a = "(big is None or b[t-2] > big * (b[t-3] + b[t-1]))"; assert a in src
src = src.replace(a, "(SIDE is None or max(Z[t-3], Z[t-1]) <= SIDE * Z[t-2])").replace('for k in KS}\ndef flip', 'for k in KS if k == ONLY}\ndef flip'); src = src[:src.index("if __name__")]; g = {"SIDE": None, "Z": None, "ONLY": k, "__name__": "x"}; sys.argv = ["x", SP, "none"]; exec(src, g); R = g["R"]
D, W, LN = g["DT"][k]; LV = g["levels"](W, LN, .015, 3, True); A = [D[c].values for c in "ohlc"] + [D.c.shift(1).values]; O, H, L, C, P = A; ix = D.index; rows = []; sz = {"몸통": (W.c - W.o).abs().values, "꼬리까지": (W.h - W.l).values}
for how, side in ((None, None), ("몸통", 1/3), ("몸통", .4), ("몸통", .5), ("꼬리까지", .4), ("꼬리까지", .5)):
    g["SIDE"], g["Z"] = side, sz.get(how); rng = np.random.default_rng(6)
    for j, e, kind, sk, bot, top, st, t, sv in g["events"](D, W, LV):
        if kind == "지지대만" or ix[j] < pd.Timestamp("2000") or j + 25 > len(C): continue
        a = ix.searchsorted(W.index[t-1], side="right"); near = H[max(0, a-15):j+1].max(); lo, hi = max(300, j - 500), min(len(C) - 132, j + 500); q = rng.integers(lo, hi, 15) if hi > lo else []
        r = dict(k=k, d=ix[j], kind=kind, rule=f"{how or '조건 없음'} {'' if side is None else round(side, 2)}", w=g["outcome"](D, j, e, .05), b=np.nanmean([g["outcome"](D, m, C[m], .05) for m in q]) if len(q) else np.nan)
        for nm, lv in (("3분할", [top, (top + bot) / 2, bot]), ("전부", [top])):
            z = R.walk(A, j, lv, st, near, near, "먼"); r[nm] = z[0] if z else np.nan; r["n" + nm] = z[2] if z else 0; v = [R.walk(A, m + 1, [1e9] + [x * C[m] / top for x in lv[1:]], st * C[m] / top, near * C[m] / top, near * C[m] / top, "먼") for m in q]; v = [x[0] for x in v if x]; r["r" + nm] = np.mean(v) if v else np.nan
        rows.append(r)
pd.DataFrame(rows).to_pickle(f"{SP}/sf/third_{k}.pkl")
# 후보
if True:
    wk = lambda m: pd.Timedelta(weeks=m); Q = pd.read_pickle(f"{SP}/set4/sent.pkl"); old = [(q["d"] - wk(260), q["d"]) for q in Q.values()]; done = [pd.Timestamp(z) for z in ("2008-07-11", "2006-10-06", "2014-06-06", "2016-04-01", "2019-04-05", "2018-01-26", "2011-07-29", "2012-11-23", "2004-05-07", "2019-09-06", "2022-07-29", "2024-11-15")]; b = sz["몸통"]; o = []
    for i in range(300, len(W) - 28):
        top, bot = W.l.values[i+1], W.h.values[i-1]; e = W.index[i+1]
        if top / bot - 1 < .008 or max(b[i-1], b[i+1]) > .4 * b[i] or e < pd.Timestamp("2000-06-01") or any(abs((e - z).days) < 120 for z in done): continue
        s = [v for v in LV[i+2] if bot * .99 <= v[1] <= top * 1.005]
        if s: o.append(dict(t=k, i=i, end=e, top=top, bot=bot, st=W.l.values[i-1], sup=s[0], leak=any((e - wk(104) < d + wk(26) and d < e) or (p < e + wk(26) and e < d) for p, d in old)))
    pd.DataFrame(o).to_pickle(f"{SP}/sf/c13_{k}.pkl")
