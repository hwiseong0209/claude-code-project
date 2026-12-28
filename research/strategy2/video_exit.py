"""영상의 익절법을 지금 전략 2(4시간봉 2.5 종가 이탈 + 하락쏠림 .59, 100억 달러↑)에 붙여 봄(12/28). 지금 = 가운데 선에서 전부, 5일 제한, 손절 -20%.
(가) 가운데 선에서 절반, 나머지는 본전 손절 걸고 상단 밴드나 5일 (나) 같은데 나머지가 가운데 선 아래로 끝나면 팖 (다) 가와 같고 나머지는 10일까지 (라) 전부 상단 밴드까지(5일).
합격(결과 보기 전): 지금보다 한 번 평균이 +0.5%p 이상 높고 24~25·26, 종목 절반 A·B, 100억 미만 다섯 곳 중 네 곳 이상에서 나음, 하루당 수익도 줄지 않음.
결과: 넷 모두 불합격. 지금 +5.29%(하루당 +1.38%), 가 +4.62%, 나 +4.91%, 다 +5.03%, 라 +4.35%. 예전 +5.09%와의 차이는 LITE 2026-07-29 장외 꼬리(559.61달러) 하나를 손절로 치느냐임(진짜인지 확인 못 함). 전략 1의 손절 4번은 정규장 저가나 다음 날 가격으로 모두 진짜로 확인."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy2"]; from boll_double import *
def one(z):
    s, d, h, ts = z; b, te = chart(h, d, 4); o, l, hi, c = (b[k].values for k in "olhc"); m = b.c.rolling(20).mean().values; sd = b.c.rolling(20).std(ddof=0).values; up = m + 2 * sd; R = []; ix = {t: i for i, t in enumerate(te)}
    for t in ts:
        i = ix.get(t)
        if i is None: continue
        p = c[i]; row = [s, t]
        for n in ("지금", "가", "나", "다", "라"):
            stop = p * .8; got = 0.; w = 1.; x = None
            for j in range(i + 1, len(c)):
                if l[j] <= stop: x = min(o[j], stop); break
                day = (te[j] - te[i]).total_seconds() / 86400
                if w == 1 and c[j] >= m[j] and n != "라":
                    if n == "지금": x = c[j]; break
                    got = .5 * (c[j] / p - 1); w = .5; stop = p if c[j] > p else stop
                    if day >= (10 if n == "다" else 5): x = c[j]; break
                    continue
                if (w < 1 or n == "라") and hi[j] >= up[j - 1] and up[j - 1] > c[j - 1]: x = max(o[j], up[j - 1]); break
                if n == "나" and w < 1 and c[j] < m[j]: x = c[j]; break
                if day >= (10 if n == "다" and w < 1 else 5): x = c[j]; break
            j = j if i + 1 < len(c) else i; x = c[-1] if x is None else x; row += [got + w * (x / p - 1) - FEE, (te[j] - te[i]).total_seconds() / 86400]
        R.append(row)
    return pd.DataFrame(R, columns=["s", "d"] + [f"{n}{k}" for n in ("지금", "가", "나", "다", "라") for k in ("", "일")])
if __name__ == "__main__":
    D, Z, _ = full(); T = pd.read_pickle(f"{SP}/bb/ma.pkl")[2.5]; T = T[T.v5 >= .59]; half = set(sorted(Z)[::2])
    with Pool(4) as p: X = pd.concat(p.map(one, [(s, D[s], Z[s], list(q.d)) for s, q in T.groupby("s")], chunksize=4)).merge(T[["s", "d", "cap", "r"]], on=["s", "d"])
    B = X[X.cap >= 1e10]; S = X[X.cap < 1e10]; print("원래 계산과 차이", f"{(B['지금'] - B.r).abs().max():.2%} 최대, 평균 {(B['지금'] - B.r).mean():+.2%}", len(B))
    for n in ("지금", "가", "나", "다", "라"): v = B[n]; a = B.s.isin(half); print(f"{n}: {v.mean():+.2%} 승 {(v > 0).mean():.0%} 보유 {B[n + '일'].mean():.1f}일 하루당 {v.mean() / B[n + '일'].mean():+.2%} | 24~25 {v[B.d < '2026'].mean():+.2%} 26 {v[B.d >= '2026'].mean():+.2%} | A {v[a].mean():+.2%} B {v[~a].mean():+.2%} | 100억 미만 {S[n].mean():+.2%}({len(S)})")
