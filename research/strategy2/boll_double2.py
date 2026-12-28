"""boll_double.py에 이어(12/28). (1) 같은 코드로 2.5 '종가도 밖'이 예전 결과(+2.04%, 326번)와 맞는지 (2) 2·3 꼬리에 거래량 조건(하락쏠림 .59↑, 숏은 .41↓)이나 20일선 방향을 붙이면 되나 (3) 속스→속슬/속스숏, 지수, 대형주 하나씩.
합격(결과 보기 전): (2)는 30번 이상, +2% 이상, 24~25·26·A·B·100억 미만 모두 플러스이고 지금 규칙(2.5 종가 + 거래량 +5.09%)보다 나아야 바꿈. (3)은 표본 30번 이상에 두 기간 모두 플러스일 때만 말함.
결과: (1) 맞음(+2.07% 327번 대 +2.04% 326번). (2) 불합격: 꼬리 롱+거래량 +2.36%(62번, 24~25 -1.98%), 제일 나은 '뚫기만+거래량' +3.53%(72번 승 67%, 나눠 봐도 모두 플러스)도 지금 규칙 +5.09%보다 못함. 숏은 모든 조건에서 마이너스. (3) 속스→속슬 4시간봉 +0.57%(25번), 속스숏 +0.37%(15번)로 표본 부족, 1시간봉은 마이너스."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_double import *; from boll_ma import slope
if __name__ == "__main__":
    D, Z, _ = full(); P = pd.read_pickle(f"{SP}/bb/capall.pkl"); P.update({k: v for k, v in pd.read_pickle(f"{SP}/bb/cap.pkl")[1].items() if v is not None}); half = set(sorted(Z)[::2]); Q = pd.read_pickle(f"{SP}/bb/double.pkl"); old = pd.read_pickle(f"{SP}/bb/ma.pkl")[2.5]; old = old[old.cap >= 1e10]
    with Pool(4) as pool:
        A = pd.concat(pool.map(job, [(s, D[s], Z[s], 4, 2.5, None, n) for n, s in enumerate(Z)], chunksize=8)); A["d"] = pd.to_datetime(A.d); A["r"] = A.r.astype(float); x = A[(A.side == 1) & (A.k == "종가도 밖")].copy(); x["cap"] = [at(s, t, P, D) for s, t in zip(x.s, x.d)]; x = x[x.cap >= 1e10]; m = x.merge(old[["s", "d", "r"]], on=["s", "d"], suffixes=("", "0")); print("(1) 새 코드 2.5 종가 밖", f(x), "예전", f(old), "| 같은 신호", len(m), "그중 수익 차이 0.5%p 넘는 것", int((abs(m.r - m.r0) > .005).sum()), "평균 차이", f"{(m.r - m.r0).mean():+.2%}")
        B = Q[4, 3.][0]; B = B[B.k.isin(["꼬리", "뚫기만", "종가도 밖"])]; u = B[["s", "d"]].drop_duplicates(); T = [(s, list(q)) for s, q in u.groupby("s").d]; F = pd.concat(pool.map(ds, [(s, Z[s], t) for s, t in T], chunksize=8)).drop_duplicates(["s", "d"]); G2 = pd.concat(pool.map(slope, [(s, D[s], Z[s], t) for s, t in T], chunksize=8)).drop_duplicates(["s", "d"])
    B = B.merge(F, on=["s", "d"], how="left").merge(G2, on=["s", "d"], how="left"); print("거래량 값 없음", int(B.v5.isna().sum()), "/", len(B))
    for side, nm in ((1, "롱"), (-1, "숏")):
        for k in ("꼬리", "뚫기만", "종가도 밖"):
            X = B[(B.side == side) & (B.k == k)]; v = X.v5 >= .59 if side > 0 else X.v5 <= .41; st = X["일봉 20"] <= -.023 if side > 0 else X["일봉 20"] >= .023; big = X.cap >= 1e10
            for n, w in (("거래량", v), ("20일선 " + ("가파른 내림" if side > 0 else "가파른 오름"), st), ("20일선 " + ("오름" if side > 0 else "내림"), X["일봉 20"] * side > 0)): y = X[w & big]; print(f"(2) {nm} {k} + {n}: {f(y)} | 24~25 {f(y[y.d < '2026'])} 26 {f(y[y.d >= '2026'])} | A {f(y[y.s.isin(half)])} B {f(y[~y.s.isin(half)])} | 100억 미만 {f(X[w & ~big])}")
    ix = "SOXX QQQ SPY IWM XLK XBI GDX XLF FXI IBIT ETHA".split()
    for (H, K), n in (((4, 3.), "4시간봉"), ((1, 3.), "1시간봉")):
        L = Q[H, K][1]; L = L[L.k == "꼬리"]
        for side, nm in ((1, "롱"), (-1, "숏")): w = L[L.side == side]; y = w[w.s == "SOXX"]; print(f"(3) {n} {nm}: 속스→{'속슬' if side > 0 else '속스숏(SOXS)'} {f(y)} 24~25 {f(y[y.d < '2026'])} 26 {f(y[y.d >= '2026'])} | 지수·업종 {f(w[w.s.isin(ix)])} | 대형주 하나 {f(w[~w.s.isin(ix)])}")
