"""장세(상승·횡보·하락)를 나눠 장세마다 다른 매매 -> 나스닥(QQQ·QLD·TQQQ) 2000~2026
장세 판별(t일 종가로 판단 -> t+1일 적용, 미래 데이터 안 씀):
  A 200일선 : 종가>200일선 & 200일선 상승 = 상승 / 종가<200일선 & 200일선 하락 = 하락 / 나머지 횡보
  B 50·200  : 50일선>200일선 & 종가>50일선 = 상승 / 50일선<200일선 & 종가<50일선 = 하락 / 나머지 횡보
  C 추세강도 : ADX>25 & +DI>-DI = 상승 / ADX>25 & -DI>+DI = 하락 / ADX<=25 횡보
  (참고) 정답지 : 앞으로 3개월 수익 >+5% 상승, <-5% 하락, 나머지 횡보 — 미래를 아는 경우(실제로 불가능), 상한 확인용
장세별 매매:
  상승: TQQQ(3배) 또는 변동성50%
  횡보: 코너스 눌림목 신호 있을 때만 TQQQ, 없으면 현금
  하락: 현금 / 나스닥 1배 숏 / 눌림목 신호 때만 QQQ
비용: 레버리지 변경 1배당 0.1%, 현금은 단기금리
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
import famous10 as F  # noqa: E402
import mix_bot as MB  # noqa: E402
from common import REPORTS  # noqa: E402

rq, r2, r3, cash, idx = VF.rq, VF.r2, VF.r3, VF.cash, VF.idx
q = (1 + rq).cumprod()
ohlc = F.yahoo("QQQ").reindex(idx).ffill()
vol = rq.rolling(20).std() * np.sqrt(252)


def regimes():
    ma200, ma50 = q.rolling(200).mean(), q.rolling(50).mean()
    out = {}
    out["A 200일선"] = np.where((q > ma200) & (ma200 > ma200.shift(20)), 1, np.where((q < ma200) & (ma200 < ma200.shift(20)), -1, 0))
    out["B 50·200"] = np.where((ma50 > ma200) & (q > ma50), 1, np.where((ma50 < ma200) & (q < ma50), -1, 0))
    ax, pdi, mdi = F.adx(ohlc)
    out["C 추세강도"] = np.where((ax > 25) & (pdi > mdi), 1, np.where((ax > 25) & (mdi > pdi), -1, 0))
    fut = q.shift(-63) / q - 1
    out["정답지(미래 앎)"] = np.where(fut > 0.05, 1, np.where(fut < -0.05, -1, 0))
    return {k: pd.Series(v, index=idx) for k, v in out.items()}


def dip_signal(c, use200=False):
    """코너스 4개 합집합 (200일선 조건 끔: 횡보·하락장에서도 신호)"""
    r2_ = MB.rsi(c, 2).to_numpy()
    ma, sd = c.rolling(20).mean(), c.rolling(20).std(ddof=0)
    pb = ((c - (ma - 2 * sd)) / (4 * sd)).to_numpy()
    low3 = (pd.Series(pb < 0.2).rolling(3).sum() == 3).to_numpy()
    cum = r2_ + np.r_[np.nan, r2_[:-1]]
    ok = (c > c.rolling(200).mean()).to_numpy() if use200 else np.ones(len(c), bool)
    rules = [(ok & (r2_ < 10), (c > c.rolling(5).mean()).to_numpy()),
             (ok & (c == c.rolling(7).min()).to_numpy(), (c == c.rolling(7).max()).to_numpy()),
             (ok & (cum < 35), r2_ > 65), (ok & low3, pb > 0.8)]
    pos = np.zeros(len(c))
    for en, ex in rules:
        pos = np.maximum(pos, MB.hold_path(en, ex))
    return pd.Series(pos, index=c.index)


DIP = dip_signal(q)
L50 = (0.5 / vol).clip(upper=3).fillna(0).round(1)


def run(reg, bull, side, bear):
    L = pd.Series(0.0, index=idx)
    L[reg == 1] = (3.0 if bull == "TQQQ" else L50)[reg == 1] if bull != "TQQQ" else 3.0
    L[(reg == 0)] = np.where(DIP[reg == 0] > 0, 3.0, 0.0) if side == "눌림목TQQQ" else (3.0 if side == "TQQQ" else 0.0)
    if bear == "현금":
        L[reg == -1] = 0.0
    elif bear == "숏1배":
        L[reg == -1] = -1.0
    elif bear == "눌림목QQQ":
        L[reg == -1] = np.where(DIP[reg == -1] > 0, 1.0, 0.0)
    Lp = L.shift(1).fillna(0)
    lev_ret = np.select([Lp == 3, Lp == 2, Lp == 1, Lp == -1], [r3, r2, rq, -rq + cash], default=0.0)
    frac = (Lp > 0) & ~Lp.isin([1, 2, 3])                 # 변동성50% 중간값: QQQ·QLD·TQQQ 섞기
    mixr = np.where(Lp <= 1, Lp * rq + (1 - Lp) * cash, np.where(Lp <= 2, (2 - Lp) * rq + (Lp - 1) * r2, (3 - Lp) * r2 + (Lp - 2) * r3))
    ret = pd.Series(np.where(frac, mixr, lev_ret), index=idx)
    ret = ret + np.where(Lp == 0, cash, 0)
    ret = ret - L.diff().abs().fillna(0).shift(1).fillna(0) * 0.001
    return ret, L


def stats(r, start):
    r = r[r.index >= start]
    eq = (1 + r).cumprod()
    yrs = (r.index[-1] - r.index[0]).days / 365.25
    m = (1 + r).resample("ME").prod() - 1
    return dict(연복리=(eq.iloc[-1] ** (1 / yrs) - 1) * 100 if eq.iloc[-1] > 0 else -100, 낙폭=(eq / eq.cummax() - 1).min() * 100,
                월평균=m.mean() * 100, 월승률=(m > 0).mean() * 100)


if __name__ == "__main__":
    R = regimes()
    rows = []
    combos = [("TQQQ", "눌림목TQQQ", "현금"), ("TQQQ", "눌림목TQQQ", "숏1배"), ("TQQQ", "눌림목TQQQ", "눌림목QQQ"),
              ("변동성50", "눌림목TQQQ", "현금"), ("변동성50", "눌림목TQQQ", "눌림목QQQ"), ("TQQQ", "현금", "현금"), ("변동성50", "현금", "현금")]
    for rname, reg in R.items():
        share = {k: (reg[reg.index >= "2000"] == v).mean() * 100 for k, v in (("상승", 1), ("횡보", 0), ("하락", -1))}
        for bull, side, bear in combos:
            ret, L = run(reg, bull, side, bear)
            row = dict(판별=rname, 상승장=bull, 횡보장=side, 하락장=bear, **{f"{k}%": round(v) for k, v in share.items()},
                       평균레버=L[L.index >= "2010"].mean())
            for st in ("2000-01-03", "2010-02-12"):
                s = stats(ret, st)
                row.update({f"{st[:4]}_{k}": v for k, v in s.items()})
            rows.append(row)
    # 비교
    for name, r in (("QLD 보유", r2), ("TQQQ 보유", r3)):
        row = dict(판별="(비교)", 상승장=name, 횡보장="", 하락장="")
        for st in ("2000-01-03", "2010-02-12"):
            row.update({f"{st[:4]}_{k}": v for k, v in stats(r.fillna(0), st).items()})
        rows.append(row)
    vt, _ = run(pd.Series(1, index=idx), "변동성50", "현금", "현금")
    row = dict(판별="(비교)", 상승장="변동성50% 항상", 횡보장="", 하락장="")
    for st in ("2000-01-03", "2010-02-12"):
        row.update({f"{st[:4]}_{k}": v for k, v in stats(vt, st).items()})
    rows.append(row)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "regime.csv"), index=False)
    pd.set_option("display.width", 280)
    pd.set_option("display.max_rows", 100)
    print(res.round(1).to_string(index=False))
