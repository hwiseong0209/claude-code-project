"""이상적 구간: 저항(고점 2번 이상, 폭 tol 안, 그동안 종가로 못 뚫음)을 가운데 큰 캔들이 뚫으며 생긴 FVG로 되돌아올 때 3분할 매집. 손절 첫 캔들 저점.
첫 캔들 종가 < 저항, 셋째 종가 > 저항, FVG 바닥 ≤ 저항 ≤ FVG 위×1.03. 3배, 수수료 뺌, 전체 돈. 아무 날 = 앞뒤 2년 같은 간격·같은 폭"""
import sys, numpy as np, pandas as pd
SP, key = sys.argv[1], sys.argv[2]; sys.path.insert(0, f"{SP}/sf"); import run as R
def setups(W, look, tol, side, w=4, nt=2, up=1.03, mn=.003):
    o, h, l, c = (W[k].values for k in "ohlc"); b = np.abs(c - o); hi = np.array([i for i in range(w, len(W) - w) if h[i] == h[i-w:i+w+1].max()]); out = []
    for i in range(30, len(W) - 1):
        top, bot = l[i+1], h[i-1]
        if top / bot - 1 <= mn or c[i] <= o[i] or (side and max(b[i-1], b[i+1]) > side * b[i]): continue
        ps = hi[(hi >= i - look) & (hi <= i - w - 1)]; best = None
        for q in ps:
            r = h[q]
            if not (bot <= r * 1.003 and r <= top * up and c[i-1] < r < c[i+1]): continue
            m = [z for z in ps if abs(h[z] / r - 1) <= tol]
            if len(m) >= nt and c[min(m):i].max() <= max(h[z] for z in m) * 1.005 and (best is None or len(m) > best[1]): best = (max(h[z] for z in m), len(m))
        if best: out.append((i, top, bot, l[i-1], best[0], best[1]))
    return out
def trades(D, W, S, win, seed=1, start="2000"):
    A = [D[k].values for k in "ohlc"] + [D.c.shift(1).values]; O, H, L, C, P = A; ix = D.index; rng = np.random.default_rng(seed); out = []; last = -1; n = len(C)
    for i, top, bot, st, r, m in S:
        if W.index[i] < pd.Timestamp(start): continue
        a = ix.searchsorted(W.index[i+1], side="right"); k = next((j for j in range(a, min(n, a + win)) if L[j] <= top), None)
        if k is None: out.append(dict(d=W.index[i], ret=False)); continue
        if k <= last or k + 5 > n: continue
        near = H[max(0, a-3):k+1].max(); lv = [top, (top + bot) / 2, bot]; q = dict(d=ix[k], i=i, ret=True, dn=1 - st / top, r=r, m=m); T = {"고점": (near, near, "먼"), "10%": (top * 1.1, top * 1.1, "먼"), "고점70": (near, near * 1.1, "70"), "26주": (1e12, 1e12, "먼")}
        lo, hi_ = max(300, k - 500), min(n - 132, k + 500); rr = rng.integers(lo, hi_, 12) if hi_ > lo else []; ok = True
        for nm, (nr, fr, mode) in T.items():
            z = R.walk(A, k, lv, st, nr, fr, mode)
            if z is None: ok = False; break
            q[nm] = z[0]; q["n"] = z[2]; v = [R.walk(A, x + 1, [1e12] + [y * C[x] / top for y in lv[1:]], st * C[x] / top, nr * C[x] / top, fr * C[x] / top, mode) for x in rr]; v = [y[0] for y in v if y]; q["r" + nm] = np.mean(v) if v else np.nan; q["w" + nm] = np.mean(np.array(v) > 0) if v else np.nan
            if nm == "고점": last = z[1]
        if ok: out.append(q)
    return pd.DataFrame(out)
def line(nm, x):
    if not len(x): return f"{nm}: 0번"
    y = x[x.ret == True]; s = f"{nm}: 생긴 것 {len(x)} 되돌아온 것 {len(y)}"
    if len(y) < 3: return s
    for t in ("고점", "10%", "고점70", "26주"): s += f" | {t} {(y[t]>0).mean():.0%} {y[t].mean()*100:+.1f} (아무 날 {y['w'+t].mean():.0%} {y['r'+t].mean()*100:+.1f})"
    return s
if __name__ == "__main__":
    KS = ("IXIC", "GSPC", "DJI", "RUT", "SOX"); tf, side, tol = key.split(","); side = None if side == "x" else float(side); tol = float(tol); xs = []
    for k in KS:
        D, W, _ = R.load(SP, k); B = W if tf == "w" else D[D.index >= "1998"]; S = setups(B, 104 if tf == "w" else 250, tol, side); x = trades(D, B, S, 130 if tf == "w" else 60); x["k"] = k; xs.append(x)
    x = pd.concat(xs); x.to_pickle(f"{SP}/sf/brk_{key}.pkl"); print(line(f"[{'주봉' if tf=='w' else '일봉'} 양옆≤{side} 폭{tol:.1%}]", x)); print(line("     2013~", x[x.d >= "2013"])); print(line("     2000~12", x[x.d < "2013"])); print(line("     나스닥", x[x.k == "IXIC"]))
