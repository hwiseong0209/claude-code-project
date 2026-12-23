"""오늘과 같은 상황(반등 신호 3일째)부터 구간 끝까지: v18 엔진 vs 반등 규칙 엔진, 1999~ 모든 사건. 두 판(−10%, 기울기)"""
import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/home/user/quant/src"); sys.path.insert(0, "/home/user/quant/bot")
import final_engine as E, nasdaq_bot as NB
m = E.market("NDX"); P = m["P"]; idx = m["idx"]
P0 = {k: v for k, v in NB.PARAMS.items() if k != "bounce"}
base, _ = E.run(m, **P0)
for nm, cfg in (("v19 −10%", dict(u=0.10, N=20, g=-0.10, hold=40, lag=1)), ("기울기판", dict(u=0.10, N=20, g=-0.20, hold=40, lag=1, slope=-0.005))):
    eq, _ = E.run(m, **dict(P0, bounce=cfg)); s = pd.Series(E.bounce_signal(P.to_numpy(), cfg), idx)
    rel = eq / base; rows = []
    for _, d in s[s].groupby((s != s.shift()).cumsum()[s]):
        if len(d) < 3: continue
        a = d.index[2]; b = d.index[-1]                         # 3일째 주문부터
        ia = idx.get_loc(a); ib = min(idx.get_loc(b) + 5, len(idx) - 1)
        r18 = base.iloc[ib] / base.iloc[ia - 1] - 1; r19 = eq.iloc[ib] / eq.iloc[ia - 1] - 1
        rows.append(dict(시작=d.index[0].date(), 일수=len(d), v18=r18 * 100, 반등규칙=r19 * 100, 차이=(rel.iloc[ib] / rel.iloc[ia - 1] - 1) * 100,
                         QQQ=(P.iloc[ib] / P.iloc[ia - 1] - 1) * 100))
    T = pd.DataFrame(rows).round(1)
    print(f"\n[{nm}] 3일째부터 구간 끝(+5일)까지, 엔진 기준 %"); print(T.to_string(index=False))
    for lab, sub in (("1999~ 전체", T), ("2010~", T[pd.to_datetime(T.시작) >= "2010-01-01"]), ("최근 2년", T[pd.to_datetime(T.시작) >= "2024-12-01"])):
        print(f" {lab}: {len(sub)}번 중 반등규칙이 나은 것 {int((sub.차이 > 0).sum())}번 · 차이 중앙 {sub.차이.median():+.1f}% · 평균 {sub.차이.mean():+.1f}% · 최악 {sub.차이.min():+.1f}%")
