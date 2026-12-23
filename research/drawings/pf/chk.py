"""엔진과 따로 짠 느린 계산이 같은지"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/pf"); import eng
E = pd.read_pickle(f"{SP}/pf/dev.pkl"); g = np.random.default_rng(3); bad = tot = 0
for t in ("SOXX", "XLE", "SPY"):
  for sd in ("롱", "숏"):
    D = E[t] if sd == "롱" else eng.flip(E[t]); nm, M, atr, m5 = eng.feats(D); X = eng.outcomes(D, atr, m5, 0.); O, H, L, C = (D[k].values for k in "ohlc"); n = len(C)
    for q in g.integers(0, len(eng.CFG), 150):
        e, s, x = eng.CFG[q]
        for i in g.integers(250, n - 30, 6):
            P = None; j = i + 1
            if e == "종가": P = C[i]
            elif e == "다음시가": P = O[j]
            elif e == "돌파": P = max(O[j], H[i]) if H[j] > H[i] else None
            else:
                lim = C[i] - float(e.split("-")[1]) * atr[i]; P = min(O[j], lim) if L[j] <= lim else None
            r = np.nan
            if P is not None:
                S = L[i] - .02 * atr[i] if s == "봉저점" else P - float(s[:-3]) * atr[i]
                if S < P * .9995:
                    T = P + float(x[0]) * (P - S) if x[-1] == "R" else None; mx = int(x[:-1]) if x[-1] == "봉" else 10; tr = S
                    for k in range(1, mx + 1):
                        b = i + k; ent = k == 1 and e != "종가"
                        if L[b] <= tr: r = (tr if ent else min(O[b], tr)) / P - 1; break
                        if T and H[b] >= T and not (ent and e[:3] == "지정가"): r = (T if ent else max(O[b], T)) / P - 1; break
                        if k == mx or (x == "5선위" and C[b] > m5[b]) or (x == "전봉고가위" and C[b] > H[b-1]): r = C[b] / P - 1; break
                        if x == "전봉저점따라": tr = max(tr, L[b])
            a = X[q, i]; tot += 1; bad += not ((np.isnan(a) and np.isnan(r)) or abs(a - r) < 1e-5)
print("대조", tot, "불일치", bad)
