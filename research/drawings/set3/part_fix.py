"""70% 먼저 익절 + 나머지 손절을 평단으로. 자리: 깨진 지지선·하락선 숏, 지지선 롱(주봉 선, 나스닥). 선 1.5% 앞에서 한 번에 진입, 손절 선 ±2%.
가까운 목표 = 진입 전 10거래일 저점(숏)/고점(롱). 먼 목표 = 130일 저점/고점. 진입일은 종가로만 손절, 같은 날 목표·손절이 겹치면 손절. 수수료 뺌"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; src = open(f"{SP}/tp/cut2.py").read(); src = src[:src.index("RULES = (")]; sys.argv = ["x", SP, "0.001", "0.10", "0.05"]; g = {"__name__": "x"}; exec(src, g)
O, H, L, C, pc, N, dates, wk, val, LN, RB, RN, W = (g[k] for k in ("O", "H", "L", "C", "pc", "N", "dates", "wk", "val", "LN", "RB", "RN", "W")); F = .001
def entries(X, side):
    LV = g["series"](X); out, armed, i = [], False, 1
    while i < N:
        lv = LV[i]
        if np.isnan(lv): armed = False; i += 1; continue
        if (C[i] >= lv * 1.06 if side > 0 else C[i] <= lv * .94): armed = True
        t = lv * (1 + side * .015)
        if armed and (L[i] <= t if side > 0 else H[i] >= t) and not (C[i] >= lv * 1.06 if side > 0 else C[i] <= lv * .94): out.append((i, min(O[i], t) if side > 0 else max(O[i], t))); armed = False
        i += 1
    return out
def run(X, side, i0, e, mode):
    near = H[max(0, i0-10):i0].max() if side > 0 else L[max(0, i0-10):i0].min(); far = H[max(0, i0-130):i0].max() if side > 0 else L[max(0, i0-130):i0].min(); r = X[wk[i0]]; rest, got, be, b = 1.0, 0.0, False, None; v = 1.0
    p = 1 + 3 * side * (e / pc[i0] - 1); ok = side * (near / e - 1) > .01
    for i in range(i0, min(N, i0 + 130)):
        lev = lambda q: v * (1 + 3 * side * (q / pc[i] - 1)); nt = lambda q: lev(q) * (1 - F) / (p * (1 + F)) - 1
        s = val(r, i0) * (1 - side * .02) if FIX == 1 else (max if side > 0 else min)(val(r, i), val(r, i0)) * (1 - side * .02) if FIX == 2 else e * (1 - side * .02) if FIX == 3 else val(r, i) * (1 - side * .02)
        if be: s = max(s, e) if side > 0 else min(s, e)
        if be and mode == "70+주": k = slice(max(0, i - 5), i); s = max(s, L[k].min()) if side > 0 else min(s, H[k].max())
        if i == i0: hit = side * (C[i] - s) <= 0; q = C[i]
        else: hit = (L[i] <= s if side > 0 else H[i] >= s); q = min(O[i], s) if side > 0 else max(O[i], s)
        if hit: return got + rest * nt(q)
        if i > i0:
            rn = (H[i] >= near if side > 0 else L[i] <= near) and ok
            if mode in ("70+평단", "70+주", "가까운 데서 전부") and not be and rn:
                f = 1.0 if mode == "가까운 데서 전부" else .7; q = max(O[i], near) if side > 0 else min(O[i], near); got += f * nt(q); rest -= f; be = True
                if rest <= 1e-9: return got
            if (H[i] >= far if side > 0 else L[i] <= far) and side * (far / e - 1) > .01 and mode != "1~2일": q = max(O[i], far) if side > 0 else min(O[i], far); return got + rest * nt(q)
            if mode == "1~2일":
                if b is not None: return got + rest * nt(C[i])
                if side * (C[i] - pc[i]) > 0: b = i; got += .5 * nt(C[i]); rest = .5
        v = lev(C[i])
    return got + rest * (v * (1 - F) / (p * (1 + F)) - 1)
for FIX, fn in ((0, '선 따라 움직임'), (1, '들어갈 때 선 2%에 고정'), (3, '산 가격에서 2%')):
  for nm, X, side in (("깨진 지지선 숏", RB, -1), ("꼭지 하락선 숏", RN, -1), ("지지선 롱", LN, 1)):
      E = entries(X, side)
      for per, a, z in (("2000~", "2000", "2100"), ("2013~", "2013", "2100"), ("86~99", "1986", "2000")):
          e = [(i, q) for i, q in E if pd.Timestamp(a) <= dates[i] < pd.Timestamp(z)]; o = []
          for m in ("먼 전고점까지", "가까운 데서 전부", "70+평단", "1~2일"):
              x = np.array([run(X, side, i, q, m) for i, q in e]); o.append(f"{m} {(x>0).mean():.0%} {x.mean()*100:+.1f} (최고2제외 {np.sort(x)[:-2].mean()*100:+.1f}, 최악 {x.min()*100:.0f})")
          print(f"[{fn} / {nm} {per}] {len(e)}번 | " + " | ".join(o))
  