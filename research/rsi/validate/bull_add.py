"""12/27 사용자 생각: 2차를 양봉에서도 사면(음봉 조건을 뺌. RSI와 가격이 1차보다 낮은 첫 봉이면 삼, 매도·손절 전까지, 한 번만).
기준(결과 보기 전): 본 자료(속슬 2년) 앞해·뒷해 한 번 평균이 둘 다 지금 이상이고, 안 본 12개 합친 평균이 지금 이상이며 12개 중 7개 이상이 같거나 낫고, 최악·손절 횟수가 나빠지지 않으면 바꿀 만함. 달라진 거래가 20번 미만이면 '차이를 알 수 없음'.
결과: 속슬 2년 43번 중 1번만 달라짐(평균 +5.36% → +5.40%), 안 본 12개는 +1.02% → +1.03%, 6개만 같거나 나음(기준 7개 미달), 달라진 거래 20번 미만 → 차이를 알 수 없음, 지금 규칙 유지.
이유: 값과 RSI가 1차보다 낮은 양봉은 앞 봉보다 뚝 떨어져 시작한 봉에서만 나옴(그 밖에는 앞의 음봉에서 이미 2차)."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early_tp import *
def run(p, bull):
    r, c, o, H, lo, K, zc, n = p.r, p.c, p.o, p.h, p.lo, p.K, p.zc, p.n; T = []; i = 30; armed = True
    while i < n - 1:
        if r[i] > 30: armed = True
        if not (armed and H[i] and r[i] <= 30): i += 1; continue
        p1 = c[i]; p2 = 0; av = p1; j = i; why = "보유"; x = c[-1]; at = -1
        while j + 1 < n:
            j += 1
            if lo[j] <= p1 * .8: q = zc[K[j - 1]:K[j]]; x = q[np.argmax(q <= p1 * .8)]; why = "손절"; break
            if H[j]:
                if r[j] >= 40 and c[j] / av - 1 - FEE > 0: x = c[j]; why = "매도"; break
                if not p2 and (bull or c[j] < o[j]) and r[j] < r[i] and c[j] < p1: p2 = c[j]; at = j; av = 2 / (1 / p1 + 1 / p2)
        T.append((p.e[i], .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0), why, at, p2, p1, at >= 0 and c[at] >= o[at])); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d r why at p2 p1 up".split())
if __name__ == "__main__":
    f = lambda t: f"{len(t)}번 승 {(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} 최악 {t.r.min():+.1%} 손절 {(t.why == '손절').sum()} 2차 {(t['at'] >= 0).sum()}(양봉 {int(t.up.sum())})"
    M = L[1:] + [(k, p) for k, p in X(4).map(one, ["FAS", "TNA", "UPRO", "SPXL", "LABU", "YINN", "NVDL", "TSLL"]) if p is not None]; p0 = L[0][1]; a, b = run(p0, False), run(p0, True); g = g3(p0, 40, None, 999, 30)
    print("검산: 지금 규칙이 g3와 같음", len(a) == len(g) and np.allclose(a.r, g.r)); cut = "2025-12-24"
    for n, t in (("지금(음봉만)", a), ("양봉도", b)): print(f"속슬 2년 {n}: {f(t)} | 앞해 {t.r[t.d < cut].mean():+.2%} 뒷해 {t.r[t.d >= cut].mean():+.2%} | 전액 {np.prod(1 + t.r) - 1:+.0%} 낙폭 {dd(t.r):.0%}")
    def dif(p, a, b):
        A, B = a.set_index("d"), b.set_index("d"); return [(str(d)[2:13], f"{A.r[d]:+.1%}→{B.r[d]:+.1%}", f"{B.p2[d] / B.p1[d] - 1:+.1%}에 2차, 지금 규칙 {f'{A.p2[d] / A.p1[d] - 1:+.1%}' if A.p2[d] else '안 삼'}") for d in B.index if d in A.index and (A["at"][d] != B["at"][d])]
    D0 = dif(p0, a, b); print("속슬 2년 달라진 거래", len(D0), D0); GA, GB = {k: run(p, False) for k, p in M}, {k: run(p, True) for k, p in M}; z = [x for k, p in M for x in dif(p, GA[k], GB[k])]
    print("안 본 12개 지금", f(pd.concat(GA.values()))); print("안 본 12개 양봉도", f(pd.concat(GB.values()))); d = {k: GB[k].r.mean() - GA[k].r.mean() for k in GA}
    print("종목별 차이", {k: f"{v:+.2%}" for k, v in d.items()}, "나음", sum(v > 1e-9 for v in d.values()), "같음", sum(abs(v) <= 1e-9 for v in d.values()), "나쁨", sum(v < -1e-9 for v in d.values())); print("달라진 거래", len(z), z[:14])
    s = [y for p in [p0] + [p for _, p in M] for y in (lambda t: [(p.o[i] / p.c[i - 1] - 1) for i in t["at"][t.up]])(run(p, True))]; print("양봉 2차가 나온 봉의 시가가 앞 봉 종가보다", f"평균 {np.mean(s):+.1%}, 낮게 시작 {np.mean(np.array(s) < 0):.0%}" if s else "없음")
