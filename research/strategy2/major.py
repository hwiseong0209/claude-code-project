"""12/28 사용자: "이상한 종목하지말고 메이저만". 볼린저(2.5표준편차, 20봉 평균·5일에 매도, 손절 -20%)를 그때 시가총액이 큰 회사에만.
결과 보기 전에 정함: 주 후보 = 시총 500억 달러 이상, 하루 움직임 3% 이상(큰 회사는 덜 움직여 4%면 신호가 거의 없음). 거래량 거름(하락쏠림 0.59)을 넣은 것과 뺀 것 둘 다. 이웃 = 200억·1000억 달러, 움직임 4%.
합격: 한 번 평균 +1.5% 이상, 승률 55% 이상, 2024·2025·2026 모두 플러스, 종목 절반 A·B 모두 +1% 이상, 주 t 2 이상. 통장(속슬과 번갈아, 3종목)에서 무작위로 골라도 중간값이 전략 1만(+618%)보다 낫고 3분의 2 이상이 나으며 낙폭 -40%보다 얕음.
결과: 불합격. 500억 달러↑ 297번 +1.06%(주 t 1.0), 거름 77번 +1.53%(t 0.5, B +0.9%). 통장 +639%/-45%, 거름 +593%/-40%로 전략 1만(+618%/-36%)보다 나을 게 없음. 1000억 달러↑도 같음. 볼린저가 번 곳은 100억 달러 아래(+3.3%)와 200~500억 달러(거름 36번 +9.1%). 200억 달러↑·움직임 4%·거름은 통장 +755%/-36% 월 3.3번(이웃으로 본 것이라 고른 값일 수 있음)."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; from boll_vol2 import *; from alt3k import altk, repk
if __name__ == "__main__":
    T, P = pd.read_pickle(f"{SP}/bb/cap.pkl"); D, Z, _ = full(); A = set(sorted(Z)[::2]); T1, V, X2, C, O_ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); base = altk(T1, X2.iloc[:0], "dv", C, O_)[1]; g = np.random.default_rng(5)
    for s in set(T[.03].s):
        if s not in C: b4 = bars(Z[s]); C[s] = pd.Series(b4.c.values, b4.index + pd.Timedelta("4h")); O_[s] = b4.o
    def show(n, x, acct=True):
        if len(x) < 5: print(f"## {n}: 신호 {len(x)}번뿐"); return
        a = x.s.isin(A); print(f"## {n}: {desc(x)}\n     해마다", {int(y): f"{v.mean():+.1%}({len(v)})" for y, v in x.groupby(x.d.dt.year).r}, f"A {x.r[a].mean():+.2%} B {x.r[~a].mean():+.2%} 월 {len(x) / 35:.1f}번")
        if not acct: return
        y = x[x.d >= "2024-12-24"].sort_values(["d", "dv"], ascending=[True, False]).reset_index(drop=True); y = y.assign(st=2, p=[C[s].iloc[max(C[s].index.searchsorted(d, side="right") - 1, 0)] for s, d in zip(y.s, y.d)]); TT, e = altk(T1, y, "dv", C, O_, 3); repk("     통장", TT, e, C); w = np.array([altk(T1, y.assign(z=g.random(len(y))), "z", C, O_, 3)[1] for _ in range(15)]); print(f"     무작위 중간 {np.median(w) - 1:+.0%} 하위10% {np.quantile(w, .1) - 1:+.0%} 나음 {(w > base).mean():.0%}")
    for m in (.03, .04):
        x = T[m]; v = x.v5 >= .59
        for b in (50, 20, 100): k = x.cap >= b * 1e9; show(f"움직임 {m:.0%} 시총 {b * 10}억 달러↑", x[k], b == 50 or m == .03); show(f"움직임 {m:.0%} 시총 {b * 10}억 달러↑ + 거래량 거름", x[k & v], b == 50 or m == .03)
    x = T[.04]; v = x.v5 >= .59
    for n, k in (("100억 아래", x.cap < 1e10), ("100~200억", (x.cap >= 1e10) & (x.cap < 2e10)), ("200~500억", (x.cap >= 2e10) & (x.cap < 5e10)), ("500억↑", x.cap >= 5e10)): show(f"[어디서 벌었나, 움직임 4%] {n} 달러 전체", x[k], False); show(f"[어디서 벌었나, 움직임 4%] {n} 달러 거름", x[k & v], False)
    z = T[.03]; z = z[(z.cap >= 5e10)]; print("종목별 신호 수", z.s.value_counts().head(45).to_dict())
