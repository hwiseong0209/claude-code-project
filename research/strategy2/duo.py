"""전략 1(속슬 RSI, 2차 열어둠) + 전략 2(볼린저 2.5표준편차, 5일) 한 계좌(12/28). 2024-12-24~2026-12-24, 비용 0.2%, 낙폭은 판 뒤의 계좌 기준(들고 있는 동안의 평가손실은 안 셈).
결과 보기 전 정한 방법 셋: 가 = 돈을 반으로 나눠 따로 굴림(전략 1에 반: 1차 25%·2차 25%, 전략 2에 반을 한 종목). 나 = 한 통장에서 반(50%)씩 두 자리를 먼저 온 신호가 씀(속슬 1차·2차, 볼린저 각각 한 자리). 다 = 나와 같되 볼린저는 한 자리까지만(속슬 몫 한 자리는 늘 남김).
신호가 겹치면 거래대금 큰 종목부터. 들고 있는 것은 자기 매도 신호 전에 팔지 않음. 새벽(한국 0~7시) 볼린저 신호를 아침 7시 가격으로 처리한 경우도 봄(손절은 걸어 둔 주문이라 그대로).
결과: 전략 1만 +618%/-34%(월 1.8번), 다 +1,180%/-33%(월 6.1번), 새벽을 아침 7시에 처리해도 +856%/-32%. 가 +848%/-24%. 나는 +563%/-37%(속슬 신호를 놓침). 종목을 무작위로 골라도 다의 중간값 +825%, 하위 10% +587%. QQQ 보유 +30%/-23%, 단순 250일선 3배 -25%/-54%. (빠진 종목을 채우기 전 숫자. 최종은 duo_mtm.py)"""
import sys; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path[:0] = ["/home/user/claude-code-project/research/strategy2", "/home/user/claude-code-project/research/rsi/validate"]; import json; import boll_acct as BA; from boll_acct import table, load, Pool, pd, np, FEE, bars; START = pd.Timestamp("2024-12-24")
def s1():
    from add_under30 import run, V, L as LL; p = LL[0][1]; t = run(p, V[0][1]); e = pd.DatetimeIndex(p.e); from early_tp import g3; g = g3(p, 40, None, 999, 30); assert np.allclose(g.r, t.r); U = []
    for k in range(len(t)):
        i = e.get_loc(t.d[k]); x = t.d[k] + pd.Timedelta(days=g.day[k]); j = min(e.searchsorted(x), len(e) - 1); r1 = None; p2, at = t.p2[k], t["at"][k]; W = lambda p0, a: pd.Series(p.c[a + 1:j + 1] / p0 - 1, e[a + 1:j + 1])
        legs = [(t.p1[k], i)] + ([(p2, at)] if at >= 0 else []); tot = t.r[k] * 2; inv = sum(1 / q for q, _ in legs); X_ = (tot + len(legs) * (1 + FEE)) / inv
        for n, (q, a) in enumerate(legs): U.append(("SOXL", 1, n + 1, e[a], x, X_ / q - 1 - FEE, W(q, a), 9e99, k))
    return U
def s2(X, Z): return [(r.s, 2, 1, r.d, r.e, r.r, r.path, r.dv, i) for i, r in enumerate(X.itertuples())]
def morning(X, Z):
    """한국 0~7시에 나온 볼린저 신호·평균/기간 매도를 아침 7시 시가로"""
    def px(s, t):
        k = t.tz_localize("America/New_York").tz_convert("Asia/Seoul")
        if k.hour >= 7: return t, None
        q = k.normalize() + pd.Timedelta(hours=7); u = q.tz_convert("America/New_York").tz_localize(None); z = Z[s]; i = z.index.searchsorted(u); return (z.index[i], z.o.iloc[i]) if i < len(z) else (t, None)
    R = []
    for r in X.itertuples():
        z = Z[r.s]; b = z.c[:r.d - pd.Timedelta(seconds=1)].iloc[-1]; t0, p0 = px(r.s, r.d); p = p0 or b; end = b * (1 + r.r + FEE)
        if r.e <= t0: continue
        t1, p1 = (r.e, None) if r.why == "손절" else px(r.s, r.e); x = p1 or end; R.append((r.s, t0, t1, x / p - 1 - FEE, r.why, r.dv))
    Y = pd.DataFrame(R, columns="s d e r why dv".split()); Y["day"] = (Y.e - Y.d).dt.total_seconds() / 86400; return Y
def sim(U1, U2, mode):
    """현금 회계. 자리 = 그때 계좌의 절반(가: 전략 1은 25%씩, 전략 2는 50%)"""
    Q = sorted(U1 + U2, key=lambda u: (u[3], u[1], -u[7])); cash = 1.; op = []; curve = []; done = []; first = set()
    def close(t):
        nonlocal cash
        for o in sorted([o for o in op if o[0] <= t], key=lambda o: o[0]): cash += o[1] * (1 + o[2]); op.remove(o); curve.append((o[0], cash + sum(q[1] for q in op))); done.append(o)
    for s, st, leg, d, e, r, path, dv, k in Q:
        close(d); eq = cash + sum(q[1] for q in op); n1, n2 = sum(q[3] == 1 for q in op), sum(q[3] == 2 for q in op)
        if st == 1 and leg == 2 and k not in first: continue
        if any(q[4] == s for q in op) and st == 2: continue
        if mode == "가": w = .25 if st == 1 else .5; ok = st == 1 or n2 == 0
        elif mode == "나": w = .5; ok = n1 + n2 < 2
        elif mode == "다": w = .5; ok = n1 + n2 < 2 and (st == 1 or n2 == 0)
        elif mode == "1": w = .5; ok = st == 1
        else: w = 1.; ok = st == 2 and n2 == 0
        if not ok: continue
        a = min(cash, w * eq)
        if a < .05 * eq: continue
        if st == 1 and leg == 1: first.add(k)
        cash -= a; op.append((e, a, r, st, s, d))
    close(pd.Timestamp("2030-01-01")); c = pd.Series([v for _, v in curve], [t for t, _ in curve]); D = pd.DataFrame(done, columns="e a r st s d".split()); return c, D
if __name__ == "__main__":
    D = load(); Z = pd.read_pickle(f"{SP}/bb/h1.pkl")
    with Pool(4) as p: X = table(Z, D, p, cap=5)
    X = X[X.d >= START]; Y = morning(X, Z).sort_values(["d", "dv"], ascending=[True, False]); print("볼린저 신호", len(X), f"{X.r.mean():+.2%}", "| 새벽 신호를 7시에", len(Y), f"{Y.r.mean():+.2%} 승 {(Y.r > 0).mean():.0%}"); U1 = s1(); A = lambda T: [(r.s, 2, 1, r.d, r.e, r.r, None, r.dv, i) for i, r in enumerate(T.itertuples())]
    for n, T in (("제때", X), ("새벽은 아침 7시", Y)):
        for m, nm in (("1", "전략 1만"), ("2", "전략 2만(전액 한 종목)"), ("가", "반반 따로"), ("나", "한 통장, 먼저 온 신호"), ("다", "한 통장, 볼린저는 한 자리까지")):
            if m == "1" and n != "제때": continue
            c, d = sim(U1, A(T), m); mm = c.groupby(c.index.to_period("M")).last().reindex(pd.period_range("2024-12", "2026-12", freq="M")).ffill().fillna(1.); ent = d[(d.st == 2)].shape[0] + d[d.st == 1].groupby("e").ngroups; print(f"{n} {nm}: {c.iloc[-1] - 1:+.0%} 낙폭(판 값 기준) {(c / c.cummax().clip(lower=1) - 1).min():.0%} 월 {ent / 24:.1f}번 (속슬 {d[d.st == 1].groupby('e').ngroups}, 볼린저 {(d.st == 2).sum()}) 2025 {mm['2025-12'] - 1:+.0%} 2026 {mm['2026-12'] / mm['2025-12'] - 1:+.0%} 마이너스 달 {(mm.pct_change() < 0).sum()}/24 제일 나쁜 달 {mm.pct_change().min():+.0%}")
    rng = np.random.default_rng(1); W = []
    for _ in range(100): q = X.assign(dv=rng.random(len(X))); W.append(sim(U1, A(q), "다")[0].iloc[-1] - 1)
    print("'다'에서 종목을 무작위로 골랐을 때 100번: 중간", f"{np.median(W):+.0%} 하위10% {np.quantile(W, .1):+.0%}")
    f = lambda e: f"{e.iloc[-1] - 1:+.0%} 낙폭 {(e / e.cummax() - 1).min():.0%}"; g = lambda t: (lambda r: pd.Series(r["indicators"]["adjclose"][0]["adjclose"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna())(json.load(open(f"{SP}/v22b/stage/data/raw/yahoo/{t}.json"))["chart"]["result"][0]); q, tq = g("QQQ"), g("TQQQ"); on = (q > q.rolling(250).mean()).shift(1, fill_value=False); a = q.index > START; print("같은 기간 QQQ 보유", f((1 + q.pct_change()[a]).cumprod()), "| 단순 250일선 3배", f((1 + (tq.pct_change().reindex(q.index).where(on, 0) - on.ne(on.shift()) * .001)[a].fillna(0)).cumprod()))
