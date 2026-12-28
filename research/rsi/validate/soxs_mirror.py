"""12/28 사용자: "속슬 전략을 반대로 뒤집어서 숏을치는전략은?" 속슬 최근 2년(2024-12-24~2026-12-24)만 봄.
뒤집은 규칙(속슬 자기 4시간봉 RSI, 산 것은 SOXS): 1차 = RSI 70 이상 50%. 2차 = 팔기 전 언제든, 속슬 양봉이고 RSI가 70 이상이면서 1차 RSI보다 높고 속슬 종가가 1차보다 높을 때 나머지 50%(한 번). 매도 = RSI 60 이하이고 SOXS 평단 대비 비용 빼고 이익. 손절 = SOXS가 1차 가격 -20%(1분봉 종가). 손절 뒤에는 RSI가 70 아래로 갔다 와야 다시 삼. 비용 0.2%.
SOXS 가격: 속슬 1분봉으로 만듦(정규장 종가마다 다시 맞추는 -1배, 장외도 같은 방식). 야후 SOXS 60분봉과 비교해 확인.
합격(결과 보기 전, 모두): (1) 15번 이상, 한 번 +2% 이상 (2) 이웃 4칸(1차 65·75 x 매도 55·65) 모두 플러스 (3) 2025·2026 모두 플러스 (4) 같은 매도 규칙으로 아무 때나 산 SOXS보다 +2%p 이상 (5) 전략 1과 한 통장(먼저 온 신호만, 들고 있으면 다른 신호 버림)이 전략 1만보다 수익이 높고 최대 낙폭이 3%p 넘게 깊어지지 않음.
결과: 다섯 개 모두 불합격. 35번 승 74% 평균 -2.60%, 손절 9번(-20% 안팎 8번), 2025 -1.02% 2026 -4.48%. 이웃 4칸 -1.5~-3.7%. 아무 때나 산 SOXS -0.50%보다도 나쁨. 통장 전략 1 + 숏 +120%/-59%(전략 1만 +618%/-36%), 숏만 -67%. 만든 SOXS는 야후 60분봉과 수익 상관 .977, 2년 -99%로 같음."""
import sys, os, json, urllib.request as U; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from core import P, FEE, np, pd; SP = sys.argv[1]
def soxs(p):
    t = pd.DatetimeIndex(p.zt); c = p.zc; cl = (t.hour == 15) & (t.minute == 59); ref = np.full(len(c), np.nan); ref[cl] = c[cl]; ref = pd.Series(ref).shift(1).ffill().bfill().values; S = np.empty(len(c)); base = 100.; last = ref[0]
    for k in range(len(c)):
        if ref[k] != last: base *= 1 - (ref[k] / last - 1); last = ref[k]
        S[k] = base * (1 - (c[k] / last - 1))
    return S
def run(p, Z, side, buy, sell, stop=.2, start=None):
    r, c, o, H, K, n = p.r, p.c, p.o, p.h, p.K, p.n; Zb = Z[np.maximum(K - 1, 0)]; hit = (lambda x: x <= buy) if side > 0 else (lambda x: x >= buy); out = (lambda x: x >= sell) if side > 0 else (lambda x: x <= sell); T = []; i = 30; arm = True; idx = range(30, n - 1) if start is None else [start]
    for i0 in idx:
        if start is None and i0 < i: continue
        i = i0
        if start is None:
            if not hit(r[i]): arm = True
            if not (arm and H[i] and hit(r[i])): continue
        p1 = Zb[i]; p2 = 0; k2 = -1; av = p1; lim = p1 * (1 - stop); j = i; w = "보유"; x = Zb[-1]
        while j + 1 < n:
            j += 1; q = Z[K[j - 1]:K[j]]
            if len(q) and q.min() <= lim: x = q[np.argmax(q <= lim)]; w = "손절"; break
            if H[j]:
                if out(r[j]) and Zb[j] / av - 1 - FEE > 0: x = Zb[j]; w = "매도"; break
                if start is None and not p2 and side * (c[j] - o[j]) < 0 if side > 0 else (start is None and not p2 and c[j] > o[j]):
                    if hit(r[j]) and side * (r[i] - r[j]) > 0 and side * (c[i] - c[j]) > 0: p2 = Zb[j]; k2 = j; av = 2 / (1 / p1 + 1 / p2)
        T.append((p.e[i], p.e[j], i, j, k2, p1, p2, .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0), w)); arm = w == "매도" and not hit(r[j]); i = j + 1
    return pd.DataFrame(T, columns="d e i j k2 p1 p2 r w".split())
def equity(p, legs):
    v = np.ones(p.n); E = 1.; last = 0
    for t in sorted(legs, key=lambda q: q[1].i):
        Zb, x = t[0], t[1]; v[last:x.i + 1] = E
        for k in range(x.i + 1, x.j): v[k] = E * (.5 * Zb[k] / x.p1 + (.5 * Zb[k] / x.p2 if 0 <= x.k2 <= k else .5))
        E *= 1 + x.r; v[x.j] = E; last = x.j
    v[last:] = E; v = v[p.h]; return E - 1, (v / np.maximum.accumulate(v) - 1).min()
f = lambda t: f"{len(t)}번 승 {(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} 손절 {(t.w == '손절').sum()} 보유 {((t.e - t.d).dt.total_seconds() / 86400).mean():.1f}일" if len(t) else "0번"
if __name__ == "__main__":
    J = pd.read_pickle(f"{SP}/x/J.pkl"); p = P(J); S = soxs(p); L = p.zc; Sb = S[np.maximum(p.K - 1, 0)]
    try:
        j = json.load(U.urlopen(U.Request("https://query1.finance.yahoo.com/v8/finance/chart/SOXS?interval=60m&range=730d&includePrePost=false", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; y = pd.Series(j["indicators"]["quote"][0]["close"], pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None) + pd.Timedelta("1h")).dropna(); y = y[(y.index.hour <= 16)]
        m = pd.Series(S, pd.DatetimeIndex(p.zt)); m = m[~m.index.duplicated()].reindex(y.index - pd.Timedelta("1min"), method="ffill"); m.index = y.index; a = pd.concat([y, m], axis=1).dropna(); a = a[a.index >= a.index[0]]; ra = a.pct_change().dropna(); print(f"만든 SOXS 확인: 야후 60분봉 {len(a)}개 수익 상관 {ra.corr().iloc[0, 1]:.3f}, 처음→끝 야후 {a.iloc[-1, 0] / a.iloc[0, 0] - 1:+.0%} 만든 것 {a.iloc[-1, 1] / a.iloc[0, 1] - 1:+.0%}")
    except Exception as e: print("야후 SOXS 확인 실패", type(e).__name__)
    lg = run(p, L, 1, 30, 40); print("확인: 전략 1(롱)", f(lg), "| 해마다", {k: f"{v.mean():+.2%}({len(v)})" for k, v in lg.groupby(lg.d.dt.year).r})
    sh = run(p, S, -1, 70, 60); print("\n뒤집은 숏(SOXS)", f(sh), "| 2차 산 것", int((sh.k2 >= 0).sum()), "| 해마다", {k: f"{v.mean():+.2%}({len(v)})" for k, v in sh.groupby(sh.d.dt.year).r})
    print("   거래", [(f"{a:%y-%m-%d}", f"{b:+.1%}", w) for a, b, w in zip(sh.d, sh.r, sh.w)])
    for b_ in (65, 75):
        for s_ in (55, 65): x = run(p, S, -1, b_, s_); print(f"   이웃 1차 {b_} 매도 {s_}: {f(x)}")
    rr = [run(p, S, -1, 70, 60, start=i).r.iloc[0] for i in range(60, p.n - 30) if p.h[i]]; print(f"아무 때나 산 SOXS(같은 매도) {len(rr)}번 평균 {np.mean(rr):+.2%} 승 {np.mean(np.array(rr) > 0):.0%}")
    A = [(L[np.maximum(p.K - 1, 0)], x) for x in lg.itertuples()]; e1 = equity(p, A); hold = []; end = -1; both = sorted([(x.i, 0, x) for x in lg.itertuples()] + [(x.i, 1, x) for x in sh.itertuples()], key=lambda q: q[:2]); skip = 0
    for i, k, x in both:
        if i <= end: skip += 1; continue
        hold.append(((L if k == 0 else S)[np.maximum(p.K - 1, 0)], x)); end = x.j
    e2 = equity(p, hold); print(f"\n통장 전략 1만 {e1[0]:+.0%} 낙폭 {e1[1]:.0%} | 전략 1 + 숏 {e2[0]:+.0%} 낙폭 {e2[1]:.0%} (겹쳐서 버린 신호 {skip}번) | 숏만 {equity(p, [(Sb, x) for x in sh.itertuples()])[0]:+.0%} 낙폭 {equity(p, [(Sb, x) for x in sh.itertuples()])[1]:.0%}")
    print(f"그냥 보유 2년: 속슬 {L[-1] / L[0] - 1:+.0%} SOXS {S[-1] / S[0] - 1:+.0%}")
