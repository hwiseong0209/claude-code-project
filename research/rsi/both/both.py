"""240분 RSI와 120분 RSI가 둘 다 30 이하일 때만 1차 매수 (12/25, 결과 보기 전에 정함)
A = 지금 규칙(240분 종가 RSI<=30). B = 240분 봉이 끝난 순간 120분 RSI도 <=30일 때만(주 비교). C = 120분 봉이 끝날 때마다 두 화면 값(진행 중인 240분 포함)이 다 <=30인 첫 순간.
추매(다음 봉 음봉+RSI<=26)·매도(240분 RSI>=40+수익)·손절(-20%)은 세 가지 모두 같음. 수수료 0.2%.
바꿀 만한 기준: B나 C가 A보다 평균·계좌/낙폭이 좋고, 안 쓴 종목 과반에서도 A보다 나을 것. 아니면 지금 규칙 유지."""
import sys, numpy as np, pandas as pd; FEE = .002; NY = "America/New_York"; HOL = {pd.Timestamp(x) for x in ("2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25")}
def bars(z, H):
    k = z.index.tz_localize(None).floor(f"{H}h"); b = z.groupby(k).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")); full = pd.date_range(k[0], k[-1], freq=f"{H}h"); wd, h = full.weekday, full.hour; ov = ((h >= 20) & np.isin(wd, (6, 0, 1, 2, 3))) | ((h < 4) & (wd < 5)); b = b.reindex(full); trd = b.c.notna(); b = b.assign(trd=trd)[trd.values | ov]; b = b.assign(c=b.c.ffill()); return b.assign(**{q: b[q].fillna(b.c) for q in "ohl"})
def rsi(c, n=14):
    x = np.diff(c, prepend=c[0]); u, w = np.clip(x, 0, None), np.clip(-x, 0, None); out, UU, WW = (np.full(len(c), np.nan) for _ in range(3)); U, W = u[1:n + 1].mean(), w[1:n + 1].mean(); out[n], UU[n], WW[n] = 100 * U / (U + W), U, W
    for i in range(n + 1, len(c)): U, W = (U * (n - 1) + u[i]) / n, (W * (n - 1) + w[i]) / n; out[i], UU[i], WW[i] = (100 * U / (U + W) if U + W else 50), U, W
    return out, UU, WW
def join(z, p):
    day = z[(z.index.hour >= 4) & (z.index.hour < 20) & (z.index.weekday < 5)]; f = lambda x: x[((x.index.hour >= 20) & np.isin(x.index.weekday, (6, 0, 1, 2, 3))) | ((x.index.hour < 4) & (x.index.weekday < 5))]
    on = f(p); on = on[~(on.index.tz_localize(None) + pd.Timedelta(hours=4)).normalize().isin(HOL)]; return pd.concat([day, on, f(z)[lambda x: x.index > p.index[-1]]]).sort_index()
def sim(J, mode="A", stop=.2, buy=30, add=26, sell=40):
    b4, b2 = bars(J, 4), bars(J, 2); r4, U, W = rsi(b4.c.values); r2 = rsi(b2.c.values)[0]; e4 = b4.index.values + np.timedelta64(4, "h"); e2 = b2.index.values + np.timedelta64(2, "h"); c4, o4, h4 = b4.c.values, b4.o.values, b4.trd.values; c2, h2 = b2.c.values, b2.trd.values
    zt = J.index.tz_localize(None).values; zc = J.c.values; zl = zc; n4 = len(b4); pos4 = {t: i for i, t in enumerate(e4)}; T = []; k = 30; armed = True
    while k < len(b2):
        t = e2[k]; i4 = pos4.get(t); i = i4 if i4 is not None else int(np.searchsorted(b4.index.values, t, side="right")) - 1
        if i < 16: k += 1; continue
        if i4 is not None: v4 = r4[i]
        else: x = c2[k] - c4[i - 1]; a, w = (U[i - 1] * 13 + max(x, 0)) / 14, (W[i - 1] * 13 + max(-x, 0)) / 14; v4 = 100 * a / (a + w)
        if (i4 is not None or mode == "C") and v4 > buy: armed = True
        ok = h4[i] and i4 is not None and v4 <= buy if mode == "A" else (h4[i] and i4 is not None and v4 <= buy and r2[k] <= buy) if mode == "B" else (h2[k] and v4 <= buy and r2[k] <= buy)
        if not (armed and ok): k += 1; continue
        p0 = c2[k]; P = [p0]; s = np.searchsorted(zt, t); j = i if i4 is None else i + 1; seen = False; why = "보유"; x = c4[-1]; ex = e4[-1]
        while j < n4:
            q = np.searchsorted(zt, e4[j]); w = np.where(zl[s:q] <= p0 * (1 - stop))[0]
            if len(w): x = zc[s + w[0]]; why = "손절"; ex = zt[s + w[0]]; break
            s = q
            if h4[j]:
                if r4[j] >= sell and c4[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0: x = c4[j]; why = "매도"; ex = e4[j]; break
                if j > i and not seen:
                    if c4[j] < o4[j] and r4[j] <= add and r4[j] < v4 and c4[j] < p0: P.append(c4[j])
                    seen = True
            j += 1
        T.append((pd.Timestamp(t), pd.Timestamp(ex), sum(.5 * (x / y - 1 - FEE) for y in P), len(P), why, v4, r2[k], p0)); armed = why == "매도"; k = int(np.searchsorted(e2, ex, side="right")) if why != "보유" else len(b2)
    return pd.DataFrame(T, columns="d e r n why r4 r2 p".split())
def s(t):
    if len(t) == 0: return "0번"
    r = t.r.values; g, l = r[r > 0].mean() if (r > 0).any() else np.nan, -r[r <= 0].mean() if (r <= 0).any() else np.nan; e = np.cumprod(1 + r); return f"{len(r)}번 승 {(r > 0).mean():.0%} 손익비 {g / l:.2f} 본전 {1 / (1 + g / l):.0%} 평균 {r.mean():+.2%} 질때 {-l:+.1%} 최악 {r.min():+.1%} 추매 {(t.n == 2).sum()} 손절 {(t.why == '손절').sum()} 계좌 {e[-1] - 1:+.0%} 낙폭 {(e / np.maximum.accumulate(np.r_[1, e])[1:] - 1).min():.0%}"
if __name__ == "__main__":
    SP = sys.argv[1]; z = pd.read_pickle(f"{SP}/x/soxl1m.pkl"); J = join(z, pd.read_pickle(f"{SP}/x/perp.pkl")); J.to_pickle(f"{SP}/x/J.pkl"); print("자료", J.index[0], J.index[-1], len(J)); A, B, C = (sim(J, m) for m in "ABC")
    for n, t in (("A 지금(240분만)", A), ("B 둘 다(240분 봉 끝)", B), ("C 둘 다(화면 값, 120분마다)", C)): print(n, s(t)); print("    앞 1년", s(t[t.d < "2025-12-24"]), "\n    뒤 1년", s(t[t.d >= "2025-12-24"]))
    print("\nA의 신호를 그때 120분 RSI로 나누면"); print("  120분도 30 이하", s(A[A.r2 <= 30])); print("  120분은 30 위  ", s(A[A.r2 > 30])); print(A[A.r2 > 30][["d", "r", "r4", "r2", "why"]].to_string(index=False)); print("진 것 A", [(f"{d:%y-%m-%d %H}", f"{r:+.1%}", round(q)) for d, r, q in zip(A.d, A.r, A.r2) if r <= 0]); print("진 것 C", [(f"{d:%y-%m-%d %H}", f"{r:+.1%}") for d, r in zip(C.d, C.r) if r <= 0])

    for m in "BC": print(m, "겹치지 않는 신호", len(set(globals()[m].d) - set(A.d)))
    b2 = bars(J, 2); b4 = bars(J, 4); print("지금 RSI 240분", round(rsi(b4.c.values)[0][-1], 1), "120분", round(rsi(b2.c.values)[0][-1], 1), "종가", b4.c.iloc[-1])
