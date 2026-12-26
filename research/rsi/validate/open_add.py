"""2차를 매도 전까지 열어둘 때(음봉, RSI와 가격이 1차보다 낮음, 한 번만) vs 바로 다음 봉만(지금 봇). RSI 26 이하를 붙인 경우도. 비중 기준 복리, 신호 20번 뒤 확률은 안 본 자료(속슬 2024·KORU·TECL·TQQQ)에서 next_year_pct.py와 같은 방법."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early_tp import *
s = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "next_year_pct.py")).read(); rng = np.random.default_rng(3); exec(s[s.index("def sim("):s.index("S = CD.day")])
M = L[1:] + [(k, p) for k, p in X(4).map(one, ["FAS", "TNA", "UPRO", "SPXL", "LABU", "YINN", "NVDL", "TSLL"]) if p is not None]; B = None
for n, mx, ad in (("바로 다음 봉, 26 이하(지금 봇)", 1, 26), ("열어둠, 1차보다 낮으면", 999, 30), ("열어둠, 26 이하", 999, 26)):
    G = {k: g3(p, 40, None, mx, ad) for k, p in M}; A = pd.concat(G.values()); m = {k: g.r.mean() for k, g in G.items()}; B = B or m; z = g3(L[0][1], 40, None, mx, ad); y = {int(k): f"{np.prod(1 + v) - 1:+.0%}" for k, v in z.r.groupby(z.d.dt.year)}; q = z[z.why == "손절"].r; u = A[A.why == "손절"].r
    print(f"{n}\n   속슬 2년 {y} 2000만→{2000 * np.prod(1 + z.r):,.0f}만 2차 {int(z['add'].sum())}/{len(z)} 손절 {len(q)}번 평균 {q.mean():+.1%} 낙폭 {dd(z.r):.0%} | 안 본 12개 평균 {A.r.mean():+.2%} 나은 {sum(m[k] > B[k] for k in m)}/12 손절 평균 {u.mean():+.1%} 최악 {A.r.min():+.0%} | 속슬 2024 {G['속슬 2024'].r.mean():+.2%}"); g4_ = [G[k].r.values for k, _ in L[1:]]; print("   안 본 4개", sim(g4_, 20))
