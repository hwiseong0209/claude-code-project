"""사용자 추매 규칙(다음 봉 음봉·RSI<30·RSI/가격 모두 1차보다 낮음) + 일주일 제한, 손절 폭, 매도 RSI."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; FEE = .002
def sim(b, sell=40, stop=.2, days=None, H=4):
    r, c, l, o, h = b.r.values, b.c.values, b.l.values, b.o.values, b.trd.values; tm = b.index.values; n = len(b); T, i, armed, K, eq = [], 15, True, 1., np.ones(n)
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and r[i] <= 30 and h[i]): eq[i] = K; i += 1; continue
        p0 = c[i]; P = [p0]; val = lambda x: sum(.5 * (x / p - 1 - FEE) for p in P); seen = False; why = "보유중"; got = None; lo = 0.; eq[i] = K * (1 - FEE / 2); j = i
        while j + 1 < n:
            j += 1
            if stop and l[j] <= p0 * (1 - stop): got = val(min(o[j], p0 * (1 - stop))); lo = min(lo, got); why = "손절"; break
            lo = min(lo, val(l[j]))
            if h[j]:
                if r[j] >= sell and c[j] / (len(P) / sum(1 / p for p in P)) - 1 - FEE > 0: got = val(c[j]); why = "매도"; break
                if days and tm[j] - tm[i] >= np.timedelta64(days, "D"): got = val(c[j]); why = "기간"; break
                if not seen and c[j] < o[j] and r[j] < 30 and r[j] < r[i] and c[j] < p0: P.append(c[j])
                seen = True
            eq[j] = K * (1 + val(c[j]))
        R = val(c[-1]) if got is None else got; K *= 1 + R; eq[j] = K; T.append(dict(d=b.index[i], e=b.index[j], r=R, lo=lo, n=len(P), why=why)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T), eq
def g(t, eq):
    v = t.r; hd = (t.e - t.d).dt.total_seconds() / 86400; y = v[t.d >= "2026-07-01"]; return f"{len(t):3d}번 {(v > 0).mean():4.0%} 평균 {v.mean():+.2%} 이길때 {v[v > 0].mean():+.1%} 질때 {v[v <= 0].mean():+.1%} 최악 {v.min():+.0%} 물린폭 {t.lo.min():+.0%} 보유 {hd.median():.1f}/최장 {hd.max():.0f}일 {t.why.value_counts().to_dict()} | 계좌 {eq[-1] - 1:+.0%} 낙폭 {(eq / np.maximum.accumulate(eq) - 1).min():+.0%} | 하반기 {y.mean():+.1%}"
if __name__ == "__main__":
    b = pd.read_pickle(f"{SP}/rsi/b4.pkl")
    for st in (.2, .3, .4, None):
        for d in (None, 7): print(f"매도40 손절 {st} 제한 {d}", g(*sim(b, 40, st, d)))
    print()
    for s in (45, 50, 55, 60):
        for st in (.2, None): print(f"매도{s} 손절 {st} 제한 7", g(*sim(b, s, st, 7)))
    [print(f"매도40 손절 .2 제한 {d}", g(*sim(b, 40, .2, d))) for d in (3, 5, 10)]
    base = sim(b)[0].set_index("d"); c = b[b.trd].c; print("\n진 5번을 손절 없이 버텼다면(1차 매수가 대비 종가)")
    for x in base.index[base.r <= 0]: p = b.c[x]; print(f"{x + pd.Timedelta(hours=17):%y-%m-%d}", {f"{k}일": f"{c[c.index >= x + pd.Timedelta(days=k)].iloc[0] / p - 1:+.0%}" for k in (3, 5, 7, 14, 21)}, "추매" if base.n[x] == 2 else "")
