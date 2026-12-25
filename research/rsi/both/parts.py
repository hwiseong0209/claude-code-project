"""규칙을 부분별로: 본 자료(속슬 2년 1분봉) vs 안 본 자료(속슬 2024, KORU·TQQQ·TECL 2.9년 시간봉). 판정(결과 보기 전): 안 본 자료에서도 효과 방향이 같고 절반 이상 남으면 '진짜', 0 근처거나 반대면 '끼워맞춤 의심'."""
import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rescue import prep; from both import FEE
def go(p, ent=None, sell=40, prof=True, st=.2, add=26, buy=30):
    """1차·추매 다리를 따로 기록. ent = 직접 고른 매수 봉"""
    b, r, K, zt, zc = p; c, o, h = b.c.values, b.o.values, b.trd.values; n = len(b); T = []; i = 30; armed = True; q0 = 0
    while i < n - 1:
        if ent is not None:
            if q0 >= len(ent): break
            i = ent[q0]; q0 += 1
        else:
            if r[i] > buy: armed = True
            if not (armed and h[i] and r[i] <= buy): i += 1; continue
        P = [c[i]]; x = c[-1]; why = "보유"; j = i; seen = False
        while j + 1 < n:
            j += 1; q = zc[K[j - 1]:K[j]]; w = np.where(q <= P[0] * (1 - st))[0]
            if len(w): x = q[w[0]]; why = "손절"; break
            if h[j]:
                if r[j] >= sell and (not prof or c[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0): x = c[j]; why = "매도"; break
                if add and not seen and c[j] < o[j] and r[j] <= add and r[j] < r[i] and c[j] < P[0]: P.append(c[j])
                seen = True
        T.append((b.index[i], x / P[0] - 1 - FEE, x / P[1] - 1 - FEE if len(P) == 2 else np.nan, why)); armed = why != "손절"; i = j + 1
    return pd.DataFrame(T, columns="d r1 r2 why".split())
def job(a):
    nm, z, lo = a; p = prep(z); b = p[0]; h = np.where(b.trd.values)[0]; cut = lambda t: t if lo is None else t[t.d < lo]; w = h[(h > 30) & (h < len(b) - 40)]; w = w if lo is None else w[b.index[w] < pd.Timestamp(lo)]; w = w[::3]
    X = {"A": cut(go(p)), "무작위": go(p, w), "45무조건": cut(go(p, sell=45, prof=False)), "45수익": cut(go(p, sell=45)), "40무조건": cut(go(p, prof=False)), "손절없음": cut(go(p, st=.99)), "RSI25": cut(go(p, buy=25)), "RSI35": cut(go(p, buy=35)), "RSI40": cut(go(p, buy=40))}; return nm, X
if __name__ == "__main__":
    D = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); Z = dict(D); from others import dl
    Z["KORU"] = dl("KORU")[1]; L = [("본 것: 속슬 2년", pd.read_pickle(f"{SP}/x/J.pkl"), None), ("속슬 2024", D["SOXL"], "2024-12-20"), ("KORU", Z["KORU"], None), ("TQQQ", D["TQQQ"], None), ("TECL", D["TECL"], None)]
    with Pool(4) as q: O = dict(q.map(job, L, chunksize=1))
    U = {k: pd.concat([O[n][k] for n in O if not n.startswith("본")]) for k in O["TQQQ"]}; O["안 본 것 합"] = U
    f = lambda v: f"{len(v)}번 승{(v > 0).mean():.0%} {v.mean():+.2%} 최악{v.min():+.0%}"
    for n, X in O.items():
        print("##", n); print("  매수 RSI30", f(X["A"].r1), "| 아무 때", f(X["무작위"].r1), "| 차이", f"{X['A'].r1.mean() - X['무작위'].r1.mean():+.2%}"); print("  매수 문턱", {k: f"{len(X[k])}번 {X[k].r1.mean():+.2%}" for k in ("RSI25", "A", "RSI35", "RSI40")}); print("  매도 40+수익", f(X["A"].r1), "| 45+수익", f(X["45수익"].r1), "| 45 무조건", f(X["45무조건"].r1), "| 40 무조건", f(X["40무조건"].r1)); a = X["A"].r2.dropna(); print("  추매 다리", f(a) if len(a) else "없음", "| 같은 거래 1차", f"{X['A'].r1[X['A'].r2.notna()].mean():+.2%}"); print("  손절 없음", f(X["손절없음"].r1))
    a, g = U["A"], np.random.default_rng(1); w = a.groupby(a.d.dt.to_period("W")).r1.mean(); print("안 본 것 A 주별 t", round(w.mean() / w.std() * len(w) ** .5, 1), len(w), "아무 때 평균과의 차이 t", round((w - U["무작위"].r1.mean()).mean() / w.std() * len(w) ** .5, 1))
