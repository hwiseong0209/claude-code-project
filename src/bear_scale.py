"""하락장 분할 비중: 이격도가 벌어질수록(더 빠질수록) 비중을 늘리고, 덜 빠졌을 땐 조금만.
상승장(250일선 위)은 변동성60% (0~3배 자동 조절). 하락장(250일선 아래)만 바꿔서 비교.
 - 계단(래칫): 한 번 들어가면 더 빠질 때마다 비중 추가, 5일선 회복(또는 최대 N일)에 전부 정리
 - 연속(동적): 매일 이격도에 맞춰 비중 = 최대배수 x (99-이격도)/(99-바닥) — 빠지면 늘리고 오르면 줄임
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import bear_rebound as BR  # noqa: E402
import vix_mix as VM  # noqa: E402

q, idx, rq = BR.q, BR.idx, BR.rq
rv = rq.rolling(20).std() * np.sqrt(252)
bear = q < q.rolling(250).mean()
ma5 = q.rolling(5).mean()
disp = q / q.rolling(10).mean() * 100
UP = (0.6 / rv).clip(upper=3)


def ladder(steps, maxhold=10):
    """steps: [(이격도 기준, 배수)...] 래칫: 에피소드 동안 도달한 최대 배수 유지, 5일선 회복 or maxhold 일에 청산"""
    d, b, up = disp.to_numpy(), bear.to_numpy(), (q > ma5).to_numpy()
    n = len(d)
    L = np.zeros(n)
    i = 0
    lev_of = lambda x: max([lv for th, lv in steps if x < th], default=0.0)  # noqa: E731
    while i < n:
        if b[i] and lev_of(d[i]) > 0:
            cur, j = lev_of(d[i]), i
            while True:
                L[j] = cur
                j += 1
                if j >= n or up[j] or j - i >= maxhold:
                    break
                cur = max(cur, lev_of(d[j]) if b[j] else cur)
            i = j + 1
        else:
            i += 1
    return pd.Series(L, index=idx)


def linear(Lmax, floor):
    f = (Lmax * ((99 - disp) / (99 - floor)).clip(0, 1)).where(bear, 0)
    return f.fillna(0)


def evaluate(Lbear, name):
    Lt = UP.where(~bear, Lbear)
    eq = VM.sim(Lt)
    row = dict(하락장방식=name)
    for lab, a, b in (("2000~", "2000-01-03", None), ("2010~", "2010-02-12", None), ("00~12", "2000-01-03", "2012-12-31"), ("13~26", "2013-01-01", None)):
        c, dd, m = VM.stats(eq, a, b)
        row[f"{lab}연"] = c
        if lab in ("2000~", "2010~"):
            row[f"{lab}낙폭"] = dd
    for a, b in (("2000-03-10", "2002-12-31"), ("2008-01-01", "2009-03-31"), ("2020-02-19", "2020-04-30"), ("2022-01-01", "2022-12-31"), ("2025-02-19", "2025-05-31")):
        e = eq[(eq.index >= a) & (eq.index <= b)]
        row[f"{a[:7]}"] = (e.iloc[-1] / e.iloc[0] - 1) * 100
    bl = Lbear[bear & (idx >= "2000")]
    row["하락장 평균비중"] = bl.mean() * 100
    row["하락장 투입일%"] = (bl > 0).mean() * 100
    return row


if __name__ == "__main__":
    V = {
        "현금(반등 매매 없음)": pd.Series(0.0, index=idx),
        "기존: 96→1배·94→2배·92→3배": ladder([(96, 1), (94, 2), (92, 3)]),
        "분할A: 98→0.25·96→0.5·94→1·92→2·90→3": ladder([(98, .25), (96, .5), (94, 1), (92, 2), (90, 3)]),
        "분할B: 97→0.3·95→0.6·93→1.2·91→2·89→3": ladder([(97, .3), (95, .6), (93, 1.2), (91, 2), (89, 3)]),
        "분할C: 98→0.2·96→0.4·94→0.7·92→1·90→1.5 (최대1.5배)": ladder([(98, .2), (96, .4), (94, .7), (92, 1), (90, 1.5)]),
        "분할A 최대15일": ladder([(98, .25), (96, .5), (94, 1), (92, 2), (90, 3)], 15),
        "연속: 최대3배, 이격도90에서 최대": linear(3, 90),
        "연속: 최대3배, 이격도88에서 최대": linear(3, 88),
        "연속: 최대2배, 이격도90에서 최대": linear(2, 90),
        "연속: 최대1배, 이격도90에서 최대": linear(1, 90),
    }
    rows = [evaluate(L, k) for k, L in V.items()]
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports", "bear_scale.csv"), index=False)
    pd.set_option("display.width", 300)
    pd.set_option("display.max_columns", 30)
    print(res.round(1).to_string(index=False))
