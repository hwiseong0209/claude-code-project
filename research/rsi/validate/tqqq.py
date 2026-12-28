"""12/28 사용자: "티큐로 한번 해봐" -> 전략 1 규칙을 그대로 TQQQ에. 최근 2년(2024-12-24~2026-12-24, 전략 1과 같은 기간), 야후 60분봉으로 4시간봉을 만듦, 비용 0.2%.
가 = TQQQ 자기 4시간봉 RSI. 나 = 본주 QQQ 4시간봉 RSI(사용자: 레버리지는 본주 기준), 2차 음봉·가격 조건도 QQQ로 봄. 사고파는 건 TQQQ.
통장: 속슬이 먼저. 아무것도 없을 때만 TQQQ를 사고, TQQQ를 들고 있는데 속슬 1차가 오면 TQQQ를 팔고 갈아탐. 속슬을 들고 있을 때 온 TQQQ 신호는 버림.
합격(결과 보기 전, 모두): (1) 보유 하루당 +1% 이상(사용자 기준) (2) 2025·2026 모두 플러스 (3) 1차 RSI 28·32도 하루당 플러스 (4) 통장이 전략 1만보다 +50%p 이상, 최대 낙폭 3%p 넘게 안 깊어짐.
결과: 가(TQQQ 자기 RSI) 45번 승 93% +1.95% 보유 2.5일 하루당 +0.79%로 (1)만 불합격, 2025 +1.7% 2026 +2.1%, RSI 28·32 +0.84·+0.73%/일, 통장 +738%/-36%(전략 1만 +618%/-36%), 속슬과 겹침 67%. 나(QQQ RSI) +1.10% 하루당 +0.45%, 2025 -0.3%로 불합격이지만 통장 +789%/-36%."""
import sys, os; sys.dont_write_bytecode = True; sys.path[:0] = [os.path.dirname(os.path.abspath(__file__)), "/home/user/claude-code-project/research/strategy3"]; from core import P, FEE, np, pd; SP = sys.argv[1]; from alt3 import mtm
def trades(pt, rr, cc, oo, buy=30):
    c, H, K, Z, n = pt.c, pt.h, pt.K, pt.zc, pt.n; T = []; i = 30; arm = True
    while i < n - 1:
        arm |= rr[i] > buy
        if not (arm and H[i] and rr[i] <= buy): i += 1; continue
        p1 = c[i]; p2 = 0; k2 = -1; av = p1; lim = p1 * .8; w = "보유"; x = c[-1]; j = i
        while j + 1 < n:
            j += 1; q = Z[K[j - 1]:K[j]]
            if len(q) and q.min() <= lim: x = q[np.argmax(q <= lim)]; w = "손절"; break
            if H[j]:
                if rr[j] >= 40 and c[j] / av - 1 - FEE > 0: x = c[j]; w = "매도"; break
                if not p2 and cc[j] < oo[j] and rr[j] <= buy and rr[j] < rr[i] and cc[j] < cc[i]: p2 = c[j]; k2 = j; av = 2 / (1 / p1 + 1 / p2)
        legs = [(pt.e[i], pt.e[j], x / p1 - 1 - FEE, p1)] + ([(pt.e[k2], pt.e[j], x / p2 - 1 - FEE, p2)] if p2 else []); T.append((pt.e[i], pt.e[j], sum(.5 * l[2] for l in legs), w, legs)); arm = w == "매도" and rr[j] > buy; i = j + 1
    X = pd.DataFrame(T, columns="d e r w legs".split()); return X[X.d >= "2024-12-24"].reset_index(drop=True)
def acct(T1, Q, C):
    S = [(min(u[3] for u in v), max(u[4] for u in v), "SOXL", [(u[3], u[4], u[5], u[9]) for u in v]) for v in T1.values()]; ev = sorted(S + [(x.d, x.e, "TQQQ", x.legs) for x in Q.itertuples()], key=lambda a: (a[0], a[2] != "SOXL")); E = 1.; cur = None; out = []; q = C["TQQQ"]; used = 0; cut = 0
    def done(h, t=None):
        nonlocal E; a = .5 * h[4]; g = 0
        for d, e, r, p in h[3]:
            if t is not None and d >= t: continue
            if t is not None and e > t: r = q.iloc[q.index.searchsorted(t, side="right") - 1] / p - 1 - FEE; e = t
            g += .5 * r; out.append((d, e, a, r, 1 if h[2] == "SOXL" else 2, h[2], p))
        E = h[4] * (1 + g)
    for h in ev:
        if cur and cur[1] <= h[0]: done(cur); cur = None
        if cur is None: cur = (*h, E); used += h[2] == "TQQQ"
        elif cur[2] == "TQQQ" and h[2] == "SOXL": done(cur, h[0]); cut += 1; cur = (*h, E)
    if cur: done(cur)
    T = pd.DataFrame(out, columns="d e a r st s p".split()); v = mtm(T, C); return E - 1, (v / v.cummax() - 1).min(), used, cut, T
f = lambda t: f"{len(t)}번 승 {(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} 손절 {(t.w == '손절').sum()} 보유 {((t.e - t.d).dt.total_seconds() / 86400).mean():.1f}일 하루당 {t.r.mean() / ((t.e - t.d).dt.total_seconds() / 86400).mean():+.2%} | " + " ".join(f"{k} {v.mean():+.1%}({len(v)})" for k, v in t.groupby(t.d.dt.year).r)
if __name__ == "__main__":
    Y = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); pt, pq = P(Y["TQQQ"]), P(Y["QQQ"]); al = lambda p, v: pd.Series(v, p.t).reindex(pt.t).ffill().values; T1, _, _, C0, _ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); z = Y["TQQQ"]; C = {"SOXL": C0["SOXL"], "TQQQ": pd.Series(z.c.values, z.index.tz_localize(None) + pd.Timedelta("1h"))}
    W = [(min(u[3] for u in v), max(u[4] for u in v)) for v in T1.values()]; e1, d1, *_ = acct(T1, trades(pt, pt.r, pt.c, pt.o).iloc[:0], C); print(f"전략 1만 {e1:+.0%} 낙폭 {d1:.0%} | TQQQ 그냥 보유 {C['TQQQ']['2024-12-24':].iloc[-1] / C['TQQQ']['2024-12-24':].iloc[0] - 1:+.0%}")
    for nm, args in (("가 TQQQ 자기 RSI", (pt.r, pt.c, pt.o)), ("나 본주 QQQ RSI", (al(pq, pq.r), al(pq, pq.c), al(pq, pq.o)))):
        X = trades(pt, *args); o = np.array([any(a <= e and b >= d for a, b in W) for d, e in zip(X.d, X.e)]); print(f"\n## {nm}: {f(X)} | 속슬과 겹침 {o.mean():.0%}")
        for b in (28, 32): print(f"   1차 RSI {b}: {f(trades(pt, *args, buy=b))}")
        e, dd, used, cut, T = acct(T1, X, C); o2 = T[T.st == 2]; print(f"   통장 속슬 + TQQQ: {e:+.0%} 낙폭 {dd:.0%} | TQQQ {used}번 산 것 중 갈아타느라 판 것 {cut}번, TQQQ 다리 평균 {o2.r.mean():+.2%} | 월 {(43 + used) / 24:.1f}번")
