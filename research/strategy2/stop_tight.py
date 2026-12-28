"""12/28 사용자 질문: 손절선을 좁히면 최대 낙폭이 줄지 않나. 속슬(전략 1)과 추린 볼린저(3종목, 하락쏠림 0.59) 손절을 -5~-25%·없음으로 바꿔 한 통장으로 돌림. 2024-12-24~2026-12-24, 비용 0.2%, 평가손실까지 넣은 낙폭.
결과 보기 전 정함: 좁힌 손절이 낫다고 하려면 (1) 낙폭이 -20% 손절보다 3%p 이상 얕고 (2) 수익이 지금의 80% 이상 남고 (3) 안 본 종목(속슬 2024와 다른 3배 상품)에서 한 번 평균이 지금보다 낮지 않아야 함.
결과: 좁힌 손절은 모두 불합격. 둘 다 -20% +1,177%/-35%, -15% +901%/-28%, -10% +516%/-32%, -7% +100%/-28%, -5% +128%/-18%. 안 본 12개 한 번 평균은 -20% +1.02%, -15% +0.86%, -10% +0.55%, -7% +0.29%, -5% +0.15%. 낙폭도 안 본 12개에서는 -15%가 -20%와 같음(-34%). 속슬 손절 없음은 +43%/-80%."""
import sys, types; sys.dont_write_bytecode = True; B = "/home/user/claude-code-project/research/"; sys.path[:0] = [B + "strategy3", B + "strategy2", B + "rsi/validate"]
def patch(n):
    f = f"{B}rsi/validate/{n}.py"; s = open(f).read(); assert "p1 * .8" in s; m = types.ModuleType(n); m.__file__ = f; m.SL = .8; sys.modules[n] = m; exec(compile(s.replace("p1 * .8", "p1 * SL"), f, "exec"), m.__dict__); m.SL = .8; return m
ET, AU = patch("early_tp"), patch("add_under30")
def sl(x): ET.SL = AU.SL = 1 - x
if __name__ == "__main__" and sys.argv[2] == "other":
    from concurrent.futures import ThreadPoolExecutor as TP; import numpy as np, pandas as pd; M = AU.L[1:] + [(k, p) for k, p in TP(4).map(ET.one, ["FAS", "TNA", "UPRO", "SPXL", "LABU", "YINN", "NVDL", "TSLL"]) if p is not None]; cd = AU.V[0][1]; b = None
    for x in (.2, .25, .15, .1, .07, .05, .99): sl(x); G = {k: AU.run(p, cd) for k, p in M}; A = pd.concat(G.values()); m = {k: g.r.mean() for k, g in G.items()}; b = b or m; s = A.why == "손절"; print(f"안 본 {len(M)}개, 손절 -{x:.0%}: {len(A)}번 승 {(A.r > 0).mean():.0%} 평균 {A.r.mean():+.2%} 손절 {s.sum()}번({s.mean():.0%}, 평균 {A.r[s].mean():+.1%}) 지금보다 나은 종목 {sum(m[k] > b[k] for k in m)}/{len(m)} | 종목별 낙폭 중간 {np.median([ET.dd(g.r) for g in G.values()]):.0%}")
elif __name__ == "__main__":
    from boll_vol2 import *; from alt3k import altk, repk; from duo import s1; D, Z, _ = full(); T1_, V, X2, C, O_ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); sx = C["SOXL"]; S1, S2 = {}, {}
    for x in (.2, .25, .15, .1, .07, .05, .99):
        sl(x); d = {}
        for u in s1(): d.setdefault(u[8], []).append((*u, sx[:u[3]].iloc[-1]))
        S1[x] = d
    with Pool(4) as p:
        for x in (.2, .15, .1, .07, .05, .99): Y = table(Z, D, p, cap=5, st=x if x < .9 else 0).drop(columns="path"); Y = Y[Y.d >= "2024-12-24"]; Y = Y.merge(pd.concat(p.map(ds, [(s, Z[s], list(q.d)) for s, q in Y.groupby("s")], chunksize=8)), on=["s", "d"]); Y = Y[Y.v5 >= .59].sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True); S2[x] = Y
    for s in {s for Y in S2.values() for s in Y.s}:
        if s not in C: b4 = bars(Z[s]); C[s] = pd.Series(b4.c.values, b4.index + pd.Timedelta("4h")); O_[s] = b4.o
    for x in S2: S2[x] = S2[x].assign(st=2, p=[C[s].iloc[max(C[s].index.searchsorted(d, side="right") - 1, 0)] for s, d in zip(S2[x].s, S2[x].d)])
    nm = lambda x: "없음" if x > .9 else f"-{x:.0%}"; none = S2[.2].iloc[:0]; q = lambda v: f"손절 {sum(u[0][5] < -x * .97 for u in v.values())}번"
    for x in S1: v = S1[x]; print(f"[속슬만] 거래 {len(v)} 손절로 끝난 것 {sum(min(u[5] for u in w) < 0 for w in v.values())}번", end=" "); repk(f"손절 {nm(x)}", *altk(v, none, "dv", C, O_, 3), C)
    for x in S2: y = S2[x]; print(f"[볼린저 손절만 바꿈, 속슬 -20%] 신호 {len(y)}번 {y.r.mean():+.2%} 승 {(y.r > 0).mean():.0%} 손절 {(y.why == '손절').mean():.0%}", end=" "); repk(f"손절 {nm(x)}", *altk(S1[.2], y, "dv", C, O_, 3), C)
    for x in (.15, .1, .07, .05): repk(f"[둘 다] 손절 {nm(x)}", *altk(S1[x], S2[x], "dv", C, O_, 3), C)
