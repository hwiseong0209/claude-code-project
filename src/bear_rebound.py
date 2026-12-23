"""하락장 반등 잡기: 나스닥이 장기선(200·250일) 아래인 하락장에서, 5일·10일선 이격도가 크게 벌어지면(과매도) 매수 -> 반등에 청산.
이격도 = 종가 / N일 이동평균 x 100.  진입: 이격도 < 기준 (종가 매수) / 청산: 종가 > 5일선, 또는 최대 10일 (종가)
레버리지 1·2·3배 (QQQ·QLD·TQQQ 실제 수익률, 없는 기간 합성). 수수료 0.1%.
조합: 장기선 위 = 변동성50% / 아래 = 현금 + 반등 신호 때만 매수
"""
import contextlib
import io
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "paperbot"))
with contextlib.redirect_stdout(io.StringIO()):
    import verify_final as VF
import vix_mix as VM  # noqa: E402
from common import REPORTS  # noqa: E402

rq, r2, r3, cash, idx = VF.rq, VF.r2, VF.r3, VF.cash, VF.idx
q = (1 + rq).cumprod()
ma5 = q.rolling(5).mean()
rv = rq.rolling(20).std() * np.sqrt(252)
V0 = (0.5 / rv).clip(upper=3)


def rebound_pos(bear, N, thr, maxhold=10):
    disp = q / q.rolling(N).mean() * 100
    entry = (bear & (disp < thr)).to_numpy()
    above5 = (q > ma5).to_numpy()
    n = len(q)
    pos = np.zeros(n)
    trades = []
    i = 0
    while i < n:
        if entry[i]:
            j = i + 1
            while j < n and not above5[j] and j - i < maxhold:
                j += 1
            j = min(j, n - 1)
            pos[i:j] = 1
            trades.append((i, j))
            i = j + 1
        else:
            i += 1
    return pd.Series(pos, index=idx), trades


def trade_stats(trades, lev, start):
    rets = []
    rmap = {1: rq, 2: r2, 3: r3}[lev].fillna(0).to_numpy()
    for a, b in trades:
        if idx[a] < pd.Timestamp(start):
            continue
        rets.append(np.prod(1 + rmap[a + 1:b + 1]) - 1 - 0.002 * lev)
    r = np.array(rets) * 100
    return len(r), (r > 0).mean() * 100 if len(r) else np.nan, r.mean() if len(r) else np.nan


def yearly_count(trades, start):
    yrs = (idx[-1] - pd.Timestamp(start)).days / 365.25
    return sum(1 for a, b in trades if idx[a] >= pd.Timestamp(start)) / yrs


if __name__ == "__main__":
    rows = []
    base = {}
    for LT in (200, 250):
        bear = q < q.rolling(LT).mean()
        base[LT] = VM.sim(V0.where(~bear, 0))
        for N, thrs in ((5, (97, 96, 95, 94)), (10, (95, 94, 93, 91))):
            for thr in thrs:
                pos, trades = rebound_pos(bear, N, thr)
                for lev in (1, 2, 3):
                    L = V0.where(~bear, pos * lev)
                    eq = VM.sim(L)
                    row = dict(하락장기준=f"{LT}일선 아래", 이격도=f"{N}일선 {thr} 미만", 반등레버=lev)
                    n, w, a = trade_stats(trades, lev, "2000-01-03")
                    row.update(반등거래=n, 연거래=round(yearly_count(trades, "2000-01-03"), 1), 반등승률=w, 반등거래당=a)
                    for lab, s, e in (("2000~", "2000-01-03", None), ("2010~", "2010-02-12", None), ("00~12", "2000-01-03", "2012-12-31"), ("13~26", "2013-01-01", None)):
                        c, d, m = VM.stats(eq, s, e)
                        row[f"{lab}연"], row[f"{lab}낙폭"] = c, d
                    rows.append(row)
        print("done", LT, flush=True)
    for name, eq in (("변동성50% 단독", VM.sim(V0)), ("변동성50%+200일선(하락장 현금)", base[200]), ("변동성50%+250일선(하락장 현금)", base[250])):
        row = dict(하락장기준=name)
        for lab, s, e in (("2000~", "2000-01-03", None), ("2010~", "2010-02-12", None), ("00~12", "2000-01-03", "2012-12-31"), ("13~26", "2013-01-01", None)):
            c, d, m = VM.stats(eq, s, e)
            row[f"{lab}연"], row[f"{lab}낙폭"] = c, d
        rows.append(row)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "bear_rebound.csv"), index=False)
    pd.set_option("display.width", 280)
    pd.set_option("display.max_rows", 200)
    print(res.round(1).to_string(index=False))
