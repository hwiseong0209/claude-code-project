"""12/28 사용자: "볼밴이 굳이 4시간봉일 필요는 없어". 전략 2 규칙(20봉, 종가가 2.5표준편차 하단 밖 → 가운데 선·5일에 매도, 손절 -20%, 100억 달러↑, 움직임 4%↑, 거래량 조건 하락쏠림 .59↑, 비용 0.2%)을 봉 길이만 바꿔 비교: 1시간(정규장만 / 장외 포함)·2·4·8시간·일봉. 2024-01~2026-12. 표준편차 2·3도.
거래량 조건의 .59는 4시간봉에서 고른 값이라 4시간봉이 조금 유리함 → 조건 없는 것도 같이 봄.
합격(결과 보기 전): 4시간봉을 바꾸려면 (1) 30번 이상, 한 번 +2% 이상, 들고 있는 하루당 +1% 이상 (2) 통장(속슬과 번갈아 3종목) 무작위 중간값이 4시간봉보다 높고 낙폭이 3%p 넘게 깊지 않음 (3) 24~25·26, 종목 절반 A·B, 100억 미만 모두 플러스 (4) 바로 옆 봉 길이도 통장에서 전략 1만보다 나음.
결과: 4시간봉 2.5+거래량이 제일 나음(+5.19% 98번, 통장 무작위 중간 +873%). 같은 규칙으로 1시간 정규장 +1.96%(178) +702%, 1시간 장외 포함 +324%, 2시간 +2.03%(128) +556%, 8시간 +3.70%(92) +672%, 일봉 +4.92%(35) +605%. 바꿀 봉은 없음. 눈에 띄는 것은 2시간봉 3.0+거래량 +3.51%(43번 승 84%, 2.2일) +795% -> boll_tf2.py."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_double import *; from alt3k import altk, repk
TF = ["1시간 정규장", "1시간", "2시간", "4시간", "8시간", "일봉"]
def frame(z, e, d, n):
    if n == "일봉": b = d["2023-10":][["o", "h", "l", "c"]]; return b, b.index + pd.Timedelta("16h")
    if n == "1시간 정규장": b = z[~e]; return b, b.index + pd.to_timedelta(np.where((b.index.hour == 15) & (b.index.minute == 30), 30, 60), unit="m")
    H = int(n[0]); b = z if H == 1 else z.groupby(z.index.floor(f"{H}h")).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last")); return b, b.index + pd.Timedelta(f"{H}h")
def sig(a):
    s, d, z0, seed = a; z, e = clean(z0, d); g = np.random.default_rng(seed); R = []
    for n in TF:
        b, te = frame(z, e, d, n); f = prep(d, b); c = b.c.values; m = b.c.rolling(20).mean().values; sd = b.c.rolling(20).std(ddof=0).values; ok = ((f.dv >= 3e8) & (f.mv >= .04) & (f.n >= 250)).values & (c >= 5) & (te >= pd.Timestamp("2024-02-10")); ok[:20] = False; ok[-1] = False; dv = f.dv.values
        for K in (2., 2.5, 3., 0):
            v = np.flatnonzero(ok & (c < m - K * sd)); last = -1
            if K == 0: v = np.sort(g.permutation(v)[:40])
            for i in v:
                if i <= last and K: continue
                r, w, j = sim(b, b, te, i, 1, c[i], False, m); last = j; R.append((s, n, K, te[i], te[j], c[i], r, w, dv[i]))
    X = pd.DataFrame(R, columns="s tf K d e p r w dv".split())
    return X.merge(ds((s, z0, list(X.d.unique())))[["s", "d", "v5"]], on=["s", "d"]) if len(X) else X.assign(v5=0.)
if __name__ == "__main__":
    D, Z, _ = full(); P = pd.read_pickle(f"{SP}/bb/capall.pkl"); P.update({k: v for k, v in pd.read_pickle(f"{SP}/bb/cap.pkl")[1].items() if v is not None}); half = set(sorted(Z)[::2]); T1, _, X2, C0, O0 = pd.read_pickle(f"{SP}/bb/alt3.pkl"); C, O_ = {"SOXL": C0["SOXL"]}, {}; g = np.random.default_rng(5)
    with Pool(4) as pool: X = pd.concat([x for x in pool.map(sig, [(s, D[s], Z[s], n) for n, s in enumerate(Z)], chunksize=6) if len(x)]).reset_index(drop=True)
    X["cap"] = [at(s, t, P, D) for s, t in zip(X.s, X.d)]; X["h"] = (X.e - X.d).dt.total_seconds() / 86400; X.to_pickle(f"{SP}/bb/tf.pkl"); base = altk(T1, X.iloc[:0].assign(st=2), "dv", C, O_)[1]; print(f"전략 1만 {base - 1:+.0%}")
    for s in X.s.unique(): z, _ = clean(Z[s], D[s]); C[s] = pd.Series(z.c.values, z.index + pd.Timedelta("1h")); O_[s] = z.o
    B = X[X.cap >= 1e10]; S = X[X.cap < 1e10]
    for n in TF:
        print(f"\n## {n} | 아무 때 {f(B[(B.tf == n) & (B.K == 0)])}")
        for K, vol in ((2., 1), (2.5, 0), (2.5, 1), (3., 1)):
            q = lambda A: A[(A.tf == n) & (A.K == K) & ((A.v5 >= .59) | (not vol))]; x, u = q(B), q(S); a = x.s.isin(half); y = x[x.d >= "2024-12-24"].sort_values(["d", "dv"], ascending=[True, False]).assign(st=2).reset_index(drop=True); w = np.array([altk(T1, y.assign(z=g.random(len(y))), "z", C, O_, 3)[1] for _ in range(9)])
            print(f"{K}{' 거래량' if vol else ' 조건 없음'}: {f(x)} 보유 {x.h.mean():.1f}일 하루당 {x.r.mean() / x.h.mean():+.2%} 손절 {(x.w == '손절').sum()} | 24~25 {x.r[x.d < '2026'].mean():+.1%} 26 {x.r[x.d >= '2026'].mean():+.1%} A {x.r[a].mean():+.1%} B {x.r[~a].mean():+.1%} 100억 미만 {f(u)} | 통장 무작위 중간 {np.median(w) - 1:+.0%}")
            if K == 2.5 and vol: repk("   통장", *altk(T1, y, "dv", C, O_, 3), C)
