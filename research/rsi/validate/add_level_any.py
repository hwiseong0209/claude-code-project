"""12/26 사용자: 1차 뒤 매도 전이고 RSI가 떨어지면 2차는 당연히 한다. 언제든 추매의 RSI 기준별 비교(음봉, 1차보다 가격·RSI 낮음, 한 번만)."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from add_any import *
def dd(r): e = np.cumprod(1 + np.asarray(r)); return (e / np.maximum.accumulate(np.r_[1, e])[1:] - 1).min()
U = {}
for n, p in L:
    print("##", n)
    for t, m, a in (("추매 없음", 0, 0), ("다음 봉만 26(지금)", 1, 26), ("언제든 30", 999, 30), ("언제든 28", 999, 28), ("언제든 26", 999, 26), ("언제든 24", 999, 24), ("언제든 22", 999, 22)): x = g2(p, m, a); U.setdefault(t, []).append(x.r.values); q = x.r[x.why == "손절"]; print(f"  {t:14s}", st(x.r), f"낙폭 {dd(x.r):.0%} 추매 {int(x['add'].sum())}번 손절 {len(q)}번 평균 {q.mean():+.1%}")
print("## 안 본 자료 합(속슬 2024·KORU·TECL·TQQQ)"); [print(f"  {t:14s}", f"{len(z := np.concatenate(v[1:]))}번 승 {(z > 0).mean():.0%} 평균 {z.mean():+.2%}") for t, v in U.items()]
