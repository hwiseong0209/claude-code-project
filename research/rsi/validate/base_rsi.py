"""12/27 사용자 질문: RSI를 속슬이 아니라 속스(SOXX, 1배)로 보고 속슬을 사면? 규칙은 master_v2 그대로, RSI만 1배 상품 것. 야후 60분봉(2024-01~, 밤은 가격 그대로)으로 둘 다 같은 자료에서 비교.
기준(결과 보기 전): 속슬 두 구간(2024 / 2025~26) 한 번 평균이 둘 다 더 높고, 다른 짝(TQQQ-QQQ, TECL-XLK, TNA-IWM, UPRO-SPY) 4개 중 3개 이상도 높고 손절이 늘지 않으면 바꿀 만함.
결과: 속스 RSI가 속슬 두 구간 모두 나쁨(+3.28% → +2.23%), 다른 짝도 4개 중 3개 나쁨(TNA-IWM만 나음) → 속슬 RSI 유지."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from add_under30 import *
f = lambda t: f"{len(t)}번 승 {(t.r > 0).mean():.0%} 평균 {t.r.mean():+.2%} 손절 {(t.why == '손절').sum()} 2차 {(t['at'] >= 0).sum()}"
if __name__ == "__main__":
    Z = {k: P(D[k]) for k in ("SOXL", "SOXX", "TQQQ", "QQQ", "TECL", "XLK", "IWM", "SPY")}; Z |= {k: p for k, p in X(2).map(one, ["TNA", "UPRO"]) if p is not None}; rule = V[0][1]
    for a, b in (("SOXL", "SOXX"), ("TQQQ", "QQQ"), ("TECL", "XLK"), ("TNA", "IWM"), ("UPRO", "SPY")):
        if a not in Z: print(a, "자료 없음"); continue
        p, q = Z[a], Z[b]; s = pd.Series(q.r, index=q.e).reindex(p.e).ffill().values; t0 = run(p, rule); r0 = p.r; k = np.isfinite(r0) & np.isfinite(s); c = np.corrcoef(r0[k], s[k])[0, 1]; gap = np.abs(r0[k] - s[k]).mean(); lo30 = ((r0[k] <= 30) & (s[k] <= 30)).sum() / max(1, ((r0[k] <= 30) | (s[k] <= 30)).sum())
        p.r = np.where(np.isfinite(s), s, 50.); t1 = run(p, rule); p.r = r0; cut = "2025-01-01"
        print(f"## {a} ← {b} RSI | RSI 상관 {c:.3f} 차이 평균 {gap:.1f} 30 이하 겹침 {lo30:.0%}\n   {a} RSI {f(t0)} | 2024 {t0.r[t0.d < cut].mean():+.2%} 2025~ {t0.r[t0.d >= cut].mean():+.2%}\n   {b} RSI {f(t1)} | 2024 {t1.r[t1.d < cut].mean():+.2%} 2025~ {t1.r[t1.d >= cut].mean():+.2%} | 1차 매수 시각이 같은 거래 {len(set(t0.d) & set(t1.d))}")
