"""SOXL RSI30/수익+40/-20%: 두 번에 나눠 사기, 나눠 팔기. 수익률은 계획한 돈 전체 기준."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; FEE = .002
def sim(b, add=None, stopby="first", stop=.2, s2=None, rest="stop", w1=.5):
    r, c, l, o, h = b.r.values, b.c.values, b.l.values, b.o.values, b.trd.values; n = len(b); T, i, armed, K, eq = [], 15, True, 1., np.ones(n)
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and r[i] <= 30 and h[i]): eq[i] = K; i += 1; continue
        P = [(c[i], w1 if add else 1.)]; p0 = c[i]; got = 0.; left = 1.; j = i; st = half = seen = False; J2 = -1; eq[i] = K * (1 - FEE * P[0][1]); lo = 0.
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
                elif add and len(P) == 1 and add[0] in ("next", "any") and (add[0] == "any" or not seen) and c[j] < o[j] and r[j] < 30 and r[j] < r[i] and c[j] < p0: P.append((c[j], 1 - w1)); J2 = j
                seen = True
            eq[j] = K * (1 + val(c[j]))
        R = got if left == 0 else val(c[-1]); K *= 1 + R; eq[j] = K; T.append(dict(d=b.index[i], e=b.index[j], r=R, lo=lo, n=len(P), i=i, j2=J2, p0=p0, p2=P[-1][0], stop=st, open=left > 0)); armed = not st; i = j + 1
    return pd.DataFrame(T), eq
def g(t, eq):
    v = t.r; dd = (eq / np.maximum.accumulate(eq) - 1).min(); hd = (t.e - t.d).dt.total_seconds() / 86400; ym = t.d.dt.strftime("%Y-%m"); h2 = v[ym >= "2026-07"]
    return f"{len(t):3d}번 {(v > 0).mean():4.0%} 평균 {v.mean():+.2%} 이길때 {v[v > 0].mean():+.1%} 질때 {v[v <= 0].mean():+.1%} 최악 {v.min():+.0%} 손절 {t.stop.sum()} 두번째산것 {(t.n == 2).sum()} 최장 {hd.max():.0f}일 | 계좌 {eq[-1] - 1:+.0%} 낙폭 {dd:+.0%} | 26하반기 {h2.mean():+.1%}"

if __name__ == "__main__":
    mdd = lambda e: (e / np.maximum.accumulate(e) - 1).min(); kt = lambda s, H: (s + pd.Timedelta(hours=H)).tz_localize("America/New_York").tz_convert("Asia/Seoul").strftime("%y-%m-%d %H시")
    for H in (4, 2):
        b = pd.read_pickle(f"{SP}/rsi/b{H}.pkl"); print("#####", H * 60, "분"); print("한 번에       ", g(*sim(b))); print("-5% 추매     ", g(*sim(b, add=("px", .05)))); D = {w: sim(b, add=("px", .9), w1=w) for w in np.arange(.4, 1.001, .02)}
        for k in ("next", "any"):
            for sb in ("first", "avg"):
                t, e = sim(b, add=(k,), stopby=sb); m = mdd(e); w = min(D, key=lambda x: abs(mdd(D[x][1]) - m)); q = t.n == 2; print(f"{'다음 봉만' if k == 'next' else '뒤에 처음'} 손절={sb:5s}", g(t, e)); print(f"      추매한 {q.sum()}번 {(t.r[q] > 0).mean():.0%} {t.r[q].mean():+.1%} / 안 한 {(~q).sum()}번 {(t.r[~q] > 0).mean():.0%} {t.r[~q].mean():+.1%} | 흔들림 같은 한 번에 {w:.0%}: 평균 {D[w][0].r.mean():+.2%} 계좌 {D[w][1][-1] - 1:+.0%} | 추매가 1차보다 중앙 {(t.p2[q] / t.p0[q] - 1).median():+.1%}")
                if H == 4 and sb == "first": print(pd.DataFrame(dict(산때=[kt(x, H) for x in t.d[q]], 추매=[kt(b.index[x], H) for x in t.j2[q]], 일차=t.p0[q].round(2).values, 이차=t.p2[q].round(2).values, RSI1=b.r.values[t.i[q]].round(1), RSI2=b.r.values[t.j2[q]].round(1), 결과=(t.r[q] * 100).round(1).values, 손절=t.stop[q].values)).to_string()); print("      진 것", [(kt(d, H), f"{r:+.1%}", int(n_)) for d, r, n_ in zip(t.d, t.r, t.n) if r <= 0])
