"""tqqq.py에 이어 운 검사(12/28, 결과 보기 전 정함): 신호 대신 아무 4시간봉에서 같은 횟수만큼 사고 매도·2차·손절은 그대로 둔 것을 40번. 합격 = (1) 한 번 평균이 아무 때 산 것의 95% 위 (2) 통장(속슬 + TQQQ)이 아무 때 산 통장의 90% 위.
결과: 둘 다 합격. 가 한 번 +1.95% vs 아무 때 중간 +0.19%(95% +1.04%), 통장 +738% vs 아무 때 중간 +598%(90% +710%, 더 좋은 것 5%). 나 +1.10% vs -0.19%, 통장 +789% vs +587%(더 좋은 것 0%)."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from tqqq import *
def at(pt, rr, cc, oo, idx, buy=30):
    c, H, K, Z, n = pt.c, pt.h, pt.K, pt.zc, pt.n; T = []; last = -1
    for i in sorted(idx):
        if i <= last: continue
        p1 = c[i]; p2 = 0; k2 = -1; av = p1; lim = p1 * .8; x = c[-1]; j = i
        while j + 1 < n:
            j += 1; q = Z[K[j - 1]:K[j]]
            if len(q) and q.min() <= lim: x = q[np.argmax(q <= lim)]; break
            if H[j]:
                if rr[j] >= 40 and c[j] / av - 1 - FEE > 0: x = c[j]; break
                if not p2 and cc[j] < oo[j] and rr[j] <= buy and rr[j] < rr[i] and cc[j] < cc[i]: p2 = c[j]; k2 = j; av = 2 / (1 / p1 + 1 / p2)
        legs = [(pt.e[i], pt.e[j], x / p1 - 1 - FEE, p1)] + ([(pt.e[k2], pt.e[j], x / p2 - 1 - FEE, p2)] if p2 else []); T.append((pt.e[i], pt.e[j], sum(.5 * l[2] for l in legs), "", legs)); last = j
    return pd.DataFrame(T, columns="d e r w legs".split())
if __name__ == "__main__":
    Y = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); pt, pq = P(Y["TQQQ"]), P(Y["QQQ"]); al = lambda p, v: pd.Series(v, p.t).reindex(pt.t).ffill().values; T1, _, _, C0, _ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); z = Y["TQQQ"]; C = {"SOXL": C0["SOXL"], "TQQQ": pd.Series(z.c.values, z.index.tz_localize(None) + pd.Timedelta("1h"))}; g = np.random.default_rng(21)
    ok = np.flatnonzero(pt.h & (pt.e >= pd.Timestamp("2024-12-24")) & (pt.e <= pd.Timestamp("2026-11-24")))
    for nm, args in (("가 TQQQ 자기 RSI", (pt.r, pt.c, pt.o)), ("나 본주 QQQ RSI", (al(pq, pq.r), al(pq, pq.c), al(pq, pq.o)))):
        X = trades(pt, *args); e0 = acct(T1, X, C)[0]; hd = ((X.e - X.d).dt.total_seconds() / 86400).mean(); M, A, Dd = [], [], []
        for _ in range(40): R = at(pt, *args, g.choice(ok, len(X), replace=False)); M.append(R.r.mean()); M2 = R; a = acct(T1, R, C); A.append(a[0]); Dd.append(a[1])
        M, A = np.array(M), np.array(A); print(f"## {nm}: 신호 한 번 {X.r.mean():+.2%} | 아무 때 중간 {np.median(M):+.2%} 95% {np.quantile(M, .95):+.2%} 신호보다 좋았던 비율 {(M >= X.r.mean()).mean():.0%}")
        print(f"   통장 신호 {e0:+.0%} | 아무 때 통장 중간 {np.median(A):+.0%} 90% {np.quantile(A, .9):+.0%} 신호보다 좋았던 비율 {(A >= e0).mean():.0%} 낙폭 중간 {np.median(Dd):.0%}")
