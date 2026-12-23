"""SOXL RSI30/수익+40/-20%: 두 번에 나눠 사기, 나눠 팔기. 수익률은 계획한 돈 전체 기준."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; FEE = .002
def sim(b, add=None, stopby="first", stop=.2, s2=None, rest="stop", w1=.5):
    r, c, l, o, h = b.r.values, b.c.values, b.l.values, b.o.values, b.trd.values; n = len(b); T, i, armed, K, eq = [], 15, True, 1., np.ones(n)
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and r[i] <= 30 and h[i]): eq[i] = K; i += 1; continue
        P = [(c[i], w1 if add else 1.)]; p0 = c[i]; got = 0.; left = 1.; j = i; st = half = False; eq[i] = K * (1 - FEE * P[0][1]); lo = 0.
        val = lambda x: got + left * sum(w * (x / p - 1 - FEE) for p, w in P)
        while j + 1 < n:
            j += 1
            if add and len(P) == 1 and add[0] == "px" and l[j] <= p0 * (1 - add[1]): P.append((min(o[j], p0 * (1 - add[1])), 1 - w1))
            W = sum(w for _, w in P); av = W / sum(w / p for p, w in P); lv = (p0 if stopby == "first" else av) * (1 - stop)
            if half and rest == "even": lv = av * (1 + FEE)
            if l[j] <= lv: x = min(o[j], lv); got = val(x); left = 0; st = not half; lo = min(lo, got); break
            lo = min(lo, val(l[j]))
            if h[j]:
                if not half and r[j] >= 40 and c[j] / av - 1 - FEE > 0:
                    if s2 is None or r[j] >= s2: got = val(c[j]); left = 0; break
                    got += .5 * val(c[j]); left = .5; half = True
                elif half and r[j] >= s2: got = val(c[j]); left = 0; break
                elif add and len(P) == 1 and add[0] == "rsi" and r[j] <= add[1]: P.append((c[j], 1 - w1))
            eq[j] = K * (1 + val(c[j]))
        R = got if left == 0 else val(c[-1]); K *= 1 + R; eq[j] = K; T.append(dict(d=b.index[i], e=b.index[j], r=R, lo=lo, n=len(P), stop=st, open=left > 0)); armed = not st; i = j + 1
    return pd.DataFrame(T), eq
def g(t, eq):
    v = t.r; dd = (eq / np.maximum.accumulate(eq) - 1).min(); hd = (t.e - t.d).dt.total_seconds() / 86400; ym = t.d.dt.strftime("%Y-%m"); h2 = v[ym >= "2026-07"]
    return f"{len(t):3d}번 {(v > 0).mean():4.0%} 평균 {v.mean():+.2%} 이길때 {v[v > 0].mean():+.1%} 질때 {v[v <= 0].mean():+.1%} 최악 {v.min():+.0%} 손절 {t.stop.sum()} 두번째산것 {(t.n == 2).sum()} 최장 {hd.max():.0f}일 | 계좌 {eq[-1] - 1:+.0%} 낙폭 {dd:+.0%} | 26하반기 {h2.mean():+.1%}"
if __name__ == "__main__":
    for H in (4, 2):
        b = pd.read_pickle(f"{SP}/rsi/b{H}.pkl"); print("#####", H * 60, "분"); print("한 번에          ", g(*sim(b))); t, e = sim(b, add=("px", .9), stop=.2); print("절반만 넣기(비교)  ", g(t, e))
        for sb in ("first", "avg"):
            for a in (("px", .05), ("px", .1), ("px", .15), ("rsi", 25), ("rsi", 20)): print(f"나눠사기 {a[0]} {a[1]:<4} 손절={sb:5s}", g(*sim(b, add=a, stopby=sb)))
        for rs in ("stop", "even"):
            for s in (45, 50, 55, 60): print(f"나눠팔기 40→{s} 나머지={rs:4s}", g(*sim(b, s2=s, rest=rs)))
        if H == 4: [print(f"둘 다 나누기 -10% / 40→{s}", g(*sim(b, add=("px", .1), s2=s, rest=rs))) for s in (50, 55) for rs in ("stop", "even")]
