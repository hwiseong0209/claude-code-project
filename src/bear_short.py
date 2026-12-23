"""하락장(250일선 아래)에서 인버스로 숏 -> 이격도가 크게 벌어지면(많이 빠지면) 숏 정리 (+ 그 뒤 반등 롱은 선택)
상승장은 변동성60% 그대로. 인버스: PSQ(-1)·QID(-2)·SQQQ(-3) 실제 수익률, 없는 기간은 합성(-k x 나스닥 + 단기금리 - 보수·스프레드).
숏 진입: 하락장 & 10일선 이격도 >= E (반등해서 10일선 근처/위로 올라왔을 때)
숏 청산: 이격도 < X (충분히 빠짐) 또는 하락장 끝(250일선 회복)
비용 0.1%, 0.25배 이상 차이날 때만 조정. 종가 체결.
"""
import contextlib
import io
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import verify_final as VF
from common import DATA, REPORTS  # noqa: E402

rq, r2, r3, cash, idx = VF.rq, VF.r2, VF.r3, VF.cash, VF.idx


def inv(t, k):
    r = json.load(open(os.path.join(DATA, "raw", "yahoo", f"{t}.json")))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["adjclose"][0]["adjclose"],
                  index=pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)).dropna()
    s = s[~s.index.duplicated(keep="last")].reindex(idx)
    real = s.pct_change()
    syn = -k * rq + cash - (0.0095 + 0.005 * k) / 252
    return real.where(real.notna() & (idx > s.first_valid_index()), syn).fillna(0)


i1, i2, i3 = inv("PSQ", 1), inv("QID", 2), inv("SQQQ", 3)
chk = pd.concat([i3, -3 * rq + cash - 0.0245 / 252], axis=1).dropna()
q = (1 + rq).cumprod()
rv = rq.rolling(20).std() * np.sqrt(252)
bear = q < q.rolling(250).mean()
disp = q / q.rolling(10).mean() * 100
UP = (0.6 / rv).clip(upper=3)
LONG = (3 * ((99 - disp) / 9).clip(0, 1)).where(bear, 0)


def short_path(k, E, X):
    b, d = bear.to_numpy(), disp.to_numpy()
    s = np.zeros(len(d))
    on = False
    for i in range(len(d)):
        if not b[i] or np.isnan(d[i]):
            on = False
        elif on and d[i] < X:
            on = False
        elif not on and d[i] >= E:
            on = True
        s[i] = -k if on else 0.0
    return pd.Series(s, index=idx)


def sim(Lt, band=0.25, fee=0.001):
    Lt = Lt.clip(-3, 3).fillna(0).round(1)
    eq, w, out = 1.0, np.zeros(6), []            # QQQ QLD TQQQ PSQ QID SQQQ
    R = np.c_[rq, r2, r3, i1, i2, i3]
    lev = np.array([1, 2, 3, -1, -2, -3])
    for i in range(1, len(idx)):
        eq *= 1 + w @ R[i] + (1 - w.sum()) * cash.iloc[i]
        L, cur = Lt.iloc[i], w @ lev
        if abs(L - cur) >= band or (L == 0 and cur != 0):
            a = abs(L)
            base = (a, 0.0, 0.0) if a <= 1 else ((2 - a, a - 1, 0.0) if a <= 2 else (0.0, 3 - a, a - 2))
            nw = np.r_[base, 0, 0, 0] if L >= 0 else np.r_[0, 0, 0, base]
            eq *= 1 - fee * np.abs(nw - w).sum()
            w = nw
        out.append(eq)
    return pd.Series(out, index=idx[1:])


def stats(eq, a, b=None):
    e = eq[(eq.index >= a) & ((eq.index <= b) if b else True)]
    e = e / e.iloc[0]
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    return (e.iloc[-1] ** (1 / yrs) - 1) * 100, (e / e.cummax() - 1).min() * 100


def row(name, Lbear):
    eq = sim(UP.where(~bear, Lbear))
    r = dict(하락장=name)
    for lab, a, b in (("2000~", "2000-01-03", None), ("2010~", "2010-02-12", None), ("00~12", "2000-01-03", "2012-12-31"), ("13~26", "2013-01-01", None)):
        c, d = stats(eq, a, b)
        r[f"{lab}연"] = c
        if lab in ("2000~", "2010~"):
            r[f"{lab}낙폭"] = d
    for a, b, lab in (("2000-03-10", "2002-10-09", "닷컴"), ("2008-01-01", "2009-03-09", "금융위기"), ("2020-02-19", "2020-06-30", "코로나"), ("2022-01-01", "2022-12-31", "2022"), ("2025-02-19", "2025-06-30", "25관세")):
        e = eq[(eq.index >= a) & (eq.index <= b)]
        r[lab] = (e.iloc[-1] / e.iloc[0] - 1) * 100
    return r


if __name__ == "__main__":
    print(f"SQQQ 실제 vs 합성 상관 {chk.corr().iloc[0, 1]:.3f}, 연 차이 {(chk.iloc[:, 0].mean() - chk.iloc[:, 1].mean()) * 252 * 100:+.1f}%p")
    rows = [row("롱 반등만 (지금 공격형)", LONG), row("현금", pd.Series(0.0, index=idx))]
    for k in (1, 2, 3):
        rows.append(row(f"하락장 내내 숏 {k}배", pd.Series(-k, index=idx)))
    for k in (1, 2, 3):
        for E in (99, 100, 101):
            for X in (97, 95, 93):
                s = short_path(k, E, X)
                rows.append(row(f"숏{k}배 진입≥{E} 정리<{X} + 롱반등", (s + LONG).clip(-3, 3)))
    for k in (1, 2):
        s = short_path(k, 100, 95)
        rows.append(row(f"숏{k}배 진입≥100 정리<95 (롱반등 없음)", s))
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "bear_short.csv"), index=False)
    pd.set_option("display.width", 280)
    pd.set_option("display.max_rows", 100)
    print(res.round(1).to_string(index=False))
