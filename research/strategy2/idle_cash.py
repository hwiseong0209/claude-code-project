"""12/28 사용자: "어차피 1차매수의 비중이 높잖아 속슬" -> 속슬을 1차(50%)만 들고 있는 동안 남는 현금으로 전략 2(공포 점수, 100억 달러↑)를 삼. 최근 2년, 비용 0.2%.
지금 방식 = 속슬을 들고 있으면 전략 2를 안 삼, 속슬 신호가 오면 전략 2를 팔고 갈아탐(alt3k.altk).
가 = 1차만 들고 있을 때 남은 현금으로 전략 2(한 종목 = 통장의 1/3, 현금 안에서). 속슬 2차가 오면 전략 2를 팔아 2차 돈을 마련.
다 = 가와 같으나 속슬 2차 때 전략 2를 팔지 않고, 남은 현금만큼만 2차를 삼.
합격(결과 보기 전): 신호 순서를 무작위로 25번 바꾼 중간값이 (1) 지금 방식보다 +50%p 이상 (2) 최대 낙폭이 전략 1만(-36%)보다 3%p 넘게 깊지 않음 (3) 통장 안 전략 2 거래 한 번 평균 +2% 이상 (4) 통장에서 전략 2의 제일 좋은 3번을 빼도 전략 1만보다 나음.
결과: 불합격. 무작위 25번 중간: 지금 방식 +684%/-37%(전략 2 38번 +0.91%), 가 +632%/-37%(47번 +0.87%, 2차 때 물린 채 팖), 다 +442%/-37%(48번 +2.26%지만 속슬 2차가 작아짐). 전략 1만 +618%/-36%. 속슬 1차만 들고 있을 때는 시장이 빠지는 중이라 그때 산 전략 2도 같이 빠짐."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from panic2 import *; from alt3 import mtm
def sell(o, t, O_):
    x = o["x"]; z = O_[x.s]; j = min(z.index.searchsorted(t), len(z) - 1); t2 = max(z.index[j], t); return (z.iloc[j] / x.p - 1 - FEE, t2) if x.e > t2 else (x.r, x.e)
def sim(T1, Y, C, O_, mode, k=3):
    ev = []
    for n, v in T1.items():
        L = sorted(v, key=lambda u: u[3]); ev += [(L[0][3], 1, n)] + ([(L[1][3], 2, n)] if len(L) > 1 else []) + [(max(u[4] for u in L), 0, n)]
    ev += [(r.d, 3, i) for i, r in enumerate(Y.itertuples())]; ev.sort(key=lambda q: (q[0], q[1] != 0, q[1])); R = list(Y.itertuples()); cash = 1.; S2 = []; SX = None; out = []; sx = C["SOXL"]
    def free(need, t):
        nonlocal cash; tb = t
        for o in sorted(S2, key=lambda o: o["x"].d):
            if cash >= need - 1e-12: break
            r, e = sell(o, t, O_); cash += o["a"] * (1 + r); S2.remove(o); out.append((o["x"].d, e, o["a"], r, 2, o["x"].s, o["x"].p)); tb = max(tb, e)
        return tb
    def leg(u, a, tb):
        pn = sx.iloc[sx.index.searchsorted(tb, side="right") - 1]; r = u[5] if u[3] >= tb else (1 + u[5] + FEE) * u[9] / pn - 1 - FEE; return dict(a=a, r=r, d=max(u[3], tb), e=u[4], p=u[9] if u[3] >= tb else pn)
    for t, w, i in ev:
        for o in sorted([o for o in S2 if o["x"].e <= t], key=lambda o: o["x"].e): cash += o["a"] * (1 + o["x"].r); S2.remove(o); out.append((o["x"].d, o["x"].e, o["a"], o["x"].r, 2, o["x"].s, o["x"].p))
        book = cash + sum(o["a"] for o in S2) + (sum(g["a"] for g in SX["legs"]) if SX else 0)
        if w == 3:
            x = R[i]
            if (mode == "지금" and SX) or len(S2) >= k or x.s in [o["x"].s for o in S2]: continue
            a = min(book / k, cash)
            if a >= .02 * book: cash -= a; S2.append(dict(x=x, a=a))
        elif w == 1:
            L = sorted(T1[i], key=lambda u: u[3]); A = .5 * book; tb = free(A if mode != "지금" else 9e9, t)
            if tb < L[0][4]: g = leg(L[0], A, tb); cash -= A; SX = dict(n=i, A=A, legs=[g])
        elif w == 2 and SX and SX["n"] == i:
            u = sorted(T1[i], key=lambda u: u[3])[1]; A = SX["A"]; tb = free(A, t) if mode in ("가", "지금") else t; A = min(A, cash)
            if A >= .02 * book and tb < u[4]: g = leg(u, A, tb); cash -= A; SX["legs"].append(g)
        elif w == 0 and SX and SX["n"] == i:
            for g in SX["legs"]: cash += g["a"] * (1 + g["r"]); out.append((g["d"], g["e"], g["a"], g["r"], 1, "SOXL", g["p"]))
            SX = None
    for o in S2: cash += o["a"] * (1 + o["x"].r); out.append((o["x"].d, o["x"].e, o["a"], o["x"].r, 2, o["x"].s, o["x"].p))
    T = pd.DataFrame(out, columns="d e a r st s p".split()); v = mtm(T, C); return cash, (v / v.cummax() - 1).min(), T
if __name__ == "__main__":
    D, Z, _ = full(); H = pd.read_pickle(f"{SP}/bb/panic.pkl"); T1, _, X2, C0, O0 = pd.read_pickle(f"{SP}/bb/alt3.pkl"); C, O_ = {"SOXL": C0["SOXL"]}, {}; t = cut(H, 100); B = once(H[(H.점수 >= t) & (H.cap >= 1e10)]); Y0 = B[B.d >= "2024-12-24"].reset_index(drop=True)
    for s in Y0.s.unique(): z, _ = clean(Z[s], D[s]); C[s] = pd.Series(z.c.values, z.index + pd.Timedelta("1h")); O_[s] = z.o
    e1, d1, _ = sim(T1, Y0.iloc[:0], C, O_, "지금"); print(f"전략 1만 {e1 - 1:+.0%} 낙폭 {d1:.0%}"); g = np.random.default_rng(12)
    for m in ("지금", "가", "다"):
        R = []
        for q in range(25):
            Y = Y0.assign(z=g.random(len(Y0))).sort_values(["d", "z"]).reset_index(drop=True); e, dd_, T = sim(T1, Y, C, O_, m); o = T[T.st == 2]; hd = ((o.e - o.d).dt.total_seconds() / 86400).mean(); top = o.nlargest(3, "r"); R.append((e - 1, dd_, len(o), o.r.mean(), (o.r > 0).mean(), hd, (e / np.prod([(1 + a * r / 1) for a, r in []] or [1]) - 1), (T.st == 1).sum()))
            if q == 0: T0 = T
        m_ = np.median(np.array(R), 0); print(f"{m}: {m_[0]:+.0%} 낙폭 {m_[1]:.0%} 하위10% {np.quantile([r[0] for r in R], .1):+.0%} | 전략 2 {m_[2]:.0f}번 한 번 {m_[3]:+.2%} 승 {m_[4]:.0%} 보유 {m_[5]:.1f}일 하루당 {m_[3] / m_[5]:+.2%} | 속슬 다리 {m_[7]:.0f}개 | 월 {(43 + m_[2]) / 24:.1f}번")
        o = T0[T0.st == 2]; w = o.nlargest(3, "r").index; Tx = T0.drop(w); print(f"   한 예: 좋은 3번({', '.join(f'{a} {b:+.0%}' for a, b in zip(o.loc[w].s, o.loc[w].r))}) 빼고 다시 계산하면 대략 {np.prod(1 + 0 * Tx.r) * 0 + (sim(T1, Y0[~Y0.set_index(['s', 'd']).index.isin(list(zip(o.loc[w].s, o.loc[w].d)))].reset_index(drop=True), C, O_, m)[0]) - 1:+.0%}")
