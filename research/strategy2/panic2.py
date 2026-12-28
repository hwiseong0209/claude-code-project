"""panic.py에 이어(12/28). (1) 며칠에 몰린 결과인지: 신호가 나온 주 수, 주로 묶은 t, 제일 좋은 주·좋은 5번을 뺀 값, 횟수 이웃(50·75·150·200번) (2) 속슬과 겹치는 정도 (3) 겹칠 때 돈 나누기 세 가지: 가 = 지금(속슬 신호가 오면 팔고 갈아탐), 나 = 안 팔고 끝까지 들고 가며 속슬은 남은 현금으로, 다 = 돈을 처음부터 반씩 따로.
합격(결과 보기 전): (1) 10주 이상, 주 t 2 이상, 제일 좋은 주를 빼도 +3% 이상, 이웃 넷 모두 +3% 이상 (3) 무작위 중간값이 지금 쓰는 조합(옛 규칙+갈아타기, +873%/-36%)보다 수익÷낙폭이 높고 수익도 전략 1만(+618%)보다 높음.
결과: (1) 합격: 30주, 주 t 2.9, 제일 좋은 주 빼면 +4.82%, 이웃 +4.4~7.3%. (2) 85%가 속슬 거래와 겹침(겹친 것 +5.33%, 안 겹친 것 15번 +5.99%). (3) 불합격: 갈아타기 +691%/-37%, 남은 현금 +220%/-37%, 반씩 +336%/-24%. 신호를 150·200·300번으로 늘려도 통장 +584·+623·+518%로 나빠짐(속슬로 갈아타느라 물린 채 팔기 때문)."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from panic import *; from alt3 import mtm
def keep(T1, X, C, k=3):
    ev = sorted([(u[3], 0, 0., ("SOXL", u[3], u[4], u[5], u[9], .5, 1)) for v in T1.values() for u in v] + [(x.d, 1, x.z, (x.s, x.d, x.e, x.r, x.p, 1 / k, 2)) for x in X.itertuples()], key=lambda q: q[:3]); cash = 1.; H = []; out = []
    def flush(t):
        nonlocal cash
        for o in sorted([o for o in H if o[2] <= t], key=lambda o: o[2]): cash += o[6] * (1 + o[3]); H.remove(o); out.append((o[1], o[2], o[6], o[3], o[5], o[0], o[4]))
    for d, w, _, (s, a, e, r, p, sh, st) in ev:
        flush(d); eq = cash + sum(o[6] for o in H); m = min(eq * sh, cash)
        if m <= eq * .02 or (st == 2 and (s in [o[0] for o in H] or sum(o[5] == 2 for o in H) >= k)): continue
        cash -= m; H.append((s, a, e, r, p, st, m))
    flush(pd.Timestamp("2100")); return pd.DataFrame(out, columns="d e a r st s p".split()), cash
dd = lambda v: (v / v.cummax() - 1).min()
if __name__ == "__main__":
    D, Z, _ = full(); H = pd.read_pickle(f"{SP}/bb/panic.pkl"); V = H[H.cap >= 1e10]; g = np.random.default_rng(9)
    for n in (50, 75, 100, 150, 200):
        t = cut(H, n); B = once(H[(H.점수 >= t) & (H.cap >= 1e10)]); wk = B.d.dt.to_period("W"); w = B.groupby(wk).r.mean(); top = B.groupby(wk).r.sum().idxmax(); print(f"(1) {n}번 경계 {t:.3f}: {f(B)} | {len(w)}주 주 평균 {w.mean():+.2%} t {w.mean() / w.std() * len(w) ** .5:.1f} | 제일 좋은 주({top.start_time:%y-%m-%d}, {int((wk == top).sum())}번) 빼면 {f(B[wk != top])} 좋은 5번 빼면 {np.sort(B.r)[:-5].mean():+.2%}")
        if n == 100: G = B
    print("   석 달마다", {str(q): f"{x.mean():+.1%}({len(x)})" for q, x in G.groupby(G.d.dt.to_period("Q")).r})
    T1, _, X2, C0, O0 = pd.read_pickle(f"{SP}/bb/alt3.pkl"); W = [(min(u[3] for u in v), max(u[4] for u in v)) for v in T1.values()]; o = np.array([any(a <= e and b >= d for a, b in W) for d, e in zip(G.d, G.e)]); m = (G.d >= "2024-12-24").values; print(f"(2) 속슬 거래와 겹침 {o[m].mean():.0%}: 겹친 것 {f(G[m & o])} 안 겹친 것 {f(G[m & ~o])}")
    X = pd.read_pickle(f"{SP}/bb/tf.pkl"); old = X[(X.tf == "4시간") & (X.K == 2.5) & (X.cap >= 1e10) & (X.v5 >= .59)]; C, O_ = {"SOXL": C0["SOXL"]}, {}
    for s in {*G.s, *old.s}: z, _ = clean(Z[s], D[s]); C[s] = pd.Series(z.c.values, z.index + pd.Timedelta("1h")); O_[s] = z.o
    T0, e0 = altk(T1, G.iloc[:0].assign(st=2), "dv", C, O_); v0 = mtm(T0, C); print(f"(3) 전략 1만 {e0 - 1:+.0%} 낙폭 {dd(v0):.0%}")
    for nm, Q in (("옛 규칙", old), ("공포 점수", G)):
        y = Q[Q.d >= "2024-12-24"].sort_values("d").assign(st=2).reset_index(drop=True); R = {"가 갈아타기": [], "나 안 팔고 남은 현금": [], "다 반씩 따로": []}
        for _ in range(15):
            x = y.assign(z=g.random(len(y))); a, ea = altk(T1, x, "z", C, O_, 3); b, eb = keep(T1, x, C); c, ec = altk(T1, x, "z", C, O_, 3, False); vc = (mtm(c, C) + v0) / 2; n2 = lambda q: q[q.st == 2]
            R["가 갈아타기"].append((ea, dd(mtm(a, C)), len(n2(a)), n2(a).r.mean())); R["나 안 팔고 남은 현금"].append((eb, dd(mtm(b, C)), len(n2(b)), n2(b).r.mean())); R["다 반씩 따로"].append(((ec + e0) / 2, dd(vc), len(c), c.r.mean()))
        for k, v in R.items(): v = np.median(np.array(v), 0); print(f"   {nm} {k}: {v[0] - 1:+.0%} 낙폭 {v[1]:.0%} 수익÷낙폭 {(v[0] - 1) / -v[1]:.1f} | 전략 2 거래 {v[2]:.0f}번 한 번 {v[3]:+.2%} | 월 {(43 + v[2]) / 24:.1f}번")
        c, ec = altk(T1, y.assign(z=0.), "z", C, O_, 3, False); print(f"   {nm} 전략 2만 단독: {ec - 1:+.0%} 낙폭 {dd(mtm(c, C)):.0%} {len(c)}번")
