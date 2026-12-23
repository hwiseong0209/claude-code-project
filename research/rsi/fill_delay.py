"""신호는 봉 종가로 판단, 실제 체결만 늦게. 손절은 걸어 둔 주문이라 그대로."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; FEE = .002; NY = "America/New_York"
b = pd.read_pickle(f"{SP}/rsi/b4.pkl"); z = pd.read_pickle(f"{SP}/rsi/soxl1m.pkl"); zt = z.index.tz_localize(None).values; zo = z.o.values; r, c, l, o, h = b.r.values, b.c.values, b.l.values, b.o.values, b.trd.values; n = len(b)
end = b.index + pd.Timedelta(hours=4)
def px(ts):  k = np.searchsorted(zt, np.datetime64(ts)); return (zo[k], pd.Timestamp(zt[k])) if k < len(zt) else (c[-1], pd.Timestamp(zt[-1]))
def when(ts, mode):
    if isinstance(mode, int): return ts + pd.Timedelta(minutes=mode)
    k = ts.tz_localize(NY).tz_convert("Asia/Seoul"); return (k.normalize() + pd.Timedelta(hours=8)).tz_convert(NY).tz_localize(None) if k.hour < 8 else ts + pd.Timedelta(minutes=3)
def run(mode, only=None):
    T, i, armed = [], 15, True
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and r[i] <= 30 and h[i]): i += 1; continue
        f = lambda j, side: (c[j], end[j]) if mode is None or (only and side != only) else px(when(end[j], mode))
        s0 = c[i]; p, tb = f(i, "buy"); P = [p]; S = [s0]; seen = False; got = None; j = i; stop = None
        while j + 1 < n:
            j += 1; sl = P[0] * .8
            if l[j] <= sl and end[j] > tb: x = min(o[j], sl) if b.index[j] >= tb else sl; got = sum(.5 * (x / q - 1 - FEE) for q in P); why = "손절"; break
            if h[j]:
                if r[j] >= 40 and c[j] / (len(P) / sum(1 / q for q in P)) - 1 - FEE > 0: x = f(j, "sell")[0]; got = sum(.5 * (x / q - 1 - FEE) for q in P); why = "매도"; break
                if not seen and c[j] < o[j] and r[j] <= 26 and r[j] < r[i] and c[j] < s0: P.append(f(j, "buy")[0])
                seen = True
        if got is None: got = sum(.5 * (c[-1] / q - 1 - FEE) for q in P); why = "보유"
        T.append((b.index[i], got, len(P), why)); armed = why == "매도"; i = j + 1
    t = pd.DataFrame(T, columns="d r n why".split()); e = np.cumprod(1 + t.r); return f"{len(t)}번 {(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} 질때 {t.r[t.r <= 0].mean():+.1%} 최악 {t.r.min():+.0%} 추매 {(t.n == 2).sum()} 손절 {(t.why == '손절').sum()} 계좌 {e.iloc[-1] - 1:+.0%} | 26년 {t.r[t.d >= '2026-01-01'].mean():+.2%}", t
print("봉 종가 그대로    ", run(None)[0])
for m in (1, 3, 5, 15, 30, 60): print(f"{m:2d}분 뒤 체결      ", run(m)[0])
print("새벽 신호는 아침 8시 ", run("am")[0]); print("  사는 것만 아침 8시", run("am", "buy")[0]); print("  파는 것만 아침 8시", run("am", "sell")[0])
t = run(None)[1]; k = (t.d + pd.Timedelta(hours=4)).dt.tz_localize(NY).dt.tz_convert("Asia/Seoul").dt.hour; print("1차 신호 시각(한국)", k.value_counts().sort_index().to_dict()); t["k"] = k; [print(f"  {a}", len(q), f"{(q.r > 0).mean():.0%} {q.r.mean():+.2%}") for a, q in t.groupby(k)]
