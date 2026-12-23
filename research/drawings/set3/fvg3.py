import sys, numpy as np, pandas as pd
SP = sys.argv[1]; src = open(f"{SP}/set3/fvg2.py").read(); src = src[:src.index("A = {}")]
src = src.replace('r["아무날"] = np.mean(g)', '''hb = []
        for m in rng.integers(max(1, k - 500), min(len(D) - 135, k + 500), 30) if dnn > 0 else []:
            e = C[m]; v = 1.0; f = None
            for j in range(m + 1, m + 131):
                if L[j] <= e * (1 - dnn): f = v * (1 + 3 * (min(O[j], e * (1 - dnn)) / P[j] - 1)); break
                v *= 1 + 3 * (C[j] / P[j] - 1)
            hb.append((f or v) * .999 / 1.001 - 1)
        r["보유아무날"] = np.mean(hb) if hb else np.nan
        r["아무날"] = np.mean(g)'''); g = {"__name__": "x"}; exec(src, g)
for k in ("IXIC", "RUT", "SOX", "N225", "KS11", "GDAXI", "HSI"):
    x = g["go"](g["X"][k], .005); y = x["보유손익"].sort_values()
    for nm, z in (("2000~", x), ("2013~", x[x.d >= "2013"])): y = z["보유손익"].sort_values(); print(k, nm, f"{len(z)}번 전고점익절 {z['전고점손익'].mean()*100:+.1f} (아무날 {z['아무날'].mean()*100:+.1f}) | 26주 보유 승 {(y>0).mean():.0%} {y.mean()*100:+.1f} 최고2제외 {y[:-2].mean()*100:+.1f} 중앙 {y.median()*100:+.1f} (아무날 {z['보유아무날'].mean()*100:+.1f})")
