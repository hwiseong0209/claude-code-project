"""anytime_like_soxl.py에 이어(12/28): '최근 속슬급'(그때 20일 평균 거래대금 27.7억 달러↑, 60일 평균 움직임 4.4%↑, 5거래일 이어짐) 종목에 전략 1 규칙을 진짜 4시간봉(미국 4·8·12·16시 시작)으로. 2024-12-24~2026-12-24, 비용 0.2%.
통장: 한 번에 하나. 1차 50% 2차 50%. 속슬 1차 신호가 오면 다음 봉 시가에 팔고 속슬로 갈아탐(전략 2와 같은 방법). 같은 때 겹치면 거래대금 큰 것.
결과 보기 전 정함: (1) 진짜 4시간봉에서 한 번 +2% 이상, 승률 75% 이상, 2025·2026 모두 플러스, 아무 때보다 +1%p 이상 (2) 통장에서 무작위로 골라도 중간값이 전략 1만(+618%)보다 낫고 3분의 2 이상 나으며 낙폭 -40%보다 얕음 (3) 이웃(거래대금 20억·40억, 움직임 4%·5%) 4개 중 3개 이상도 (2)를 만족.
결과: (1) 합격: 59번 승 86% +2.30%(2025 +1.7%, 2026 +2.5%, 아무 때 -0.16%). (2)(3) 불합격: 통장 +577%/-39%, 무작위 중간 +599%, 이웃 4개 중 1개만 나음. 속슬과 같은 날 빠져 신호가 겹치고, 속슬로 갈아탈 때 물린 채로 팔게 됨."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2", "/home/user/claude-code-project/research/screener"]; from alt3k import *; from like_soxl_rule import rsi, h1; from boll_4h import bars; from concurrent.futures import ThreadPoolExecutor as TP
from anytime_like_soxl import BAD
H4 = pd.Timedelta("4h")
def legs(b, i, r):
    o, l, c = b.o.values, b.l.values, b.c.values; p = c[i]; L = [(i, p)]; av = p; lim = p * .8; x, w = c[-1], "보유"; j = i
    for j in range(i + 1, len(c)):
        if l[j] <= lim: x, w = min(o[j], lim), "손절"; break
        if r[j] >= 40 and c[j] / av - 1 - FEE > 0: x, w = c[j], "매도"; break
        if len(L) == 1 and c[j] < o[j] and r[j] < r[i] and c[j] < p: L.append((j, c[j])); av = 2 / (1 / p + 1 / c[j])
    return L, x, w, j
def find(s, b, ok, dv):
    r = rsi(b.c); i = 40; arm = True; R = []
    while i < len(b) - 1:
        arm |= r[i] > 30
        if not (arm and r[i] <= 30 and ok[i]): i += 1; continue
        L, x, w, j = legs(b, i, r); t = b.index; R.append((s, t[i] + H4, t[j] + H4, [(t[k] + H4, q) for k, q in L], x, w, dv[i], sum(.5 * (x / q - 1 - FEE) for _, q in L))); arm = w == "매도"; i = j + 1
    q = [i for i in np.flatnonzero(ok)[::3] if 40 <= i < len(b) - 1]; return R, [(lambda z: sum(.5 * (z[1] / a - 1 - FEE) for _, a in z[0]))(legs(b, i, r)) for i in q]
def acct(T1, X, key, C, O_):
    ev = sorted([(v[0][3], 0, 0., n) for n, v in T1.items()] + [(d, 1, -z, i) for i, (d, z) in enumerate(zip(X.d, X[key]))]); R = list(X.itertuples()); eq = 1.; H = None; free = pd.Timestamp("2000"); sx = C["SOXL"]; out = []
    def close(x, e, px):
        nonlocal eq
        g = 0.
        for d, q in x.L:
            if d < e: r = px / q - 1 - FEE; g += .5 * r; out.append((d, e, eq * .5, r, 2, x.s, q))
        eq *= 1 + g
    for d, w, _, i in ev:
        if H is not None and H.e <= d: close(H, H.e, H.x); H = None
        if w == 1:
            if H is None and d >= free: H = R[i]
            continue
        t = d
        if H is not None: z = O_[H.s]; j = min(z.index.searchsorted(d), len(z) - 1); t2 = max(z.index[j], d); px, e = (z.iloc[j], t2) if H.e > t2 else (H.x, H.e); close(H, e, px); t = max(t, e); H = None
        g = 0.; pn = sx.iloc[sx.index.searchsorted(t, side="right") - 1]
        for u in T1[i]:
            r = u[5] if u[3] >= t else (1 + u[5] + FEE) * u[9] / pn - 1 - FEE; b = max(u[3], t)
            if u[4] > b: g += .5 * r; out.append((b, u[4], eq * .5, r, 1, "SOXL", pn if u[3] < t else u[9]))
        eq *= 1 + g; free = max(u[4] for u in T1[i])
    if H is not None: close(H, H.e, H.x)
    return pd.DataFrame(out, columns="d e a r st s p".split()), eq
if __name__ == "__main__":
    T1, V, X2, C, O_ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); A = {s: d for s, d in pd.read_pickle(f"{SP}/bb/alltime.pkl").items() if s not in BAD and s != "SOXL"}; H = pd.read_pickle(f"{SP}/bb/h1.pkl"); H.update(pd.read_pickle(f"{SP}/bb/fill.pkl")[0]); I = {}
    for s, d in A.items(): d = d["2024-06-01":]; dv, mv = (d.c * d.v).rolling(20).mean(), d.c.pct_change().abs().rolling(60, min_periods=30).mean(); I[s] = pd.DataFrame({"dv": dv.rolling(5).min().shift(1), "mv": mv.rolling(5).min().shift(1)})
    S = [s for s, x in I.items() if ((x.dv >= 2e9) & (x.mv >= .04))["2024-12-24":].any()]; need = [s for s in S if s not in H]; H.update({s: d for s, d in TP(12).map(h1, need) if d is not None}); B = {s: H[s].groupby(H[s].index.floor("4h")).agg(o=("o", "first"), l=("l", "min"), c=("c", "last")) for s in S if s in H}; print("종목", len(S), "새로 받음", len(need), "시간봉 없음", [s for s in S if s not in H])
    for s, b in B.items(): C[s] = pd.Series(b.c.values, b.index + H4); O_[s] = b.o
    g = np.random.default_rng(8); base = acct(T1, X2.iloc[:0], "dv", C, O_)[1]; print(f"전략 1만 {base - 1:+.0%}")
    for n, a, m in (("주 기준 27.7억·4.4%", 2.77e9, .044), ("20억·4.4%", 2e9, .044), ("40억·4.4%", 4e9, .044), ("27.7억·4%", 2.77e9, .04), ("27.7억·5%", 2.77e9, .05)):
        R, Y = [], []
        for s, b in B.items(): x = I[s].reindex(b.index.normalize()); ok = ((x.dv >= a) & (x.mv >= m)).values & (b.index >= "2024-12-24"); u, v = find(s, b, ok, x.dv.values); R += u; Y += v
        X = pd.DataFrame(R, columns="s d e L x w dv r".split()).sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True); st = X.w == "손절"; h = (X.e - X.d).dt.total_seconds() / 86400; print(f"\n## {n}: {X.s.nunique()}종목 {len(X)}번 승 {(X.r > 0).mean():.0%} 평균 {X.r.mean():+.2%} 손절 {st.sum()}(평균 {X.r[st].mean():+.1%}) 보유 중간 {h.median():.1f} 평균 {h.mean():.1f}일 | 해마다", {int(y): f"{q.mean():+.1%}({len(q)})" for y, q in X.groupby(X.d.dt.year).r}, f"아무 때 {np.mean(Y):+.2%}({len(Y)})")
        TT, e = acct(T1, X, "dv", C, O_); v = mtm(TT, C); mo = v.resample("ME").last().pct_change().dropna(); y = v.resample("YE").last(); o = TT[TT.st == 2]; G = o.groupby("e"); r2 = G.apply(lambda q: (q.a * q.r).sum() / q.a.iloc[0] * .5); q = np.sort(r2.values); w = np.array([acct(T1, X.assign(z=g.random(len(X))), "z", C, O_)[1] for _ in range(20)]); n1 = TT[TT.st == 1].groupby("e").ngroups; print(f"   통장 {e - 1:+.0%} 낙폭 {(v / v.cummax() - 1).min():.0%} | 2025 {y.iloc[1] - 1:+.0%} 2026 {y.iloc[-1] / y.iloc[1] - 1:+.0%} | 월 {(n1 + len(r2)) / 24:.1f}번(속슬 {n1}, 추가 {len(r2)} 한 번 {r2.mean():+.2%} 승 {(r2 > 0).mean():.0%}) 손해 달 {(mo < 0).sum()}/24 | 무작위 중간 {np.median(w) - 1:+.0%} 하위10% {np.quantile(w, .1) - 1:+.0%} 나음 {(w > base).mean():.0%} | 추가 몫 {np.prod(1 + r2):.2f}배, 좋은 3번 빼면 {np.prod(1 + q[:-3]):.2f}배")
        if n[0] == "주": print("   종목별", {s: f"{len(k)}번 {k.mean():+.1%}" for s, k in sorted(X.groupby("s").r, key=lambda z: -len(z[1]))}); pd.to_pickle(X, f"{SP}/bb/hotX.pkl")
    now = {s: (round(x.dv.iloc[-1] / 1e9, 1), f"{x.mv.iloc[-1]:.1%}") for s, x in I.items() if x.dv.iloc[-1] >= 2.77e9 and x.mv.iloc[-1] >= .044}; print("\n지금 기준에 드는 종목", dict(sorted(now.items(), key=lambda z: -z[1][0])))
