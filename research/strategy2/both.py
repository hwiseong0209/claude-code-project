"""전략 1(속슬, 2차 열어둠, 50/50) + 전략 2(코인 관련주 값차이) 한 계좌. 전략 1이 먼저: 신호 때 남은 현금에서 보유금액의 50%씩. 전략 2는 한 번에 보유금액의 w만큼, 현금이 모자라면 건너뜀. 비용: 기본 0.2%, 미끄러짐 추가 0.2%도 봄. 2025-01-02~."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy2", "/home/user/claude-code-project/research/rsi/validate"]; from bmnr_eth import *; from mdd_mtm import L
D, T = pd.read_pickle(f"{SP}/coin/runs.pkl"); rng = np.random.default_rng(1)
bad = tot = 0
for s in ("BMNR", "WULF", "HOOD"):
    raw = D[s][["o", "h", "l", "c"]]; k = "ETH" if s == "BMNR" else "BTC"; C = pd.read_pickle(f"{SP}/coin/{k}USDT.pkl")
    for i in rng.integers(200, len(raw) - 2, 25): cut = raw.iloc[:i + 1]; end = cut.index[-1] + pd.Timedelta(hours=1); z = prep(cut, C[C.index < end], cut.index[0]).z1; a, b = z.iloc[-2], D[s].z1.iloc[i - 1]; tot += 1; bad += abs(a - b) > 1e-6
print("미래 자료 확인(그 시점까지만 잘라 다시 계산):", tot, "번 중 다른 것", bad)
def s1(p):
    r, c, o, H, lo, K, zc, n = p.r, p.c, p.o, p.h, p.lo, p.K, p.zc, p.n; e = pd.DatetimeIndex(p.e); e = e.tz_convert("UTC").tz_localize(None) if e.tz is not None else e.tz_localize("America/New_York").tz_convert("UTC").tz_localize(None); i = 30; armed = True; R = []
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and H[i] and r[i] <= 30) or i >= n - 1: i += 1; continue
        p1, p2, t2, av, j, x, why = c[i], 0, None, c[i], i, None, ""
        while j + 1 < n:
            j += 1
            if lo[j] <= p1 * .8: q = zc[K[j - 1]:K[j]]; x = q[np.argmax(q <= p1 * .8)]; why = "손절"; break
            if H[j]:
                if r[j] >= 40 and c[j] / av - 1 - FEE > 0: x = c[j]; why = "매도"; break
                if not p2 and c[j] < o[j] and r[j] < r[i] and c[j] < p1: p2, t2 = c[j], e[j]; av = 2 / (1 / p1 + 1 / p2)
        R.append((e[i], p1, t2, p2, e[j], c[j] if x is None else x)); armed = why == "매도" and r[j] > 30; i = j + 1
    return R, pd.Series(c, e)
R1, P1 = s1(L[0][1]); A0 = pd.Timestamp("2025-01-02"); R1 = [r for r in R1 if r[0] >= A0]; dd = lambda e: (e / e.cummax() - 1).min(); clk = pd.DatetimeIndex(sorted(set().union(*[set(d.index) for d in D.values()]) | set(P1[A0:].index)))
PX = pd.DataFrame({s: d.c.reindex(clk, method="ffill") for s, d in D.items()}); PX["1"] = P1.reindex(clk, method="ffill")
def sim(w, use1=True, use2=True, slip=0., only=None):
    ev = []
    if use1:
        for k, (a, p1, b, p2, x, q) in enumerate(R1): ev += [(a, 1, "1a", k), (x, 0, "1x", k)] + ([(b, 1, "1b", k)] if b is not None else [])
    if use2:
        for s, t in T.items():
            ix = D[s].index
            for r in t[t.d >= A0].itertuples(): j = min(ix.get_loc(r.d) + r.n, len(ix) - 1); ev += [(r.d, 2, "2a", (s, r.Index)), (ix[j] + pd.Timedelta(minutes=59 if r.why == "손절" else 0), 0, "2x", (s, r.Index))]
    ev.sort(key=lambda z: (z[0], z[1])); cash, h1_, h2 = 1., [], {}; E = np.empty(len(clk)); ei = 0; n1 = n2 = sk = 0; V = PX.to_dict("series"); arr = {s: PX[s].values for s in PX}; mx = 0; eqv = lambda c: cash + sum(a * arr["1"][c] / p for a, p in h1_) + sum(a * arr[s][c] / p for (s, _), (a, p) in h2.items())
    for c, t in enumerate(clk):
        while ei < len(ev) and ev[ei][0] <= t:
            _, _, m, k = ev[ei]; ei += 1; eq = eqv(c)
            if m in ("1a", "1b"): a = min(cash, .5 * eq if m == "1a" else (h1_[0][0] if h1_ else 0)); cash -= a; h1_.append((a, R1[k][1 if m == "1a" else 3])); n1 += m == "1a"
            elif m == "1x": cash += sum(a * (R1[k][5] / p - FEE) for a, p in h1_); h1_ = []
            elif m == "2a":
                a = w * eq
                if cash < a: sk += 1
                else: cash -= a; h2[k] = (a, D[k[0]].o[T[k[0]].d[k[1]]]); n2 += 1; mx = max(mx, len(h2))
            elif k in h2: a, p = h2.pop(k); cash += a * (1 + T[k[0]].r[k[1]] - slip)
        E[c] = eqv(c)
    e = pd.Series(E, clk); m = (clk[-1] - A0).days / 30.4; y = e.groupby(e.index.year).last(); return f"매매 {n1 + n2}번 한 달 {(n1 + n2) / m:.1f}번(전략1 {n1}, 전략2 {n2}, 돈 없어 건너뜀 {sk}) | 총 {e.iloc[-1] - 1:+.0%} 낙폭 {dd(e):.0%} | 25년 {y.iloc[0] - 1:+.0%} 26년 {y.iloc[1] / y.iloc[0] - 1:+.0%} | 동시에 최대 {mx}개"
print("전략 1만       ", sim(0, use2=False))
for w in (.1, .2): print(f"전략 2만 {w:.0%}씩  ", sim(w, use1=False)); print(f"둘 다 {w:.0%}씩     ", sim(w)); print(f"   미끄러짐 0.2% 더", sim(w, slip=.002))
A = pd.concat(T.values()); A = A[A.d >= A0]; print("전략 2 보유 중간(장중 시간)", A.n.median(), "길게", A.n.quantile(.9), "| 달마다 횟수", dict(A.d.dt.strftime("%y-%m").value_counts().sort_index()), "| 달 평균 플러스", f"{(A.r.groupby(A.d.dt.strftime('%y-%m')).mean() > 0).sum()}/{A.d.dt.strftime('%y-%m').nunique()}")
