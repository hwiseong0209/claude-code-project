"""볼린저 평균회귀 마지막 확인(12/28): 시장·종목이 오르는 때만 사면 옛날에도 되나. 결과 보기 전 정함: 거르기 둘만 봄 = (가) QQQ 전날 종가가 200일선 위 (나) 가 + 종목도 전날 200일선 위. 합격 = 2010~2023 평균 플러스, 주 t 2 이상, 해의 3분의 2 이상 플러스.
결과: 불합격. QQQ 200일선 위일 때만 -0.58%, 종목까지 200일선 위 -1.47%(2010~2023)."""
from boll_rev import *; import json
r = json.load(open(f"{SP}/v22b/stage/data/raw/yahoo/QQQ.json"))["chart"]["result"][0]; q = pd.Series(r["indicators"]["adjclose"][0]["adjclose"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna(); up = (q > q.rolling(200).mean()).shift(1)
X = pd.read_pickle(f"{SP}/bb/old.pkl"); X = X[X.ent == 2.2].copy(); D = load(); X["mk"] = up.reindex(X.d).values.astype(bool); T = {s: (D[s].c > D[s].c.rolling(200).mean()).shift(1) for s in X.s.unique()}; X["st"] = [bool(T[s].get(d, False)) for s, d in zip(X.s, X.d)]
for n, k in (("거르기 없음", X.mk | True), ("가 QQQ 200일선 위", X.mk), ("나 QQQ·종목 둘 다 위", X.mk & X.st), ("QQQ 200일선 아래", ~X.mk)):
    for m, a, b in (("2010~2023", "2010", "2024"), ("2024~2026", "2024-02-01", "2030")): z = X[k & (X.d >= a) & (X.d < b)]; print(n, m, desc(z)); 
    z = X[k & (X.d < "2024")]; print("    ", {int(y): f"{v.mean():+.1%}({len(v)})" for y, v in z.groupby(z.d.dt.year).r})
f = lambda e: f"{e.iloc[-1] - 1:+.0%} 낙폭 {(e / e.cummax() - 1).min():.0%}"; t = json.load(open(f"{SP}/v22b/stage/data/raw/yahoo/TQQQ.json"))["chart"]["result"][0]; tq = pd.Series(t["indicators"]["adjclose"][0]["adjclose"], pd.to_datetime(t["timestamp"], unit="s").normalize()).dropna(); on = (q > q.rolling(250).mean()).shift(1, fill_value=False); a = q.index >= "2024-02-01"; print("같은 기간 QQQ 보유", f((1 + q.pct_change()[a]).cumprod()), "| 단순 250일선 3배", f((1 + (tq.pct_change().reindex(q.index).where(on, 0) - on.ne(on.shift()) * .001)[a].fillna(0)).cumprod()))
