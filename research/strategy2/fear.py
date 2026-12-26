"""전략 2 찾기 2차(12/26): 사용자 "후행지표는 돈을 못 번다". 지난 가격이 아니라 옵션 시장의 앞날 예상(VIX 기간구조)으로 산다. 숫자는 1.0(가까운 공포 > 먼 공포, 역전)과 0.9(평소 수준)로 고정.
기준은 trend6.py와 같음(결과 보기 전): (1) 2010~16, 17~23, 24~ 모두 한 번 평균 플러스 (2) 든 날 평균이 아무 날보다 높음(2개 이상 기간) (3) 다른 3배 12개 중 8개 이상 통과 (4) 전략 1과 반반이면 수익÷낙폭이 전략 1 혼자보다 좋음. 매매는 다음 날 시가, 손절 -20%, 수수료 0.2%."""
import sys; sys.path[:0] = ["/home/user/claude-code-project/research/strategy2", "/home/user/claude-code-project/research/rsi/validate"]; from trend6 import *; from mdd_mtm import path, L
O = "TQQQ TECL KORU FAS TNA UPRO LABU YINN NAIL DRN CURE ERX".split()
with X(6) as p: D = dict(p.map(day, ["SOXL", "%5EVIX", "%5EVIX3M", "%5EVIX9D"] + O))
V = lambda k: D[k].c; r3 = (V("%5EVIX") / V("%5EVIX3M")).dropna(); r9 = (V("%5EVIX9D") / V("%5EVIX")).dropna(); print("VIX/VIX3M", r3.index[0].date(), "~", r3.index[-1].date(), "1 이상인 날", f"{(r3 >= 1).mean():.0%}", "중간값", round(r3.median(), 2), "지금", round(r3.iloc[-1], 2), "| VIX9D", r9.index[0].date())
R = {"공포 역전 때 사기": (r3 >= 1, r3 < .9), "공포 역전이 풀릴 때 사기": ((r3 < 1) & (r3.shift(1) >= 1), r3 < .9), "단기 공포(9일)가 풀릴 때": ((r9 < 1) & (r9.shift(1) >= 1), r3 < .9)}
q = path(L[0][1], 999, 30).e; q.index = pd.DatetimeIndex([t.tz_localize(None) for t in q.index]); e1 = q.groupby(q.index.normalize()).last()["2024-12-24":]; r1 = e1.pct_change().fillna(0); S = D["SOXL"]; P = (("2010", "2016"), ("2017", "2023"), ("2024", "2026")); g3_ = lambda x, d: x.reindex(d.index).fillna(False).astype(bool)
for n, (b, s) in R.items():
    t, e, h = run(S, g3_(b, S), g3_(s, S), prof=True); dr = S.c.pct_change(); L1 = []; a1 = a2 = 0
    for a, z_ in P: v = t[(t.d >= a) & (t.d <= z_ + "-12-31")]; hd, al = dr[a:z_][h[a:z_]].mean(), dr[a:z_].mean(); a1 += v.r.mean() > 0; a2 += hd > al; z = e[a:z_]; L1.append(f"{a}~{z_[2:]}: {len(v)}번 승 {(v.r > 0).mean():.0%} 평균 {v.r.mean():+.1%} 손절 {(v.why == '손절').sum()} {v.n.mean():.0f}일 (든 날 {hd:+.2%} / 아무 날 {al:+.2%}) 총 {z.iloc[-1] / z.iloc[0] - 1:+.0%} 낙폭 {dd(z):.0%}")
    k = 0; av = []
    for x in O: d = D[x]; u, _, hh = run(d, g3_(b, d), g3_(s, d), prof=True); w = d.c.pct_change(); k += u.r.mean() > 0 and w[hh].mean() > w.mean(); av.append(round(u.r.mean() * 100, 1))
    r2 = e.pct_change().reindex(r1.index).fillna(0); w = (1 + .5 * r1 + .5 * r2).cumprod(); c1 = (e1.iloc[-1] / e1.iloc[0] - 1) / -dd(e1); cw = (w.iloc[-1] - 1) / -dd(w); ok = (bool(a1 == 3), bool(a2 >= 2), bool(k >= 8), bool(cw > c1)); print(f"\n### {n} → {'합격' if all(ok) else '불합격'} {ok}"); [print("  ", x) for x in L1]; print(f"   다른 12개 통과 {k}/12 평균 {np.mean(av):+.1f}% {dict(zip(O, av))}\n   전략 1과 반반 {w.iloc[-1] - 1:+.0%} 낙폭 {dd(w):.0%} 상관 {r1.corr(r2):.2f} | 최근 2년 {int((t.d >= '2024-12-24').sum())}번")
