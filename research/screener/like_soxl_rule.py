"""12/28 사용자: "거래대금과 변동성이 속슬만큼 나오는 다른 종목이 있으면 추가하고 싶다". 그때 속슬급이던 종목에 전략 1 규칙을 그대로(4시간봉 RSI 14, 1차 30 이하 50%, 2차 매도 전 첫 음봉·RSI와 가격이 1차보다 낮음 50%, RSI 40 이상+이익이면 매도, 1차 가격 -20% 손절, 비용 0.2%).
속슬급 = 전날까지 20일 평균 거래대금과 60일 평균 움직임이 둘 다 속슬의 (가) 100% 이상 (나) 70%·80% 이상이고 5거래일 이어짐(사용자의 '일주일 이상'). 후보는 24개 표본일에 속슬 거래대금의 40% 이상이던 모든 종목·ETF(사라진 종목 포함해 찾음).
합격(결과 보기 전): (나)에서 20번 이상, 한 번 평균 +2% 이상, 승률 70% 이상, 2025·2026 모두 플러스, 같은 종목·같은 때 아무 봉에나 산 것보다 +1%p 이상, 제일 좋은 3번을 빼도 플러스.
결과: 불합격. (나) 36종목 65번 승 86% +1.24%, 2026 -0.4%. (가) 17번 +1.37%. 지금(2026-12-24)은 둘 다 속슬만큼 되는 것이 없음(속슬 거래대금 99억 달러, 움직임 10.3%)."""
import sys, json, time, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as TP; SP = sys.argv[1]; FEE = .002
def h1(s):
    n = int(time.time())
    for k in range(3):
        try: j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=60m&period1={n - 728 * 86400}&period2={n}&includePrePost=true", headers={"User-Agent": "Mozilla/5.0"}), timeout=15))["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({a[0]: q[a] for a in ("open", "low", "close")}, index=pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)).dropna(); return s, d
        except Exception: time.sleep(1)
    return s, None
def rsi(c, n=14): x = c.diff(); return (100 - 100 / (1 + x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean() / (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean())).values
def one(b, i, r):
    o, l, c = b.o.values, b.l.values, b.c.values; p = c[i]; p2 = 0; av = p; lim = p * .8; x, w, j = c[-1], "보유", len(c) - 1
    for j in range(i + 1, len(c)):
        if l[j] <= lim: x, w = min(o[j], lim), "손절"; break
        if r[j] >= 40 and c[j] / av - 1 - FEE > 0: x, w = c[j], "매도"; break
        if not p2 and c[j] < o[j] and r[j] < r[i] and c[j] < p: p2 = c[j]; av = 2 / (1 / p + 1 / p2)
    return .5 * (x / p - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0), w, j, bool(p2)
def sim(b, ok, any_=False):
    r = rsi(b.c); R = []; i = 40; arm = True
    if any_: return [one(b, i, r)[0] for i in np.flatnonzero(ok)[::3] if 40 <= i < len(b) - 1]
    while i < len(b) - 1:
        arm |= r[i] > 30
        if not (arm and r[i] <= 30 and ok[i]): i += 1; continue
        x, w, j, two = one(b, i, r); R.append((b.index[i], b.index[j], x, w, two)); arm = w == "매도"; i = j + 1
    return R
if __name__ == "__main__":
    C, V, _ = pd.read_pickle(f"{SP}/bb/like.pkl"); dv, mv = (C * V).rolling(20).mean(), C.pct_change(fill_method=None).abs().rolling(60, min_periods=30).mean(); H = pd.read_pickle(f"{SP}/bb/h1.pkl"); H.update(pd.read_pickle(f"{SP}/bb/fill.pkl")[0]); F = {n: (dv.ge(a * dv.SOXL, axis=0) & mv.ge(m * mv.SOXL, axis=0)).astype(float).rolling(5).min().shift(1).fillna(0).astype(bool) for n, a, m in (("(가) 속슬의 100%↑", 1, 1), ("(나) 거래대금 70%↑·움직임 80%↑", .7, .8))}; S = [s for s in C if s not in ("SOXL", "SOXS") and F["(나) 거래대금 70%↑·움직임 80%↑"][s]["2024-12-24":].any()]; need = [s for s in S if s not in H]; H.update({s: d for s, d in TP(10).map(h1, need) if d is not None}); print("속슬급이던 종목", len(S), "시간봉 새로 받음", len(need), "없음", [s for s in S if s not in H])
    B = {s: (lambda z: z.groupby(z.index.floor("4h")).agg(o=("o", "first"), l=("l", "min"), c=("c", "last")))(H[s]) for s in S if s in H}
    for n, f in F.items():
        R, Y = [], []
        for s, b in B.items(): ok = f[s].reindex(b.index.normalize()).fillna(False).values.astype(bool) & (b.index >= "2024-12-24"); R += [(s, *x) for x in sim(b, ok)]; Y += sim(b, ok, True)
        T = pd.DataFrame(R, columns="s d e r w two".split()).sort_values("d"); q = np.sort(T.r)[:-3]; day = (T.e - T.d).dt.total_seconds() / 86400; st = T.w == "손절"; print(f"\n{n}: {len(T)}번 승 {(T.r > 0).mean():.0%} 평균 {T.r.mean():+.2%} 중간 {T.r.median():+.2%} 손절 {st.sum()}번(평균 {T.r[st].mean():+.1%}) 보유 중간 {day.median():.1f}일 최장 {day.max():.0f}일 | 해마다", {int(y): f"{v.mean():+.1%}({len(v)})" for y, v in T.groupby(T.d.dt.year).r}, f"| 제일 좋은 3번 빼면 {q.mean():+.2%} | 아무 봉에나 산 것 {np.mean(Y):+.2%}({len(Y)})"); print("  ", [(x.s, f"{x.d:%y-%m-%d}", f"{x.r:+.0%}") for x in T.itertuples()][:60])
