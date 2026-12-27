"""12/27 사용자 생각: 2차 때 RSI가 1차보다 높아도 30 이하면 삼(가격은 1차보다 낮고 음봉, 매도·손절 전까지, 한 번만). 주 후보 = A. 참고: B 양봉도, C 가격 조건도 뺌, D 이웃 숫자 28·32·35, E RSI 안 봄.
기준(결과 보기 전): 본 자료(속슬 2년) 앞해·뒷해 한 번 평균이 둘 다 지금 이상, 안 본 12개 합친 평균이 지금 이상이고 7개 이상이 같거나 나음, 최악·손절 횟수가 나빠지지 않음, 이웃 28·32도 같은 방향이면 바꿀 만함. 달라진 거래가 20번 미만이면 '차이를 알 수 없음'.
결과(A): 속슬 2년 +5.36% → +5.86%(달라진 거래 4번뿐, 모두 매도로 끝남), 앞해·뒷해 모두 지금 이상. 안 본 12개 +1.02% → +1.05%, 8개 낫거나 같음, 달라진 52번 차이 평균 +0.32%(t 0.4), 속슬 2024는 -0.18%.
미달: 안 본 자료 손절 54 → 56(UPRO·SPXL 2025-02-21), 이웃 28은 반대 방향. RSI를 아예 안 봐도 결과가 거의 같음 → 해롭지 않지만 더 낫다고 확인되지 않음."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early_tp import *
def run(p, cond):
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
                if not p2 and cond(r[j], r[i], c[j], o[j], p1): p2 = c[j]; at = j; av = 2 / (1 / p1 + 1 / p2)
        T.append((p.e[i], .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0), why, at, p2, p1)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d r why at p2 p1".split())
U = lambda lim: lambda r, r1, c, o, p1: r <= lim and c < p1 and c < o
V = [("지금(1차 RSI보다 낮음)", lambda r, r1, c, o, p1: r < r1 and c < p1 and c < o), ("A RSI 30 이하", U(30)), ("B A+양봉도", lambda r, r1, c, o, p1: r <= 30 and c < p1), ("C A에서 가격 조건 뺌", lambda r, r1, c, o, p1: r <= 30 and c < o), ("D 28 이하", U(28)), ("D 32 이하", U(32)), ("D 35 이하", U(35)), ("E RSI 안 봄", U(101))]
if __name__ == "__main__":
    M = L[1:] + [(k, p) for k, p in X(4).map(one, ["FAS", "TNA", "UPRO", "SPXL", "LABU", "YINN", "NVDL", "TSLL"]) if p is not None]; p0 = L[0][1]; cut = "2025-12-24"; Q = {}
    f = lambda t: f"{len(t)}번 승 {(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} 최악 {t.r.min():+.1%} 손절 {(t.why == '손절').sum()}(평균 {t.r[t.why == '손절'].mean():+.1%}) 2차 {(t['at'] >= 0).sum()}"
    def dif(a, b): A, B = a.set_index("d"), b.set_index("d"); return [(str(d)[2:13], A.r[d], B.r[d], f"2차 {B.p2[d] / B.p1[d] - 1:+.1%}", f"지금 {f'{A.p2[d] / A.p1[d] - 1:+.1%}' if A.p2[d] else '안 삼'}", B.why[d]) for d in B.index if d in A.index and A["at"][d] != B["at"][d]]
    for n, cd in V:
        t = run(p0, cd); G = {k: run(p, cd) for k, p in M}; Q[n] = t, G; a, GA = Q[V[0][0]]; d = {k: G[k].r.mean() - GA[k].r.mean() for k in G}; z = [x for k in G for x in dif(GA[k], G[k])]
        print(f"## {n}\n  속슬 2년 {f(t)} | 앞해 {t.r[t.d < cut].mean():+.2%} 뒷해 {t.r[t.d >= cut].mean():+.2%} | 전액 {np.prod(1 + t.r) - 1:+.0%} 낙폭 {dd(t.r):.0%} 달라짐 {len(dif(a, t))}\n  안 본 12개 {f(pd.concat(G.values()))} | 낫거나 같음 {sum(v > -1e-9 for v in d.values())} 달라짐 {len(z)} (나아짐 {sum(x[2] > x[1] for x in z)})")
        if n[0] == "A": D = dif(a, t); E = z; dd_ = d
    print("A 속슬 달라진 거래", [(x[0], f"{x[1]:+.1%}→{x[2]:+.1%}", *x[3:]) for x in D]); print("A 종목별", {k: f"{v:+.2%}" for k, v in dd_.items()}); e = np.array([x[2] - x[1] for x in E]); print("A 안 본 자료 달라진 거래: 차이 평균", f"{e.mean():+.2%} t {e.mean() / e.std(ddof=1) * len(e) ** .5:.1f}", "지금은 2차 없던 것", sum(x[4] == "지금 안 삼" for x in E), "그중 손절", sum(x[4] == "지금 안 삼" and x[5] == "손절" for x in E))
