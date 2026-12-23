import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path[:0] = [f"{SP}/rsi", f"{SP}/sig"]; from rsi_bt import bars, rsi; from ref import day; FEE = .002; NY = "America/New_York"
z = pd.read_pickle(f"{SP}/rsi/soxl1m.pkl"); d = day(z)[list("ohlcv")]; p = pd.read_pickle(f"{SP}/sig/perp.pkl")[list("ohlcv")]; f = lambda x: x[((x.index.hour >= 20) & np.isin(x.index.weekday, (6, 0, 1, 2, 3))) | ((x.index.hour < 4) & (x.index.weekday < 5))]; hol = {pd.Timestamp(x) for x in ("2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26")}
on = f(p); on = on[~(on.index.tz_localize(None) + pd.Timedelta(hours=4)).normalize().isin(hol)]; tail = f(z[list("ohlcv")])["2026-12-21 20:00":]; J = pd.concat([d, on, tail]).sort_index(); B1 = bars(J, 4); B1["r"] = rsi(B1.c); q = B1.c[:"2026-12-22 16:00"].copy(); q[pd.Timestamp("2026-12-22 20:00")] = 36.98; r = rsi(q); print("토스 화면 RSI 41.71 / 9평균 48.03 ↔ 새 방식", round(r.iloc[-1], 2), "/", round(r.rolling(9).mean().iloc[-1], 2)); T = bars(z, 4); T["r"] = rsi(T.c); k = T.index[(T.index >= "2026-12-15") & (T.index <= "2026-12-21 16:00")]; e = (B1.r.reindex(k) - T.r[k]).abs(); print("12/15 뒤 차이 중앙", round(e.median(), 2), "최대", round(e.max(), 2)); B0 = bars(d, 4); B0["r"] = rsi(B0.c); J.to_pickle(f"{SP}/sig/J.pkl")
def run(b, src, allb=True, since="2026-05-18", buy=30, add=26, sell=40):
    r, c, o, h = b.r.values, b.c.values, b.o.values, b.trd.values.copy(); n = len(b); hr = b.index.hour; ok = h & (allb | ((hr >= 4) & (hr < 20))); zt = src.index.tz_localize(None).values; zc = src.c.values; en = b.index.values + np.timedelta64(4, "h"); i = b.index.searchsorted(pd.Timestamp(since)); armed = r[i - 1] > buy; T = []
    while i < n:
        if r[i] > buy: armed = True
        if not (armed and ok[i] and r[i] <= buy): i += 1; continue
        P = [c[i]]; seen = False; j = i; k = np.searchsorted(zt, en[i]); why = "보유"; x = c[-1]; tp = None
        while j + 1 < n:
            j += 1; k2 = np.searchsorted(zt, en[j]); w = np.where(zc[k:k2] <= P[0] * .8)[0]
            if len(w): x = zc[k + w[0]]; why = "손절"; break
            k = k2
            if ok[j]:
                if r[j] >= sell and c[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0: x = c[j]; why = "매도"; break
                if not seen and c[j] < o[j] and r[j] <= add and r[j] < r[i] and c[j] < P[0]: P.append(c[j]); tp = b.index[j]
                seen = True
        T.append((b.index[i], b.index[j], sum(.5 * (x / y - 1 - FEE) for y in P), len(P), why, round(P[0], 2), round(x, 2))); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d e r n why p x".split())
def s(t): e = np.cumprod(1 + t.r); return f"{len(t):2d}번 {(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} 질때 {t.r[t.r <= 0].mean():+.1%} 추매 {(t.n == 2).sum()} 손절 {(t.why == '손절').sum()} 계좌 {e.iloc[-1] - 1:+.0%} 거래기준낙폭 {(e / np.maximum.accumulate(np.r_[1, e])[1:] - 1).min():+.0%}"
a, t, u = run(B0, d), run(B1, J), run(B1, J, False); print("낮만(지금 봇)        ", s(a)); print("토스식, 6봉 모두 신호 ", s(t)); print("토스식 RSI, 낮 4봉만  ", s(u)); kt = lambda x: (x + pd.Timedelta(hours=4)).tz_localize(NY).tz_convert("Asia/Seoul").strftime("%m-%d %H시")
for nm, w in (("낮만", a), ("토스식 6봉", t)): print(nm); print(w.assign(d=[kt(x) for x in w.d], e=[kt(x) for x in w.e], r=(w.r * 100).round(1)).to_string(index=False))
print("이웃 값(토스식 6봉)"); [print(f"  매수 {b_} 추매 {a_} 매도 {s_}", s(run(B1, J, True, buy=b_, add=a_, sell=s_))) for b_, a_, s_ in ((30, 25, 40), (30, 27, 40), (30, 30, 40), (28, 26, 40), (32, 26, 40), (30, 26, 38), (30, 26, 42), (30, 26, 45))]
