"""전략 2 찾기 1차(12/26). 전략 1(반등)과 다른 때 버는 '오를 때 타기' 6가지, 숫자는 교과서 기본값, 하나도 안 고름. 결과 보기 전 기준(전부 만족해야 합격):
(1) 속슬 일봉에서 2010~2016, 2017~2023, 2024~ 세 기간 모두 한 번 평균 플러스 (2) 들고 있는 날의 하루 평균이 아무 날 하루 평균보다 높음(세 기간 중 2개 이상) (3) 다른 3배 12개 중 8개 이상에서 한 번 평균 플러스이고 아무 날보다 높음 (4) 전략 1과 합치면(돈 반씩) 수익÷낙폭이 전략 1 혼자보다 좋음.
신호는 정규장 종가, 매매는 다음 날 시가. 손절 -20%(장중 닿으면, 시가가 더 낮으면 시가). 수수료 0.2%."""
import sys, os, json, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X; sys.dont_write_bytecode = True; SP = sys.argv[1]; FEE = .002
def day(s):
    for k in range(3):
        try: j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&period1=1262304000&period2=1798300000", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; break
        except Exception as e: err = e
    else: raise err
    q = j["indicators"]["quote"][0]; d = pd.DataFrame({k: q[n] for k, n in zip("ohlc", ("open", "high", "low", "close"))}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna(); return s, d[~d.index.duplicated(keep="last")]
def sigs(d):
    c, h, l = d.c, d.h, d.l; ma = lambda n: c.rolling(n).mean(); hi = lambda n: h.rolling(n).max().shift(1); lo = lambda n: l.rolling(n).min().shift(1); m = c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean(); s = m.ewm(span=9, adjust=False).mean()
    return {"20일 신고가 돌파": (c > hi(20), c < lo(10)), "55일 신고가 돌파": (c > hi(55), c < lo(20)), "MACD 골든크로스": ((m > s) & (m.shift(1) <= s.shift(1)), m < s), "볼린저 상단 돌파": (c > ma(20) + 2 * c.rolling(20).std(), c < ma(20)), "20·60일선 골든크로스": ((ma(20) > ma(60)) & (ma(20).shift(1) <= ma(60).shift(1)), ma(20) < ma(60)), "250일선 위 20일 돌파": ((c > hi(20)) & (c > ma(250)), c < lo(10))}
def run(d, b, s, stop=.2, prof=False):
    o, l, c = d.o.values, d.l.values, d.c.values; b, s = b.values, s.values; n = len(d); T = []; eq = np.ones(n); e = 1.; i = 60
    held = np.zeros(n, bool); eq[:60] = 1
    while i < n:
        eq[i] = e
        if not (b[i] and i + 1 < n): i += 1; continue
        p = o[i + 1]; j = i + 1; x = None; why = "보유"
        while j < n:
            held[j] = True
            if l[j] <= p * (1 - stop) : x = min(o[j], p * (1 - stop)) if j > i + 1 else p * (1 - stop); eq[j] = e * (x / p - FEE); why = "손절"; break
            eq[j] = e * (c[j] / p - FEE)
            if s[j] and j + 1 < n and (not prof or c[j] / p - 1 - FEE > 0): x = o[j + 1]; j += 1; held[j] = False; eq[j] = e * (x / p - FEE); why = "매도"; break
            j += 1
        if x is None: x = c[-1]
        T.append((d.index[i], x / p - 1 - FEE, why, j - i)); e *= x / p - FEE; i = j if j > i else i + 1
        if why == "보유": break
        if i < n: eq[i] = e
        i += 0 if (i < n and b[i] and why == "매도") else 1
    return pd.DataFrame(T, columns="d r why n".split()), pd.Series(eq, d.index), pd.Series(held, d.index)
dd = lambda e: (e / e.cummax() - 1).min()
if __name__ == "__main__":
    O = "TQQQ TECL KORU FAS TNA UPRO LABU YINN NAIL DRN CURE ERX".split()
    with X(6) as p: D = dict(p.map(day, ["SOXL"] + O))
    S = D["SOXL"]; P = (("2010", "2016"), ("2017", "2023"), ("2024", "2026")); G = {s: sigs(d) for s, d in D.items()}; sys.path.insert(0, "/home/user/claude-code-project/research/rsi/validate"); from mdd_mtm import path, L, dd as _; q = path(L[0][1], 999, 30).e; q.index = pd.DatetimeIndex([t.tz_localize(None) for t in q.index]); e1 = q.groupby(q.index.normalize()).last()["2024-12-24":]; r1 = e1.pct_change().fillna(0); print("전략 1 혼자", f"{e1.iloc[-1] / e1.iloc[0] - 1:+.0%} 낙폭 {dd(e1):.0%}", "들고 있는 시간", f"{np.mean(np.abs(q['2024-12-24':].diff()) > 0):.0%}")
    for n in G["SOXL"]:
        t, e, h = run(S, *G["SOXL"][n]); dr = S.c.pct_change(); L1 = []; a1 = a2 = 0
        for a, b in P: v = t[(t.d >= a) & (t.d <= b + "-12-31")]; hd = dr[a:b][h[a:b]].mean(); al = dr[a:b].mean(); a1 += v.r.mean() > 0; a2 += hd > al; z = e[a:b]; L1.append(f"{a}~{b[2:]}: {len(v)}번 승 {(v.r > 0).mean():.0%} 평균 {v.r.mean():+.1%} (든 날 {hd:+.2%} / 아무 날 {al:+.2%}) 총 {z.iloc[-1] / z.iloc[0] - 1:+.0%} 낙폭 {dd(z):.0%}")
        k = 0; av = []
        for s in O: u, _e, hh = run(D[s], *G[s][n]); dq = D[s].c.pct_change(); k += u.r.mean() > 0 and dq[hh].mean() > dq.mean(); av.append(u.r.mean())
        r2 = e.pct_change().reindex(r1.index).fillna(0); w = (1 + .5 * r1 + .5 * r2).cumprod(); c1 = (e1.iloc[-1] / e1.iloc[0] - 1) / -dd(e1); cw = (w.iloc[-1] - 1) / -dd(w); v = t[t.d >= "2024-12-24"]; ok = (a1 == 3, a2 >= 2, k >= 8, cw > c1); print(f"\n### {n} → {'합격' if all(ok) else '불합격'} {ok}"); [print("  ", x) for x in L1]; print(f"   다른 12개: 통과 {k}/12, 평균 {np.mean(av):+.1%} | 최근 2년 {len(v)}번, 전략 1과 반반: {w.iloc[-1] - 1:+.0%} 낙폭 {dd(w):.0%}, 하루 수익 상관 {r1.corr(r2):.2f}")
