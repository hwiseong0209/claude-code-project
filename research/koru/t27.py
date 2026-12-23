import sys, numpy as np, pandas as pd; SP = sys.argv[1]; src = open(f"{SP}/koru/t26.py").read(); pre = src.split('K = pd.read_pickle')[0]; exec(pre)
for name, L in (("KORU_pol1m", 1), ("EWY_pol1m", 3)):
    K = pd.read_pickle(f"{SP}/koru/{name}.pkl"); K.columns = [c.lower()[0] if c.lower() in ("open", "high", "low", "close", "volume") else c for c in K.columns]; K.index = K.index.tz_convert(Z); al = sorted(set(K.between_time("09:00", "09:15").index.date)); cn = [len(K[T(x, "09:00"):T(x, "09:15")]) for x in al]; print("==", name, K.index[0].date(), K.index[-1].date(), "날", len(al), "거래 있던 분 분포", np.percentile(cn, [10, 50, 90]))
    for need in (3, 6):
        rows = []
        for x, c in zip(al, cn):
            if x not in G.index or c < need: continue
            k = K[T(x, "08:30"):T(x, "09:20")].c; a, b = k[:T(x, "09:01")], k[T(x, "09:02"):T(x, "09:15")]
            if not len(a) or not len(b) or (T(x, "09:01") - a.index[-1]).seconds > 180: continue
            rows.append(dict(d=x, s=G.삼[x], h=G.닉[x], r=(b.iloc[-1] / a.iloc[-1] - 1) * L - FEE))
        W = pd.DataFrame(rows); print("  거래", need, "분↑ 쓸 수 있는 날", len(W)); [print(f"     {l:16s} {g(W.r[f(W.s, W.h)])}") for l, f in C.items() if len(W)]
