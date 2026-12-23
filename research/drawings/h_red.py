"""H 빨간 선(2020 저점→2022-06 저점) 숏: 컷 여유별. 1/3씩 -3/-1.5/0, 익절 하락 1~2일 / 보유"""
import sys, pandas as pd, numpy as np
SP = sys.argv[1]; D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["2022-07-01":"2023-06-30"]; F = 0.001; ret = D.c.pct_change().fillna(0); SQ = ((1 - 3 * ret - .01 / 252).cumprod() * 100).values
O, H, L, C = (D[z].values for z in "ohlc"); pc = np.r_[np.nan, C[:-1]]; lv = np.array([6631.3 + (10565 - 6631.3) / 116 * (t - pd.Timestamp("2020-03-27")).days / 7 for t in D.index]); net = lambda p, r: r * (1 - F) / (p * (1 + F)) - 1
for buf in (0, .01, .015):
    for tp in ("1~2일", "선 -6%"):
        i = D.index.searchsorted(pd.Timestamp("2022-10-01")); log = []; armed = True; end = D.index.searchsorted(pd.Timestamp("2023-05-05"))
        while i <= end:
            if C[i-1] <= lv[i-1] * .985: armed = True
            if armed and H[i] >= lv[i]:                                   # 선에 닿으면 숏
                e = max(O[i], lv[i]); p = SQ[i-1] * (1 - 3 * (e / pc[i] - 1)); d0 = D.index[i].date(); j = i; armed = False; b = None
                if e > lv[i] * (1 + buf): i += 1; continue
                while True:
                    if H[j] > lv[j] * (1 + buf) + 1e-6: x = max(O[j], lv[j] * (1 + buf)) if j > i else lv[j] * (1 + buf); r = net(p, SQ[j-1] * (1 - 3 * (x / pc[j] - 1))); r = r if b is None else .5 * net(p, SQ[b]) + .5 * r; log.append((str(d0), "컷", round(r * 100, 1))); break
                    if tp == "1~2일":
                        if b is not None: log.append((str(d0), "익절", round((.5 * net(p, SQ[b]) + .5 * net(p, SQ[j])) * 100, 1))); break
                        if j > i and C[j] < pc[j]: b = j
                    elif L[j] <= lv[j] * .94: x = min(O[j], lv[j] * .94); log.append((str(d0), "익절", round(net(p, SQ[j-1] * (1 - 3 * (x / pc[j] - 1))) * 100, 1))); break
                    j += 1
                i = j + 1; continue
            i += 1
        print(f"컷 +{buf:.1%} 익절 {tp}: 합 {sum(l[2] for l in log):+.1f} {len(log)}번", log)
