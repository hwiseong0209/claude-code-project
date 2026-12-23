"""최종 시스템 통합 백테스트 (QQQ 종가 신호, ETF 실행, 수수료 0.1%, 세금 제외)
본 전략: 상승장(250일선 위) 변동성60% / 하락장 이격도 반등 롱 / 하락장 숏(분배일 6일+, 20일 제한, 손절 4개)
RSI 모듈: QQQ RSI14<=30 종가에 TQQQ 2번 분할(모듈 자금의 절반씩), 매도 = +7% 장중 지정가 / 이익 3% 이상이면 5일선 터치 시 70% /
          나머지 30%: 10일선 돌파 후 이격도 105 이상이었으면 고점-2 / 아니면 10일선 터치 / 10일선 못 뚫고 5일선 아래 마감 시 이익이면 정리
합계 레버리지는 최대 3배(본 전략이 이미 TQQQ면 RSI는 모자란 만큼만).
"""
import io
import json
import os
import sys
import contextlib

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import bear_signals as B
import famous10 as F  # noqa: E402
from common import DATA, REPORTS  # noqa: E402

idx, q, disp, rq, UP, cash = B.idx, B.q, B.disp, B.rq, B.UP, B.cash
r2, r3, i1 = B.BS.r2.fillna(0), B.BS.r3.fillna(0), B.BS.i1
tv = (1 + r3).cumprod().to_numpy()
n = len(tv)
d = q.diff()
R = (100 - 100 / (1 + d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean() / (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean())).to_numpy()
o = F.yahoo("QQQ").reindex(idx)
QC, QH, QL = o.close.to_numpy(), o.high.to_numpy(), o.low.to_numpy()
cs = pd.Series(QC, index=idx)
S4, S9 = cs.rolling(4).sum().shift(1).to_numpy(), cs.rolling(9).sum().shift(1).to_numpy()
MA5, MA10 = cs.rolling(5).mean().to_numpy(), cs.rolling(10).mean().to_numpy()
D10 = QC / MA10 * 100


def tq_at(j, qp):
    return tv[j - 1] * (1 + 3 * (qp / QC[j - 1] - 1))


_r = json.load(open(os.path.join(DATA, "raw", "yahoo", "TQQQ.json")))["chart"]["result"][0]
_t = pd.DataFrame({"h": _r["indicators"]["quote"][0]["high"], "c": _r["indicators"]["quote"][0]["close"]},
                  index=pd.to_datetime(pd.to_datetime(_r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)).dropna()
_t = _t[~_t.index.duplicated(keep="last")].reindex(idx)
syn_hi = np.array([tq_at(j, QH[j]) if j > 0 else tv[j] for j in range(n)])
HI = np.where(np.isnan(tv * (_t.h / _t.c).to_numpy()), syn_hi, tv * (_t.h / _t.c).to_numpy())

S = B.signals()
bear250 = q < q.rolling(250).mean()
perm = bear250 & S["1 오닐 분배일"]


def short_path(E=100, X=95, tstop=20):
    b, dd = perm.to_numpy(), disp.to_numpy()
    s, on, ei, armed = np.zeros(len(dd)), False, 0, True
    for i in range(len(dd)):
        if on and (not b[i] or dd[i] < X or i - ei >= tstop):
            on, armed = False, not (i - ei >= tstop)
        if not on:
            if not armed and (dd[i] < X or not b[i]):
                armed = True
            if b[i] and armed and dd[i] >= E:
                on, ei = True, i
        s[i] = -1.0 if on else 0.0
    return pd.Series(s, index=idx)


LONG = (3 * ((99 - disp) / 9).clip(0, 1)).where(bear250, 0)
SP = short_path()
LMAIN = UP.where(~bear250, LONG).where(~perm, (SP + LONG).clip(-3, 3)).clip(-3, 3).fillna(0).round(1).to_numpy()
rqv, r2v, r3v, cv, i1v = rq.to_numpy(), r2.to_numpy(), r3.to_numpy(), cash.to_numpy(), i1.to_numpy()


def mix_ret(L, j):
    if L < 0:
        return -L * i1v[j] + (1 + L) * cv[j]
    if L <= 1:
        return L * rqv[j] + (1 - L) * cv[j]
    if L <= 2:
        return (2 - L) * rqv[j] + (L - 1) * r2v[j]
    return (3 - L) * r2v[j] + (L - 2) * r3v[j]


def simulate(alloc=1.0, use_rsi=True, start="2003-01-02"):
    i0 = idx.get_loc(idx[idx >= start][0])
    eq, curL, out = 1.0, 0.0, []
    m = None            # RSI 모듈 상태
    rsi_trades = []
    for j in range(i0, n):
        if j > i0:
            base = mix_ret(curL, j)
            if m:
                avg = len(m["buys"]) / np.sum(1 / np.array(m["buys"]))
                modL = 3 * alloc * len(m["buys"]) / 2 * m["part"]
                ex = max(modL - max(curL, 0), 0) / 3
                if curL < 0:
                    ex = min(ex, 1 + curL)
                sold, px = 0.0, None             # 오늘 판 비율(모듈 보유분 대비)과 가격
                if m["part"] == 1.0:
                    lvl = S4[j] / 4
                    p5 = (tq_at(j, lvl) if QL[j] <= lvl else tq_at(j, QL[j])) if QH[j] >= lvl else None
                    if p5 is not None and p5 >= avg * 1.03:
                        sold, px = 0.7, p5
                    elif HI[j] >= avg * 1.07:
                        sold, px = 1.0, avg * 1.07
                elif j > m["fs"]:
                    if not m["b10"] and QC[j] > MA10[j]:
                        m["b10"], m["pk"] = True, D10[j]
                    elif m["b10"]:
                        m["pk"] = max(m["pk"], D10[j])
                        if m["pk"] >= 105:
                            if D10[j] <= m["pk"] - 2:
                                sold, px = 1.0, tv[j]
                        else:
                            l10 = S9[j] / 9
                            if QL[j] <= l10:
                                sold, px = 1.0, tq_at(j, min(l10, QH[j]))
                    if not sold and not m["b10"] and QC[j] < MA5[j] and tv[j] >= avg:
                        sold, px = 1.0, tv[j]
                if ex > 0:
                    rr = sold * (px / tv[j - 1] - 1) + (1 - sold) * r3v[j] if sold else r3v[j]
                    base += ex * (rr - cv[j])
                eq *= 1 + base
                if sold:
                    m["real"] += m["part"] * sold * (px / avg - 1 - 0.001)
                    eq *= 1 - 0.001 * ex * sold
                    if m["part"] == 1.0 and sold == 0.7:
                        m["part"], m["fs"] = 0.3, j
                    else:
                        m["part"] = 0.0
                    if m["part"] == 0.0:
                        rsi_trades.append(dict(a=m["a"], b=j, ret=m["real"] * 100))
                        m = None
            else:
                eq *= 1 + base
        if use_rsi and R[j] <= 30 and (m is None or (len(m["buys"]) < 2 and m["part"] == 1.0)):
            if m is None:
                m = dict(buys=[], part=1.0, b10=False, pk=0, fs=None, real=0.0, a=j)
            m["buys"].append(tv[j])
            eq *= 1 - 0.001 * alloc / 2
        Lt = LMAIN[j]
        if abs(Lt - curL) >= 0.25 or (Lt == 0 and curL != 0):
            eq *= 1 - 0.001 * abs(Lt - curL)
            curL = Lt
        out.append(eq)
    return pd.Series(out, index=idx[i0:]), rsi_trades


def episodes(mask, Lser, start):
    m = mask.to_numpy()
    Lp = Lser.shift(1).fillna(0)
    res, i = [], 0
    while i < len(m):
        if m[i] and idx[i] >= pd.Timestamp(start):
            j = i
            while j + 1 < len(m) and m[j + 1]:
                j += 1
            rr = (1 + Lp.iloc[i + 1:j + 2] * rq.iloc[i + 1:j + 2]).prod() - 1
            res.append(rr * 100)
            i = j + 1
        else:
            i += 1
    return np.array(res)


if __name__ == "__main__":
    START = "2004-01-02"
    for alloc in (1.0, 0.5):
        eq, rt = simulate(alloc)
        e = eq[eq.index >= START]
        e = e / e.iloc[0]
        r = e.pct_change().dropna()
        yrs = (e.index[-1] - e.index[0]).days / 365.25
        cagr = (e.iloc[-1] ** (1 / yrs) - 1) * 100
        mdd = (e / e.cummax() - 1).min() * 100
        mo = e.resample("ME").last().pct_change().dropna()
        yr = e.resample("YE").last().pct_change()
        yr.iloc[0] = e.resample("YE").last().iloc[0] - 1
        roll = (e / e.shift(252) - 1).dropna() * 100
        print(f"\n===== 최종 시스템 (RSI 비중 {int(alloc * 100)}%) {e.index[0].date()} ~ {e.index[-1].date()} =====")
        print(f"연복리 {cagr:.1f}% | 최대낙폭 {mdd:.0f}% | 1,000만원 -> {e.iloc[-1] * 1e7 / 1e8:.1f}억원 | 샤프 {r.mean() / r.std() * np.sqrt(252):.2f}")
        print(f"월: 평균 {mo.mean() * 100:+.1f}%, 중앙 {mo.median() * 100:+.1f}%, 플러스 달 {(mo > 0).mean() * 100:.0f}%, 최악 {mo.min() * 100:.0f}%, 최고 {mo.max() * 100:+.0f}%")
        print(f"연: 플러스 해 {(yr > 0).sum()}/{len(yr)}, 최악 {yr.min() * 100:.0f}% ({yr.idxmin().year}), 최고 {yr.max() * 100:+.0f}% ({yr.idxmax().year})")
        print("연도별:", ", ".join(f"{d.year} {v * 100:+.0f}%" for d, v in yr.items()))
        print(f"아무 날 시작해 1년 보유: 중앙 {roll.median():+.0f}%, 손실 확률 {(roll < 0).mean() * 100:.0f}%, 하위 10% {roll.quantile(.1):+.0f}%, 상위 10% {roll.quantile(.9):+.0f}%")
        if alloc == 1.0:
            rr = np.array([t["ret"] for t in rt if idx[t["a"]] >= pd.Timestamp(START)])
            hd = np.array([t["b"] - t["a"] for t in rt if idx[t["a"]] >= pd.Timestamp(START)])
            print(f"\n[RSI 반등 매매] {len(rr)}번, 승률 {(rr > 0).mean() * 100:.0f}%, 평균 {rr.mean():+.1f}%, 최고 {rr.max():+.0f}%, 최악 {rr.min():+.1f}%, 평균 보유 {hd.mean():.0f}일")
            reb = episodes((LONG > 0) & bear250, LONG, START)
            print(f"[하락장 이격도 반등 롱] {len(reb)}번, 승률 {(reb > 0).mean() * 100:.0f}%, 평균 {reb.mean():+.1f}%, 최악 {reb.min():+.0f}%")
            sh = episodes(SP < 0, SP, START)
            print(f"[하락장 숏] {len(sh)}번, 승률 {(sh > 0).mean() * 100:.0f}%, 평균 {sh.mean():+.1f}%, 최악 {sh.min():+.0f}%")
            print(f"[상승장 구간 비중] {(~bear250)[idx >= START].mean() * 100:.0f}% of days, 평균 레버리지 {UP[(~bear250) & (idx >= START)].clip(upper=3).mean():.1f}배")
            qq = (1 + rq[rq.index >= START]).cumprod()
            print(f"\n(비교) QQQ 보유 연 {(qq.iloc[-1] ** (1 / yrs) - 1) * 100:.1f}% 낙폭 {(qq / qq.cummax() - 1).min() * 100:.0f}% | "
                  f"QLD 연 {(((1 + r2[r2.index >= START]).prod()) ** (1 / yrs) - 1) * 100:.1f}% | TQQQ 연 {(((1 + r3[r3.index >= START]).prod()) ** (1 / yrs) - 1) * 100:.1f}%")
