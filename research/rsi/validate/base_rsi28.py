"""12/27 사용자 생각: 속스(SOXX) 4시간봉 RSI 28 이하면 속슬 1차 매수. 2차·매도(속스 RSI 40 이상 + 수익)·손절(속슬 1차가 -20%)은 master_v2 그대로. 야후 60분봉(2024-01~2026-12, 밤 제외).
기준(결과 보기 전): 지금 규칙(속슬 RSI 30)보다 두 구간(2024 / 2025~26) 한 번 평균이 둘 다 높고, 전체 번 돈(거래마다 수익 합)이 줄지 않고, 이웃 27·29도 같은 방향, 다른 짝 4개 중 3개 이상도 같은 방향이면 바꿀 만함.
결과: 불합격. 한 번 평균 +3.28%(69번) → +2.08%(53번), 두 구간 모두 낮음, 이웃 25~32 전부 지금보다 낮음, 다른 짝은 4개 중 1개(TNA-IWM)만 나음. 낙폭은 -43% → -35%로 작아짐."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from add_under30 import *
def run2(p, r, buy):
    c, o, H, lo, K, zc, n = p.c, p.o, p.h, p.lo, p.K, p.zc, p.n; T = []; i = 30; armed = True
    while i < n - 1:
        if r[i] > buy: armed = True
        if not (armed and H[i] and r[i] <= buy): i += 1; continue
        p1 = c[i]; p2 = 0; av = p1; j = i; why = "보유"; x = c[-1]
        while j + 1 < n:
            j += 1
            if lo[j] <= p1 * .8: q = zc[K[j - 1]:K[j]]; x = q[np.argmax(q <= p1 * .8)]; why = "손절"; break
            if H[j]:
                if r[j] >= 40 and c[j] / av - 1 - FEE > 0: x = c[j]; why = "매도"; break
                if not p2 and r[j] < r[i] and c[j] < p1 and c[j] < o[j]: p2 = c[j]; av = 2 / (1 / p1 + 1 / p2)
        T.append((p.e[i], .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0), why, bool(p2))); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d r why add".split())
if __name__ == "__main__":
    Z = {k: P(D[k]) for k in ("SOXL", "SOXX", "TQQQ", "QQQ", "TECL", "XLK", "IWM", "SPY")}; Z |= {k: p for k, p in X(2).map(one, ["TNA", "UPRO"]) if p is not None}; cut = "2025-01-01"
    def f(t): return f"{len(t):3d}번 승 {(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} (2024 {t.r[t.d < cut].mean():+.2%} {(t.d < cut).sum()}번 / 25~26 {t.r[t.d >= cut].mean():+.2%} {(t.d >= cut).sum()}번) 손절 {(t.why == '손절').sum()} 2차 {int(t['add'].sum())} 합 {t.r.sum():+.0%} 전액 {np.prod(1 + t.r) - 1:+.0%} 낙폭 {dd(t.r):.0%}"
    for a, b in (("SOXL", "SOXX"), ("TQQQ", "QQQ"), ("TECL", "XLK"), ("TNA", "IWM"), ("UPRO", "SPY")):
        p, q = Z[a], Z[b]; s = pd.Series(q.r, index=q.e).reindex(p.e).ffill().values; s = np.where(np.isfinite(s), s, 50.); r = np.where(np.isfinite(p.r), p.r, 50.); chk = run(p, V[0][1]); now = run2(p, r, 30)
        print(f"## {a} 검산 {len(chk) == len(now) and np.allclose(chk.r, now.r)}\n  지금 {a} RSI 30 {f(now)}"); [print(f"  {b} RSI {k} {f(run2(p, s, k))}") for k in ((25, 26, 27, 28, 29, 30, 32) if a == "SOXL" else (27, 28, 29))]; print(f"  참고 {a} RSI 28 {f(run2(p, r, 28))}")
        if a == "SOXL": A = now; B = run2(p, s, 28); m = [x for x in A.d if x >= pd.Timestamp("2024-12-24")]; print("  손절 날짜 지금", [str(x)[2:10] for x in A.d[A.why == "손절"]], "| 속스 28", [str(x)[2:10] for x in B.d[B.why == "손절"]])
