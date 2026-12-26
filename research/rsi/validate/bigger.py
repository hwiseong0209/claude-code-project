"""12/26 사용자: 한 번 평균이 너무 적다. 늘리는 방법 두 가지. 결과 보기 전 기준: 판정은 안 본 12개. 합격 = 평균이 지금 이상, 12개 중 8개 이상 같은 방향, 옆 숫자도 같은 방향, 최악 5% 거래가 지금의 1.3배 안. 속슬 2년은 확인용.
(1) 매도 RSI를 40 → 45/50/55/60으로 늦춤(수익 조건·손절 그대로) (2) 1차에 전액(추매 없음), 손절 -20% 그대로."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early_tp import *; from core import go
def run(p, sell=40, full=False):
    T = go(p, sell=sell, add=0 if full else 26); return pd.DataFrame({"d": [p.e[x[0]] for x in T], "r": [(x[6] / x[4] - 1 - FEE) if full else x[7] for x in T], "why": [x[3] for x in T], "day": [(p.e[x[8]] - p.e[x[0]]).total_seconds() / 86400 for x in T]})
if __name__ == "__main__":
    M = L[1:] + [(s, p) for s, p in X(4).map(one, ["FAS", "TNA", "UPRO", "SPXL", "LABU", "YINN", "NVDL", "TSLL"]) if p is not None]; B = {n: run(p) for n, p in M}; print("안 본 자료", len(M))
    for n, k in (("지금 40", {}), ("매도 45", dict(sell=45)), ("매도 50", dict(sell=50)), ("매도 55", dict(sell=55)), ("매도 60", dict(sell=60)), ("1차 전액 40", dict(full=True)), ("1차 전액 50", dict(full=True, sell=50))):
        G = {m: run(p, **k) for m, p in M}; A = pd.concat(G.values()); up = sum(G[m].r.mean() > B[m].r.mean() for m in G); z = run(L[0][1], **k); f = lambda q: f"{len(q)}번 승 {(q.r > 0).mean():.0%} 평균 {q.r.mean():+.2%} 나쁜 5% {q.r.quantile(.05):+.1%} 최악 {q.r.min():+.0%} 손절 {(q.why == '손절').sum()} 보유 {q.day.mean():.1f}일"
        print(f"{n:9s} 안 본 {f(A)} 나은 상품 {up}/12 || 속슬 2년 {f(z)} 전액 {np.prod(1 + z.r) - 1:+.0%} 낙폭 {dd(z.r):.0%} | 속슬 2024 {G['속슬 2024'].r.mean():+.2%}")
