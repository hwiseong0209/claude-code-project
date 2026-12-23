"""사용자 추매 규칙(다음 봉 음봉·RSI<30·RSI/가격 모두 1차보다 낮음) + 일주일 제한, 손절 폭, 매도 RSI."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; FEE = .002
def sim(b, sell=40, stop=.2, days=None, when='next', lv=30, red=True):
    r, c, l, o, h = b.r.values, b.c.values, b.l.values, b.o.values, b.trd.values; tm = b.index.values; n = len(b); T, i, armed, K, eq = [], 15, True, 1., np.ones(n)
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and r[i] <= 30 and h[i]): eq[i] = K; i += 1; continue
        p0 = c[i]; P = [p0]; val = lambda x: sum(.5 * (x / p - 1 - FEE) for p in P); seen = False; why = "보유중"; got = None; lo = 0.; J2 = -1; eq[i] = K * (1 - FEE / 2); j = i
        while j + 1 < n:
            j += 1
            if stop and l[j] <= p0 * (1 - stop): got = val(min(o[j], p0 * (1 - stop))); lo = min(lo, got); why = "손절"; break
            lo = min(lo, val(l[j]))
            if h[j]:
                if r[j] >= sell and c[j] / (len(P) / sum(1 / p for p in P)) - 1 - FEE > 0: got = val(c[j]); why = "매도"; break
                if days and tm[j] - tm[i] >= np.timedelta64(days, "D"): got = val(c[j]); why = "기간"; break
                if len(P) == 1 and (when == 'any' or not seen) and (c[j] < o[j] or not red) and r[j] <= lv and r[j] < 30 and r[j] < r[i] and c[j] < p0: P.append(c[j]); J2 = j
                seen = True
            eq[j] = K * (1 + val(c[j]))
        R = val(c[-1]) if got is None else got; K *= 1 + R; eq[j] = K; T.append(dict(d=b.index[i], e=b.index[j], r=R, lo=lo, n=len(P), i=i, j2=J2, p0=p0, p2=P[-1], why=why)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T), eq
def g(t, eq):
    v = t.r; hd = (t.e - t.d).dt.total_seconds() / 86400; y = v[t.d >= "2026-07-01"]; return f"{len(t):3d}번 {(v > 0).mean():4.0%} 평균 {v.mean():+.2%} 이길때 {v[v > 0].mean():+.1%} 질때 {v[v <= 0].mean():+.1%} 최악 {v.min():+.0%} 물린폭 {t.lo.min():+.0%} 보유 {hd.median():.1f}/최장 {hd.max():.0f}일 {t.why.value_counts().to_dict()} | 계좌 {eq[-1] - 1:+.0%} 낙폭 {(eq / np.maximum.accumulate(eq) - 1).min():+.0%} | 하반기 {y.mean():+.1%}"

if __name__ == "__main__":
    b = pd.read_pickle(f"{SP}/rsi/b4.pkl"); dd = lambda e: (e / np.maximum.accumulate(e) - 1).min(); kt = lambda x: (x + pd.Timedelta(hours=4)).tz_localize("America/New_York").tz_convert("Asia/Seoul").strftime("%y-%m-%d %H시")
    def show(nm, **k):
        t, e = sim(b, **k); q = t.n == 2; print(f"{nm:16s}", g(t, e)); print(f"{'':18s}추매 {q.sum()}번 {(t.r[q] > 0).mean():.0%} {t.r[q].mean():+.1%}, 안 한 {(~q).sum()}번 {(t.r[~q] > 0).mean():.0%} {t.r[~q].mean():+.1%}, 추매가 1차보다 {(t.p2[q] / t.p0[q] - 1).median():+.1%}, 25-04-09 빼면 평균 {t.r[t.d.dt.strftime('%y-%m-%d') != '25-04-08'].mean():+.2%}"); return t
    show("다음 봉(지금)"); show("뒤에 처음 <30", when="any"); t = show("RSI<=26 언제든", when="any", lv=26); show("RSI<=26 음봉무관", when="any", lv=26, red=False); show("다음 봉+RSI<=26", lv=26); print()
    for v in (28, 27, 25, 24, 22, 20): show(f"RSI<={v} 언제든", when="any", lv=v)
    q = t[t.n == 2]; print(pd.DataFrame(dict(일차때=[kt(x) for x in q.d], 추매때=[kt(b.index[x]) for x in q.j2], 일차=q.p0.round(2).values, 이차=q.p2.round(2).values, R1=b.r.values[q.i].round(1), R2=b.r.values[q.j2].round(1), 결과=(q.r * 100).round(1).values, 끝=q.why.values)).to_string()); print("진 것", [(kt(d), f"{r:+.1%}", int(n)) for d, r, n in zip(t.d, t.r, t.n) if r <= 0])
