"""12/28 사용자: "끼워맞추기야?" 2시간봉 3.0+거래량(boll_tf2.py)과 지금 규칙(4시간봉 2.5+거래량)이 골라서 좋아 보이는 것인지 검사.
결과 보기 전 정함: (1) 안 본 때: 하루 움직임 2.5~4%라 여태 뺐던 100억 달러↑ 종목·시기에서 플러스이고 아무 때보다 +1%p 이상 (2) 고르기 재연: 봉 6 x 조건 4 = 24칸 중 절반(종목 A/B, 앞/뒤 기간)에서 1등을 골라 나머지 절반에서 재면 얼마나 줄어드나. 1등의 나머지 절반 성적이 24칸 평균보다 나아야 함 (3) 같은 주 안에서 섞어 24칸 중 최고가 이만큼 나올 우연 확률 5% 아래 (4) 4시간봉 신호에 2시간봉 대신 아무 때 산 거래를 같은 수만큼 보태도 통장이 +988%가 되나: 95% 넘게 못 미쳐야 함.
넷 다 되면 끼워맞추기 아님, 둘 이하면 끼워맞추기로 보고 뺌.
결과: 2시간봉 3.0은 4개 중 (2)만 합격이라 뺌. (1) 안 본 때 +0.71%(137번 승 63%), 아무 때 +0.19%라 차이 0.5%p. (3) 우연 확률 5.8%. (4) 아무 때 산 거래를 보태도 9%는 이만큼 나옴.
지금 규칙(4시간봉 2.5+거래량)도 (1) 안 본 때 +1.04%(299번 승 62%), 아무 때 +0.33% (3) 우연 22%로 불합격, (2)는 여덟 번 모두 24칸 평균보다 나음. 방향은 맞지만 +5%는 부풀려진 값이고 실제 기대는 +1~3%."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_tf import *
def low(a):
    s, d, z0, seed = a; z, e = clean(z0, d); g = np.random.default_rng(seed); R = []
    for n, K in (("2시간", 3.), ("4시간", 2.5)):
        b, te = frame(z, e, d, n); f = prep(d, b); c = b.c.values; m = b.c.rolling(20).mean().values; sd = b.c.rolling(20).std(ddof=0).values; ok = ((f.dv >= 3e8) & (f.mv >= .025) & (f.mv < .04) & (f.n >= 250)).values & (c >= 5) & (te >= pd.Timestamp("2024-02-10")); ok[:20] = False; ok[-1] = False
        for k in (K, 0):
            v = np.flatnonzero(ok & (c < m - k * sd)); last = -1; v = v if k else np.sort(g.permutation(v)[:30])
            for i in v:
                if i > last or not k: r, w, j = sim(b, b, te, i, 1, c[i], False, m); last = j; R.append((s, n, k, te[i], te[j], r))
    X = pd.DataFrame(R, columns="s tf K d e r".split()); return X.merge(ds((s, z0, list(X.d.unique())))[["s", "d", "v5"]], on=["s", "d"]) if len(X) else X.assign(v5=0.)
if __name__ == "__main__":
    D, Z, _ = full(); P = pd.read_pickle(f"{SP}/bb/capall.pkl"); P.update({k: v for k, v in pd.read_pickle(f"{SP}/bb/cap.pkl")[1].items() if v is not None}); X = pd.read_pickle(f"{SP}/bb/tf.pkl"); X = X[X.cap >= 1e10].reset_index(drop=True); half = set(sorted(Z)[::2]); g = np.random.default_rng(7)
    with Pool(4) as pool: Y = pd.concat([x for x in pool.map(low, [(s, D[s], Z[s], n) for n, s in enumerate(Z)], chunksize=6) if len(x)])
    Y["cap"] = [at(s, t, P, D) for s, t in zip(Y.s, Y.d)]; Y = Y[Y.cap >= 1e10]
    for n, K in (("2시간", 3.), ("4시간", 2.5)): q = Y[(Y.tf == n) & (Y.K == K)]; v = q[q.v5 >= .59]; print(f"(1) 안 본 때(움직임 2.5~4%) {n} {K}+거래량 {f(v)} 24~25 {f(v[v.d < '2026'])} 26 {f(v[v.d >= '2026'])} | 조건 없음 {f(q)} | 아무 때 {f(Y[(Y.tf == n) & (Y.K == 0)])}")
    cell = [(n, K, v) for n in TF for K, v in ((2., 1), (2.5, 0), (2.5, 1), (3., 1))]; I = np.stack([((X.tf == n) & (X.K == K) & ((X.v5 >= .59) | (not v))).values for n, K, v in cell], 1); r, h = X.r.values, X.h.values; a = X.s.isin(half).values; t = (X.d < X.d[X.K > 0].quantile(.5)).values
    def rate(m, w="r"): return np.array([(r[I[:, j] & m].mean() if w == "r" else r[I[:, j] & m].sum() / h[I[:, j] & m].sum()) if (I[:, j] & m).sum() >= 10 else np.nan for j in range(len(cell))])
    for w, nm in (("r", "한 번 평균"), ("h", "하루당")):
        for n, m in (("A→B", a), ("B→A", ~a), ("앞→뒤", t), ("뒤→앞", ~t)): x, y = rate(m, w), rate(~m, w); j = np.nanargmax(x); o = np.argsort(-np.nan_to_num(x, nan=-9))[:3]; print(f"(2) {nm} {n}: 1등 {cell[j][0]} {cell[j][1]}{'+거래량' if cell[j][2] else ''} {x[j]:+.2%} → 나머지 절반 {y[j]:+.2%} | 24칸 평균 {np.nanmean(y):+.2%} | 지금 규칙(4시간 2.5+거래량) {y[cell.index(('4시간', 2.5, 1))]:+.2%} 2시간 3.0 {y[cell.index(('2시간', 3., 1))]:+.2%} | 두 절반 순위 상관 {pd.Series(x).where(~np.isnan(y)).rank().corr(pd.Series(y).where(~np.isnan(x)).rank()):.2f}")
    U = X[X.K > 0].index.values; wk = X.d.dt.to_period("W").astype(str).values[U]; Iu = I[U]; ru, hu = r[U], h[U]; ord_ = np.argsort(wk, kind="stable"); ws = wk[ord_]; cnt = Iu.sum(0); real = {c: rate(np.ones(len(X), bool), "h")[cell.index(c)] for c in (("4시간", 2.5, 1), ("2시간", 3., 1))}; H = []; tfu = X.tf.values[U]
    grp = pd.Series(np.arange(len(U))).groupby([wk, tfu]).indices.values(); grp = [np.asarray(q) for q in grp if len(q) > 1]
    for _ in range(1500):
        o = np.arange(len(U))
        for q in grp: o[q] = q[g.permutation(len(q))]
        z = (Iu * ru[o][:, None]).sum(0) / (Iu * hu[o][:, None]).sum(0); H.append(np.nanmax(np.where(cnt >= 30, z, np.nan)))
    print("(3) 같은 주·같은 봉 안에서 섞었을 때 하루당 최고:", f"중간 {np.median(H):+.2%} 95% {np.quantile(H, .95):+.2%}", {f"{c[0]} {c[1]}": f"{v:+.2%} 우연 {(np.array(H) >= v).mean():.1%}" for c, v in real.items()})
    T1, _, X2, C0, O0 = pd.read_pickle(f"{SP}/bb/alt3.pkl"); C, O_ = {"SOXL": C0["SOXL"]}, {}
    for s in X.s.unique(): z, _ = clean(Z[s], D[s]); C[s] = pd.Series(z.c.values, z.index + pd.Timedelta("1h")); O_[s] = z.o
    N = lambda n, K, v=1: X[(X.tf == n) & (X.K == K) & ((X.v5 >= .59) | (not v)) & (X.d >= "2024-12-24")].assign(st=2); x4, x2, r0 = N("4시간", 2.5), N("2시간", 3.), N("2시간", 0, 0); acc = lambda Q: altk(T1, (y := Q.sort_values("d").drop_duplicates(["s", "d"]).reset_index(drop=True)).assign(z=g.random(len(y))), "z", C, O_, 3)[1]
    both = np.median([acc(pd.concat([x4, x2])) for _ in range(9)]); w = np.array([acc(pd.concat([x4, r0.sample(len(x2), random_state=i)])) for i in range(120)]); wks = set(x2.d.dt.to_period("W")); r1 = r0[r0.d.dt.to_period("W").isin(wks)]; w1 = np.array([acc(pd.concat([x4, r1.sample(min(len(x2), len(r1)), random_state=i)])) for i in range(120)])
    print(f"(4) 둘 다 {both - 1:+.0%} | 4시간봉만 {np.median([acc(x4) for _ in range(9)]) - 1:+.0%} | 아무 때 {len(x2)}번 보태면 중간 {np.median(w) - 1:+.0%} 95% {np.quantile(w, .95) - 1:+.0%} 이만큼 나올 확률 {(w >= both).mean():.0%} | 같은 주의 아무 때 중간 {np.median(w1) - 1:+.0%} 확률 {(w1 >= both).mean():.0%}")
