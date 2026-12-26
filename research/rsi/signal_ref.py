"""시그널 기준 백테스트(봇과 따로 짠 것): 뉴욕 4~20시 거래만, 밤 자리는 가격 그대로 둔 봉, 손절 = 1분봉 종가가 1차 -20% 이하. open_=True(12/26~ 봇): 2차는 매도·손절 전까지 음봉 + RSI·가격이 1차보다 낮은 첫 봉. False: 바로 다음 봉만, RSI 26 이하."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/rsi"); from rsi_bt import bars, rsi; FEE = .002
def day(z): return z[(z.index.hour >= 4) & (z.index.hour < 20) & (z.index.weekday < 5)]
def ref(z, buy=30, add=26, sell=40, stop=.2, ext=None, open_=True):
    b = bars(z, 4); b["r"] = rsi(b.c); r, c, o, h = b.r.values, b.c.values, b.o.values, b.trd.values; n = len(b); zt = z.index.tz_localize(None).values; zc = z.c.values; E, T, i, armed = [], [], 15, True; st = b.index.values; en = st + np.timedelta64(4, "h")
    while i < n:
        if r[i] > buy: armed = True
        if not (armed and h[i] and r[i] <= buy): i += 1; continue
        P = [c[i]]; E.append((b.index[i], "1차", c[i])); seen = False; j = i; k = np.searchsorted(zt, en[i]); why = None
        while j + 1 < n:
            j += 1; k2 = np.searchsorted(zt, en[j]); w = np.where(zc[k:k2] <= P[0] * (1 - stop))[0]
            if len(w): x = zc[k + w[0]]; why = "손절"; E.append((b.index[j], why, x)); break
            k = k2
            if h[j]:
                av = len(P) / sum(1 / p for p in P)
                if r[j] >= sell and c[j] / av - 1 - FEE > 0: x = c[j]; why = "매도"; E.append((b.index[j], why, x)); break
                if (len(P) == 1 if open_ else not seen and r[j] <= add) and c[j] < o[j] and r[j] < r[i] and c[j] < P[0]: P.append(c[j]); E.append((b.index[j], "추매", c[j]))
                seen = True
        if why is None: x = c[-1]
        T.append((b.index[i], b.index[j], sum(.5 * (x / p - 1 - FEE) for p in P), len(P), why or "보유")); armed = why == "매도"; i = j + 1
    return b, E, pd.DataFrame(T, columns="d e r n why".split())
if __name__ == "__main__":
    z = pd.read_pickle(f"{SP}/rsi/soxl1m.pkl"); s = lambda t: f"{len(t)}번 {(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} 이길때 {t.r[t.r > 0].mean():+.1%} 질때 {t.r[t.r <= 0].mean():+.1%} 최악 {t.r.min():+.1%} 추매 {(t.n == 2).sum()}번 {(t.r[t.n == 2] > 0).mean():.0%} 손절 {(t.why == '손절').sum()} 계좌 {np.prod(1 + t.r) - 1:+.0%} | 25년 {t.r[t.d < '2026-01-01'].mean():+.2%} 26년 {t.r[t.d >= '2026-01-01'].mean():+.2%}"
    for nm, q in (("밤 거래 포함(12/6부터 자료 있음)", z), ("낮 4~20시만(봇 기준)", day(z))): b, E, t = ref(q); print(nm, s(t)); print("   12월 신호", [(f"{d:%m-%d %H}", w, round(x, 2)) for d, w, x in E if d >= pd.Timestamp("2026-11-20")])
    b, E, t = ref(day(z)); print("마지막 봉", b.tail(6)[["o", "c", "trd", "r"]].round(2).to_string()); pd.to_pickle((b, E, t), f"{SP}/sig/ref.pkl"); [print(f"  추매 {a}", s(ref(day(z), add=a)[2])) for a in (25, 27, 30)]
