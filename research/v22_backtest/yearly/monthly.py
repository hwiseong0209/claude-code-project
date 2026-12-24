"""v22 월별 성적 2000~ (엔진 계산, 수수료 뺌). 비교: QQQ 보유, 단순 250일선 3배"""
import sys; sys.path.insert(0, __file__.rsplit("/", 1)[0]); import numpy as np, pandas as pd; from failprob import mk
X = mk(("QQQ", 0, 0)); M = X.resample("ME").last().pct_change().dropna(); N = {"v": "v22", "h": "QQQ 보유", "s": "단순 250일선"}
def f(r): g = (1 + r).prod() ** (1 / len(r)) - 1; return f"{len(r)}달 복리월평균 {g:+.1%} 단순평균 {r.mean():+.1%} 중간 {r.median():+.1%} 플러스달 {(r > 0).mean():.0%} 하위10 {r.quantile(.1):+.1%} 상위10 {r.quantile(.9):+.1%} 최악 {r.min():+.1%}({r.idxmin():%Y-%m}) 최고 {r.max():+.1%}({r.idxmax():%Y-%m})"
print(X.index[0].date(), X.index[-1].date())
for a, b in (("2000", "2026"), ("2000", "2009"), ("2010", "2019"), ("2020", "2026"), ("2024-12", "2026")):
    print(f"[{a}~{b}]"); [print("  ", N[c], f(M[c][a:b])) for c in "vhs"]
r = M.v; print("구간", {k: f"{v:.0%}" for k, v in pd.cut(r, [-1, -.2, -.1, 0, .1, .2, 9], labels=["-20%↓", "-20~-10", "-10~0", "0~+10", "+10~20", "+20↑"]).value_counts(normalize=True, sort=False).items()})
s = (r <= 0).astype(int); print("연속 마이너스 최장", int(s.groupby((s == 0).cumsum()).sum().max()), "달"); t = np.sort(r.values)[::-1]; print("제일 좋은 12달 빼면 복리월평균", f"{np.prod(1 + t[12:]) ** (1 / len(t[12:])) - 1:+.1%}"); y = r["2026"]; print("2026", {f"{k:%m}": f"{v:+.0%}" for k, v in y.items()})
e = X.v; d = e / e.cummax() - 1; print("낙폭", f"{d.min():.1%}", d.idxmin().date(), "최고점 회복까지 최장", max((g.index[-1] - g.index[0]).days for _, g in e.groupby((d == 0).cumsum())), "일")
