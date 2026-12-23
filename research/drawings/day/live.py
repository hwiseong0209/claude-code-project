import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import lab2 as Lb
X = pd.read_pickle(f"{SP}/day/bars2.pkl")
for iv in ("5m", "15m", "60m"):
    E = X[("SOXL", iv)]; O, H, L, C = (E[k].values for k in "ohlc"); up = C > pd.Series(C).rolling(200).mean().values; cur = X[("SOXL", "5m")].c.iloc[-1]; print(iv, "지금", round(cur, 2), E.index[-1])
    for sd in (1, -1):
        o, c = sd * np.log(O), sd * np.log(C); h, l = (np.log(H), np.log(L)) if sd > 0 else (-np.log(L), -np.log(H)); atr = pd.Series(np.r_[h[0] - l[0], np.maximum(h[1:], c[:-1]) - np.minimum(l[1:], c[:-1])]).rolling(20).mean().values
        for i, top, bot, st, ov, bk, side, three, sz, gap in Lb.find(E, sd):
            if gap < 1 or sz < 1.5: continue
            A = atr[i-1]; m = next((m for m in (i-1, i-2, i-3) if c[m-1] < o[m-1] and c[m] > o[m] and o[m] <= c[m-1] + .05 * A and c[m] >= o[m-1]), None)
            if m is None or h[m-1] < sd * np.log(bot) - .5 * A: continue
            later = X[("SOXL", "5m")]; later = later[later.index > E.index[i+1]]; w = np.r_[L[i+2:], later.l.values] if sd > 0 else np.r_[H[i+2:], later.h.values]
            if (sd * (w - st) <= 0).any(): continue
            print("  ", "롱" if sd > 0 else "숏", E.index[i].strftime("%y-%m-%d %H:%M"), f"FVG {min(top,bot):.2f}~{max(top,bot):.2f} OB {L[m-1]:.2f}~{H[m-1]:.2f} 손절 {st:.2f}", "지저O" if ov or bk else "지저X", "3색" if three else "색X", "추세O" if bool(up[i+1]) == (sd > 0) else "추세X", "이미 닿음" if (sd * (w - top) <= 0).any() else "안 닿음")
