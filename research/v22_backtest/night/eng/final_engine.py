"""최종 전략 검증용 범용 엔진 (독립 재구현).
시장 데이터만 바꿔 끼우면 나스닥(QQQ), 나스닥 종합(^IXIC, 1994~), S&P500(SPY)에 같은 규칙을 적용.

규칙(기본값)
 상승장(종가 >= MA250): 레버리지 = vt / 20일 변동성, 최대 3
 하락장: 반등 롱 = 3 * (99 - 10일 이격도) / (99 - floor), 0~3
 숏: 하락장 & 분배일(25일 중 6일, -0.2% & 거래량 증가) & 이격도 >= 100 -> -1, 정리: 허가 해제 / 이격도 < 95 / 20일
 RSI 모듈: RSI14 <= 30 종가에 3배 상품 2회 분할(모듈 자금 alloc의 절반씩),
          매도: 평균단가 +tp 장중 지정가 / 이익 +3% 이상에서 5일선 장중 터치 시 70% / 남은 30%: 10일선 돌파 후 이격도>=105였으면 고점-2, 아니면 10일선 장중 터치,
                10일선 못 뚫고 5일선 아래 마감 + 이익이면 정리
 실행: 판단한 날 종가(LOC). 합계 레버리지 최대 3, 숏 중에는 남은 현금까지만 RSI 매수.
현실성 옵션: fee(레버리지 1단위 변경당), cash_interest(놀고 있는 현금 이자), noise(마감 직전 가격 오차 표준편차),
            dist_lag(오늘 거래량은 마감 후에야 알 수 있음 -> 분배일 하루 늦게 반영), lag_all(모든 판단 하루 늦게)
"""
import datetime as dt
import json
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
Y = os.path.join(ROOT, "data", "raw", "yahoo")


LOADER = None      # 실시간용: LOADER(t) -> 야후 chart JSON(dict)


def yq(t):
    raw = LOADER(t) if LOADER else json.load(open(os.path.join(Y, f"{t}.json")))
    r = raw["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    ix = pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)
    df = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")}, index=ix)
    adj = r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]
    df["adj"] = adj
    df = df.dropna(subset=["close"])
    df = df[~df.index.duplicated(keep="last")]
    f = (df.adj / df.close).fillna(1.0)
    for k in ("open", "high", "low"):
        df[k] = df[k] * f
    df["close"] = df["adj"]
    return df


def cash_series(idx):
    if LOADER:
        irx = yq("%5EIRX")["close"]
    else:
        irx = pd.read_parquet(os.path.join(ROOT, "data", "yahoo_IRX_1d.parquet"))["close"]
    irx.index = pd.to_datetime(irx.index)
    if irx.index.tz is not None:
        irx.index = irx.index.tz_localize(None)
    c = (irx / 100 / 252).reindex(idx.union(irx.index)).ffill().reindex(idx)
    return c.fillna(0.05 / 252)


def lev_real(t, idx, base_r, k, cash):
    """실제 레버리지/인버스 ETF 수익률, 없는 기간은 합성"""
    syn = k * base_r - (k - 1) * cash - (0.0095 / 252 if k > 0 else (0.0095 + 0.005 * abs(k)) / 252)
    if k < 0:
        syn = k * base_r + cash - (0.0095 + 0.005 * abs(k)) / 252
    if t is None:
        return syn
    s = yq(t)["close"].reindex(idx)
    real = s.pct_change()
    first = s.first_valid_index()
    return real.where(real.notna() & (idx > first), syn)


# ------------------------------------------------------------------ v10 보호장치(새 안정형)용: 미국 장 달력·FOMC 일정
def _easter(y):
    a, b, c = y % 19, y // 100, y % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    ll = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * ll) // 451
    return dt.date(y, (h + ll - 7 * m + 114) // 31, (h + ll - 7 * m + 114) % 31 + 1)


def _nth(y, mo, wd, n):
    f = dt.date(y, mo, 1)
    return f + dt.timedelta(days=(wd - f.weekday()) % 7 + 7 * (n - 1))


def _last(y, mo, wd):
    e = (dt.date(y, mo + 1, 1) if mo < 12 else dt.date(y + 1, 1, 1)) - dt.timedelta(days=1)
    return e - dt.timedelta(days=(e.weekday() - wd) % 7)


def _obs(d):
    return d - dt.timedelta(days=1) if d.weekday() == 5 else (d + dt.timedelta(days=1) if d.weekday() == 6 else d)


_hol = {}


def nyse_holidays(y):
    if y not in _hol:
        h = set()
        nd = dt.date(y, 1, 1)
        if nd.weekday() == 6:
            h.add(nd + dt.timedelta(days=1))
        elif nd.weekday() < 5:
            h.add(nd)
        h |= {_nth(y, 1, 0, 3), _nth(y, 2, 0, 3), _easter(y) - dt.timedelta(days=2), _last(y, 5, 0),
              _obs(dt.date(y, 7, 4)), _nth(y, 9, 0, 1), _nth(y, 11, 3, 4), _obs(dt.date(y, 12, 25))}
        if y >= 2022:
            h.add(_obs(dt.date(y, 6, 19)))
        _hol[y] = h
    return _hol[y]


def is_session(d):
    return d.weekday() < 5 and d not in nyse_holidays(d.year)


def next_session(d):
    d = d + dt.timedelta(days=1)
    while not is_session(d):
        d += dt.timedelta(days=1)
    return d


# FOMC 정례회의 결정 발표일 (연준 홈페이지, 1994~: 당일 발표 시작). 매년 말 다음 해 일정 추가 필요
FOMC = frozenset(dt.date.fromisoformat(x) for x in """
1994-02-04 1994-03-22 1994-05-17 1994-07-06 1994-08-16 1994-09-27 1994-11-15 1994-12-20 1995-02-01 1995-03-28 1995-05-23 1995-07-06
1995-08-22 1995-09-26 1995-11-15 1995-12-19 1996-01-31 1996-03-26 1996-05-21 1996-07-03 1996-08-20 1996-09-24 1996-11-13 1996-12-17
1997-02-05 1997-03-25 1997-05-20 1997-07-02 1997-08-19 1997-09-30 1997-11-12 1997-12-16 1998-02-04 1998-03-31 1998-05-19 1998-07-01
1998-08-18 1998-09-29 1998-11-17 1998-12-22 1999-02-03 1999-03-30 1999-05-18 1999-06-30 1999-08-24 1999-10-05 1999-11-16 1999-12-21
2000-02-02 2000-03-21 2000-05-16 2000-06-28 2000-08-22 2000-10-03 2000-11-15 2000-12-19 2001-01-31 2001-03-20 2001-05-15 2001-06-27
2001-08-21 2001-10-02 2001-11-06 2001-12-11 2002-01-30 2002-03-19 2002-05-07 2002-06-26 2002-08-13 2002-09-24 2002-11-06 2002-12-10
2003-01-29 2003-03-18 2003-05-06 2003-06-25 2003-08-12 2003-09-15 2003-09-16 2003-10-28 2003-12-09 2004-01-28 2004-03-16 2004-05-04
2004-06-30 2004-08-10 2004-09-21 2004-11-10 2004-12-14 2005-02-02 2005-03-22 2005-05-03 2005-06-30 2005-08-09 2005-09-20 2005-11-01
2005-12-13 2006-01-31 2006-03-28 2006-05-10 2006-06-29 2006-08-08 2006-09-20 2006-10-25 2006-12-12 2007-01-31 2007-03-21 2007-05-09
2007-06-28 2007-08-07 2007-09-18 2007-10-31 2007-12-11 2008-01-30 2008-03-18 2008-04-30 2008-06-25 2008-08-05 2008-09-16 2008-10-29
2008-12-16 2009-01-28 2009-03-18 2009-04-29 2009-06-24 2009-08-12 2009-09-23 2009-11-04 2009-12-16 2010-01-27 2010-03-16 2010-04-28
2010-06-23 2010-08-10 2010-09-21 2010-11-03 2010-12-14 2011-01-26 2011-03-15 2011-04-27 2011-06-22 2011-08-09 2011-09-21 2011-11-02
2011-12-13 2012-01-25 2012-03-13 2012-04-25 2012-06-20 2012-08-01 2012-09-13 2012-10-24 2012-12-12 2013-01-30 2013-03-20 2013-05-01
2013-06-19 2013-07-31 2013-09-18 2013-10-30 2013-12-18 2014-01-29 2014-03-19 2014-04-30 2014-06-18 2014-07-30 2014-09-17 2014-10-29
2014-12-17 2015-01-28 2015-03-18 2015-04-29 2015-06-17 2015-07-29 2015-09-17 2015-10-28 2015-12-16 2016-01-27 2016-03-16 2016-04-27
2016-06-15 2016-07-27 2016-09-21 2016-11-02 2016-12-14 2017-02-01 2017-03-15 2017-05-03 2017-06-14 2017-07-26 2017-09-20 2017-11-01
2017-12-13 2018-01-31 2018-03-21 2018-05-02 2018-06-13 2018-08-01 2018-09-26 2018-11-08 2018-12-19 2019-01-30 2019-03-20 2019-05-01
2019-06-19 2019-07-31 2019-09-18 2019-10-30 2019-12-11 2020-01-29 2020-04-29 2020-06-10 2020-07-29 2020-09-16 2020-11-05 2020-12-16
2021-01-27 2021-03-17 2021-04-28 2021-06-16 2021-07-28 2021-09-22 2021-11-03 2021-12-15 2022-01-26 2022-03-16 2022-05-04 2022-06-15
2022-07-27 2022-09-21 2022-11-02 2022-12-14 2023-02-01 2023-03-22 2023-05-03 2023-06-14 2023-07-26 2023-09-20 2023-11-01 2023-12-13
2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18
2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09
2027-01-27 2027-03-17 2027-04-28 2027-06-09 2027-07-28 2027-09-15 2027-10-27 2027-11-17""".split())
FOMC_LAST = max(FOMC)
_calc = {}


def _tom_day(n):
    """n이 월말 마지막 장 또는 월초 첫 3장인가"""
    if next_session(n).month != n.month:
        return True
    d, k = dt.date(n.year, n.month, 1), 0
    while d <= n:
        k += is_session(d)
        d += dt.timedelta(days=1)
    return k <= 3


def _santa_day(n):
    return (n.month == 12 and n.day >= 24) or (n.month == 1 and n.day <= 3)


def santa_flag(d):
    """v11: 다음 장이 산타랠리 구간(12/24~1/3)인가"""
    return _santa_day(next_session(pd.Timestamp(d).date()))


def cal_flags(d):
    """d 종가에 정하는 보유가 다음 장(월말·월초 / FOMC 발표일)에 걸리는가 -> (tom, fomc)"""
    d = pd.Timestamp(d).date()
    if d not in _calc:
        n = next_session(d)
        _calc[d] = (_tom_day(n), n in FOMC)
    return _calc[d]


V10 = dict(er=0.4, ext=1.2, ext_k=0.67, vol=1.5, vol_k=0.5, vts_k=0.5, rate=1.0, rate_k=0.5, rsi_rate=0.75, adx=20.0, floor=3.0, santa=False)
V11 = dict(V10, santa=True)     # v11: + 산타랠리(12/24~1/3) TQQQ 100%
V12 = dict(V11, spike=(10, 60, 1.65, 20, 0.5))   # v12: 상승장에서 10일 변동성 > 60일 x1.65 이고 20일선 아래면 TQQQ 절반
V13 = dict(V12, short_k=2.0)    # v13: 하락장 숏을 2배로 (봇은 PSQ 대신 2배 인버스 QID)
# v14: 하락장 RSI≤30이면 제한 없이 TQQQ 한 번에 100%(QID 정리) + 250일선 아래라도 8주선 위·12개월 수익>현금이면 상승장
V14_RUN = dict(gate_off=True, bear_full=True, kill_short=True, bm=dict(N=8, gate="mom"))
# v15: v14 + 반도체 약세(SMH/QQQ 60일 상대수익 하락폭이 과거 3년 상위 10%, 전날 값)면 상승장 TQQQ 현금
V15_RUN = dict(V14_RUN, semi=dict(q=0.9, win=756, n=60, k=0.0))
V14S_RUN = V15_RUN              # 예전 이름(검증 스크립트 호환)


def wma_live(P, N):
    """주봉 N주 이평 — 이번 주는 오늘 가격을 이번 주 종가로 계산 (주봉 차트에 그 순간 보이는 선)"""
    wk = P.index.to_period("W-FRI")
    W = P.groupby(wk).last()
    prev = W.shift(1).rolling(N - 1).sum().reindex(wk).to_numpy()
    return pd.Series((prev + P.to_numpy()) / N, index=P.index)


def overlays(m, ind, c=V10):
    """새 안정형 보호장치. 날짜 신호(월말·월초·FOMC) 말고는 전부 전날 종가까지의 정보만 사용"""
    idx = m["idx"]
    P, H, L = m["P"], m["H"], m["L"]
    lag = lambda x: x.shift(1).fillna(False).astype(bool)  # noqa: E731
    one = pd.Series(1.0, index=idx)
    er = (P - P.shift(20)).abs() / P.diff().abs().rolling(20).sum()
    c_er = lag((er > c["er"]) & (P.diff(20) < 0))                       # 카우프만 효율지수: 일직선 하락
    c_ext = lag(P > c["ext"] * P.rolling(200).mean())                  # 200일선 과열
    r = P.pct_change()
    c_vol = lag((r.rolling(20).std() > c["vol"] * r.rolling(100).std()) & (P > P.rolling(250).mean()))   # 변동성 급증
    c_vts = ((m["vix"] / m["vix3m"]).shift(1) > 1.0).fillna(False)       # VIX 기간구조 역전 (전날)
    tnx = m["tnx"].shift(1)
    rc = tnx - tnx.shift(126)                                            # 10년 금리 6개월 변화 (전날 기준)
    c_rate = (rc > c["rate"]).fillna(False)
    vt_mult = one.where(~c_ext, c["ext_k"]) * one.where(~c_vol, c["vol_k"]) * one.where(~c_vts, c["vts_k"]) * one.where(~c_rate, c["rate_k"])
    tom, fomc = m["tom_eve"].astype(bool), m["fomc_eve"].astype(bool)
    santa = m["santa_eve"].astype(bool) if (c.get("santa") and "santa_eve" in m) else pd.Series(False, index=idx)
    bull_floor = (tom | fomc | santa).astype(float) * c["floor"]
    reb_floor = (fomc | santa).astype(float) * c["floor"]
    reb_mult = one.where(~c_er, 0.0)
    pc = P.shift(1)
    tr = pd.concat([H - L, (H - pc).abs(), (L - pc).abs()], axis=1).max(axis=1)
    upm, dnm = H.diff(), -L.diff()
    pdm = upm.where((upm > dnm) & (upm > 0), 0.0)
    ndm = dnm.where((dnm > upm) & (dnm > 0), 0.0)
    a = 1 / 14
    atr = tr.ewm(alpha=a, adjust=False).mean()
    pdi = 100 * pdm.ewm(alpha=a, adjust=False).mean() / atr
    ndi = 100 * ndm.ewm(alpha=a, adjust=False).mean() / atr
    adx = (100 * (pdi - ndi).abs() / (pdi + ndi)).ewm(alpha=a, adjust=False).mean()
    short_ok = lag((adx > c["adx"]) & (ndi > pdi))                      # 와일더 ADX 하락추세 확인
    cum = np.expm1(np.log1p(m["cash"]).rolling(252).sum())
    absm = (P / P.shift(252) - 1) > cum                                 # 안토나치 12개월 절대모멘텀
    rsi_ok = (~ind["bear"]) | (absm & ~(rc > c["rsi_rate"]).fillna(False))
    spike = pd.Series(False, index=idx)
    if c.get("spike"):                              # v12: 단기 변동성 급등 + 20일선 이탈 (오늘 종가 기준, 계단이 종가별로 계산)
        ns, nl, kk, nma, _ = c["spike"]
        Pp = m["P"]; rr = Pp.pct_change()
        spike = ((rr.rolling(ns).std() > rr.rolling(nl).std() * kk) & (Pp < Pp.rolling(nma).mean())).fillna(False)
    mid = pd.Series(False, index=idx)
    if c.get("mid_k", 1.0) != 1.0:                  # v22: 중간선거 해 1~9월엔 상승장 롱을 mid_k배 (달력, 미국 대통령 4년 주기)
        mid = pd.Series((idx.year % 4 == 2) & (idx.month <= 9), index=idx)
    return dict(vt_mult=vt_mult, bull_floor=bull_floor, reb_mult=reb_mult, reb_floor=reb_floor, short_ok=short_ok, rsi_ok=rsi_ok,
                spike=spike, spike_mult=(c["spike"][4] if c.get("spike") else 1.0), mid=mid, mid_k=float(c.get("mid_k", 1.0)),
                short_mult=float(c.get("short_k", 1.0)),
                flags=dict(er=c_er, ext=c_ext, vol=c_vol, vts=c_vts, rate=c_rate, tom=tom, fomc=fomc, santa=santa, short_ok=short_ok, rsi_ok=rsi_ok,
                           spike=spike))


def market(name):
    """반환: dict(idx, P, H, L, r1, r2, r3, ri, hi3_ratio, dist_c, dist_v, cash)"""
    if name == "NDX":            # QQQ 1999~
        base = yq("QQQ")
        comp = yq("%5EIXIC")
        names = ("QLD", "TQQQ", "PSQ")
    elif name == "IXIC":         # 나스닥 종합지수 1993~ (레버리지 전부 합성)
        base = yq("%5EIXIC")
        comp = base
        names = (None, None, None)
    elif name == "SPX":          # SPY 1993~
        base = yq("SPY")
        comp = yq("%5EGSPC")
        names = ("SSO", "UPRO", "SH")
    else:
        raise ValueError(name)
    idx = base.index
    cash = cash_series(idx)
    r1 = base.close.pct_change().fillna(0)
    r2 = lev_real(names[0], idx, r1, 2, cash).fillna(0)
    r3 = lev_real(names[1], idx, r1, 3, cash).fillna(0)
    ri = lev_real(names[2], idx, r1, -1, cash).fillna(0)
    # 3배 상품 장중 고가/종가 비율: 실제 있으면 실제, 없으면 지수 고가로 계산
    prevc = base.close.shift(1)
    syn_hi = (1 + 3 * (base.high / prevc - 1)) / (1 + 3 * (base.close / prevc - 1))
    syn_lo = (1 + 3 * (base.low / prevc - 1)) / (1 + 3 * (base.close / prevc - 1))
    hi3, lo3 = syn_hi, syn_lo
    if names[1]:
        t3 = yq(names[1]).reindex(idx)
        hi3 = (t3.high / t3.close).where(t3.close.notna(), syn_hi)
        lo3 = (t3.low / t3.close).where(t3.close.notna(), syn_lo)
    cc = comp.reindex(idx)
    ext = {}
    for key, t in (("vix", "%5EVIX"), ("vix3m", "%5EVIX3M"), ("tnx", "%5ETNX")):
        try:
            s_ = yq(t)["close"]
        except Exception:  # noqa: BLE001
            s_ = pd.Series(dtype=float)
        ext[key] = s_.reindex(s_.index.union(idx)).ffill().reindex(idx)
    for key, t in (("smh", "SMH"), ("qqq", "QQQ")):      # v15: 반도체 약세(SMH/QQQ) 경보용
        try:
            ext[key] = yq(t)["close"].reindex(idx, method="ffill", limit=5)
        except Exception:  # noqa: BLE001
            ext[key] = pd.Series(np.nan, index=idx)
    fl = [cal_flags(d) for d in idx]
    return dict(name=name, idx=idx, P=base.close, H=base.high, L=base.low, r1=r1, r2=r2, r3=r3, ri=ri,
                hi3=hi3.fillna(1.0).clip(lower=1.0), lo3=lo3.fillna(1.0).clip(upper=1.0),
                dist_c=cc.close, dist_v=cc.volume, cash=cash, **ext,
                tom_eve=pd.Series([f[0] for f in fl], index=idx), fomc_eve=pd.Series([f[1] for f in fl], index=idx),
                santa_eve=pd.Series([santa_flag(d) for d in idx], index=idx))


DEFAULT = dict(vt=0.6, ma=250, floor=90.0, top=99.0, short=True, dist_k=6, dist_win=25, dist_thr=0.002, E=100.0, X=95.0,
               tstop=20, rsi=True, alloc=1.0, rsi_thr=30.0, tp=0.07, hyb_profit=0.03, hyb_frac=1.0, big=105.0, drop=2.0,
               fee=0.001, band=0.25, cash_interest=True, noise=0.0, seed=0, dist_lag=0, lag_all=0,
               rsi_stop=0.30, rsi_tstop=None, rsi_bull_only=False, rsi_flat_gap=0, rsi_flat_mode="all", exec_mode="close", instr="mix", rsi_exit="intraday", ovl=False,
               gate_off=False, bear_full=False, kill_short=False, bm=None, semi=None)


def indicators(m, p):
    """판단 시점 지표 (오늘 값에 noise 반영, 과거는 정확)"""
    P = m["P"]
    n = len(P)
    rng = np.random.default_rng(p["seed"])
    eps = rng.normal(0, p["noise"], n) if p["noise"] > 0 else np.zeros(n)
    Pn = P * (1 + eps)
    dP = Pn - P
    ma_l = P.rolling(p["ma"]).mean() + dP / p["ma"]
    ma10 = P.rolling(10).mean() + dP / 10
    ma5 = P.rolling(5).mean() + dP / 5
    r = P.pct_change()
    rn = Pn / P.shift(1) - 1
    s1 = r.rolling(20).sum() - r + rn
    s2 = (r ** 2).rolling(20).sum() - r ** 2 + rn ** 2
    rv = np.sqrt(((s2 - s1 ** 2 / 20) / 19).clip(lower=0)) * np.sqrt(252)
    d = P.diff()
    up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    dn_ = (Pn - P.shift(1))
    upn = up.shift(1) * 13 / 14 + dn_.clip(lower=0) / 14
    dnn = dn.shift(1) * 13 / 14 + (-dn_).clip(lower=0) / 14
    rsi = 100 - 100 / (1 + upn / dnn)
    bear = Pn < ma_l
    disp = Pn / ma10 * 100
    dc = m["dist_c"]
    dday = ((dc.pct_change() <= -p["dist_thr"]) & (m["dist_v"] > m["dist_v"].shift(1))).astype(float)
    cnt = dday.rolling(p["dist_win"]).sum()
    if p["dist_lag"]:
        cnt = cnt.shift(1)
    dist = cnt >= p["dist_k"]
    bear = bear.fillna(False)
    if p.get("bm"):        # v14: 250일선 아래라도 N주선 위 & 12개월 수익률 > 현금이면 상승장
        bm = p["bm"]
        above = (P > wma_live(P.dropna(), bm["N"]).reindex(P.index)).fillna(False).astype(bool)
        if bm.get("gate") == "mom":
            cum = np.expm1(np.log1p(m["cash"]).rolling(252).sum())
            above = above & ((P / P.shift(252) - 1) > cum).fillna(False)
        bear = bear.astype(bool) & ~above
    out = dict(Pn=Pn, bear=bear, disp=disp, rv=rv, rsi=rsi, dist=dist.fillna(False), ma5=ma5, ma10=ma10)
    sm = p.get("semi")
    if sm and "smh" in m:   # v15: 반도체가 QQQ보다 60일간 뒤처진 정도가 과거 3년 상위 10%면 경보 (전날 값 사용)
        ratio = m["smh"] / m["qqq"]
        feat = -(ratio / ratio.shift(sm.get("n", 60)) - 1)
        q = feat.rolling(sm.get("win", 756), min_periods=250).quantile(sm.get("q", 0.9))
        out["semi"] = ((feat >= q) & feat.notna() & q.notna()).shift(1, fill_value=False).astype(bool)
    return out


def main_target(ind, p, ov=None):
    bear, disp = ind["bear"], ind["disp"]
    up = (p["vt"] / ind["rv"]).clip(upper=3)
    long_ = (3 * ((p["top"] - disp) / (p["top"] - p["floor"])).clip(0, 1)).where(bear, 0)
    if ov is not None:
        up = np.maximum((up * ov["vt_mult"]).clip(upper=3), ov["bull_floor"]).clip(upper=3)
        long_ = np.maximum(long_ * ov["reb_mult"], ov["reb_floor"]).where(bear, 0)
    L = up.where(~bear, long_)
    if p["short"]:
        perm = (bear & ind["dist"]).to_numpy()
        sok = None if ov is None else ov["short_ok"].to_numpy()
        dd = disp.to_numpy()
        s = np.zeros(len(dd))
        on, ei, armed = False, 0, True
        for i in range(len(dd)):
            if on and (not perm[i] or dd[i] < p["X"] or i - ei >= p["tstop"]):
                on, armed = False, not (i - ei >= p["tstop"])
            if not on:
                if not armed and (dd[i] < p["X"] or not perm[i]):
                    armed = True
                if perm[i] and armed and dd[i] >= p["E"] and (sok is None or sok[i]):
                    on, ei = True, i
            s[i] = -1.0 if on else 0.0
        sp = pd.Series(s, index=disp.index)
        L = L.where(~pd.Series(perm, index=disp.index), (sp + long_).clip(-3, 3))
    L = L.clip(-3, 3).fillna(0).round(1)
    if ov is not None and "spike" in ov and ov.get("spike_mult", 1.0) != 1.0:     # v12: 상승장 롱만 줄임 (숏·하락장 반등은 그대로)
        cond = ov["spike"].reindex(L.index).fillna(False).to_numpy() & (L.to_numpy() > 0) & ~np.asarray(bear.to_numpy(), bool)
        L = pd.Series(np.where(cond, L.to_numpy() * ov["spike_mult"], L.to_numpy()), index=L.index).round(1)
    if ov is not None and ov.get("short_mult", 1.0) != 1.0:      # v13: 숏 깊이 (L<0 부분만)
        L = pd.Series(np.where(L.to_numpy() < 0, L.to_numpy() * ov["short_mult"], L.to_numpy()), index=L.index).clip(-3, 3).round(1)
    if p.get("semi") and "semi" in ind:
        c = ind["semi"].reindex(L.index).fillna(False).to_numpy().astype(bool) & (L.to_numpy() > 0) & ~np.asarray(bear.to_numpy(), bool)
        L = pd.Series(np.where(c, L.to_numpy() * p["semi"].get("k", 0.0), L.to_numpy()), index=L.index).round(1)
    if p.get("nx"):                                   # 밤 연구: 상승장 롱 한도·추가 감속
        nx = p["nx"]; Pv = ind["Pn"]; bb = np.asarray(bear.to_numpy(), bool); Lv = L.to_numpy().copy(); pos = (Lv > 0) & ~bb
        mult = np.ones(len(Lv))
        if nx.get("n50"):
            mult *= np.where((Pv < Pv.rolling(nx["n50"]).mean()).to_numpy(), nx.get("k50", 1.0), 1.0)
        if nx.get("dd"):
            mult *= np.where((Pv / Pv.rolling(252, min_periods=20).max() - 1 < -nx["dd"]).to_numpy(), nx.get("kdd", 1.0), 1.0)
        if nx.get("r20"):
            mult *= np.where((Pv / Pv.shift(nx.get("rn", 20)) - 1 < -nx["r20"]).to_numpy(), nx.get("kr", 1.0), 1.0)
        if nx.get("erb"):                              # 상승장 횡보(효율지수 낮음)면 줄이기
            n_ = nx.get("ern", 60); ch_ = (Pv - Pv.shift(n_)).abs(); pth = Pv.diff().abs().rolling(n_).sum()
            mult *= np.where(((ch_ / pth) < nx["erb"]).to_numpy(), nx.get("kerb", 1.0), 1.0)
        if nx.get("sl"):                               # 상승장인데 n일선이 내려가는 중이면 줄이기
            ma_ = Pv.rolling(nx["sl"]).mean()
            mult *= np.where((ma_ < ma_.shift(10)).to_numpy(), nx.get("ksl", 1.0), 1.0)
        Lv = np.where(pos, Lv * mult, Lv)
        if nx.get("cap"):
            Lv = np.where(pos, np.minimum(Lv, nx["cap"]), Lv)
        L = pd.Series(Lv, index=L.index).round(1)
    if ov is not None and ov.get("mid_k", 1.0) != 1.0:          # v22: 중간선거 해 1~9월 상승장 롱 줄이기
        c = ov["mid"].reindex(L.index).fillna(False).to_numpy().astype(bool) & (L.to_numpy() > 0) & ~np.asarray(bear.to_numpy(), bool)
        L = pd.Series(np.where(c, L.to_numpy() * ov["mid_k"], L.to_numpy()), index=L.index).round(1)
    return L


def bounce_signal(P, cfg):
    """v19 하락장 바닥 반등: 종가<250선 구간에서 최근 N일 최저 종가가 250선 대비 g 이내이고 종가 >= 최저×(1+u)면
    TQQQ 100%를 hold일 (종가 <= 최저면 정리). lag일 늦게 적용. 반환: 그날 종가 기준 목표가 TQQQ 100%인지 (bool 배열)"""
    u, N, g, hold, lag = cfg["u"], cfg["N"], cfg["g"], cfg["hold"], cfg.get("lag", 1)
    p = np.asarray(P, dtype=float); a = pd.Series(p).rolling(250).mean().to_numpy(); n = len(p)
    gpk = (pd.Series(p / a - 1).rolling(250, min_periods=1).max().to_numpy() if cfg.get("bubble") is not None else None)   # v21: 직전 1년 250선 대비 최고 이격
    s = np.zeros(n, dtype=bool); j = N; state = None
    while j < n:
        if state is None:
            lo_i = j - N + 1 + int(np.argmin(p[j - N + 1:j + 1])); lo = p[lo_i]
            ok = not np.isnan(a[lo_i]) and lo < a[lo_i] and p[j] >= lo * (1 + u) and lo_i < j and lo / a[lo_i] - 1 > g
            if ok and cfg.get("slope") is not None:       # 250일선 20일 기울기 >= slope (장기 추세가 꺾인 하락장은 제외)
                ok = j >= 20 and not np.isnan(a[j - 20]) and a[j] / a[j - 20] - 1 >= cfg["slope"]
            if ok and gpk is not None and gpk[j] > cfg["bubble"]:   # v21 거품 방지: 직전 1년에 250선 대비 +bubble 넘게 과열됐던 하락(닷컴형)은 반등 안 삼
                ok = False
            if ok:
                state = (j, lo)
        if state is not None:
            if j - state[0] >= hold or p[j] <= state[1]:
                state = None
            else:
                s[j] = True
        j += 1
    if lag:
        s = np.r_[np.zeros(lag, dtype=bool), s[:-lag]]
    return s


def run(m, **kw):
    p = dict(DEFAULT, **kw)
    ind = indicators(m, p)
    ov = overlays(m, ind, V10 if p["ovl"] is True else p["ovl"]) if p["ovl"] else None
    Lmain = main_target(ind, p, ov)
    rok = None if (ov is None or p["gate_off"]) else ov["rsi_ok"].to_numpy()     # v14: 하락장 RSI 매수 제한 해제
    bear_arr = ind["bear"].to_numpy().astype(bool)
    if p["lag_all"]:
        Lmain = Lmain.shift(p["lag_all"]).fillna(0)
    idx = m["idx"]
    n = len(idx)
    P = m["P"].to_numpy()
    H, Lw = m["H"].to_numpy(), m["L"].to_numpy()
    r1, r2, r3, ri = (m[k].to_numpy() for k in ("r1", "r2", "r3", "ri"))
    cv = m["cash"].to_numpy() if p["cash_interest"] else np.zeros(n)
    tv = np.cumprod(1 + r3)
    hi3 = m["hi3"].to_numpy()
    rsi = ind["rsi"].shift(p["lag_all"]).to_numpy() if p["lag_all"] else ind["rsi"].to_numpy()
    Pc = pd.Series(P, index=idx)
    S4 = Pc.rolling(4).sum().shift(1).to_numpy()
    S9 = Pc.rolling(9).sum().shift(1).to_numpy()
    ma5n, ma10n = ind["ma5"].to_numpy(), ind["ma10"].to_numpy()
    Pn = ind["Pn"].to_numpy()
    d10n = Pn / ma10n * 100
    bon = bounce_signal(P, p["bounce"]) if p.get("bounce") else None
    LM = Lmain.to_numpy()

    def tq_at(j, qp):
        return tv[j - 1] * (1 + 3 * (qp / P[j - 1] - 1))

    def mix_ret(L, j):
        if p["instr"] == "tqqq_cash" and L >= 0:
            return (L / 3) * r3[j] + (1 - L / 3) * cv[j]
        if L < 0:
            return -L * ri[j] + (1 + L) * cv[j]
        if L <= 1:
            return L * r1[j] + (1 - L) * cv[j]
        if L <= 2:
            return (2 - L) * r1[j] + (L - 1) * r2[j]
        return (3 - L) * r2[j] + (L - 2) * r3[j]

    gapd = np.r_[np.diff(idx.values).astype("timedelta64[D]").astype(int), 1]   # 다음 거래일까지 달력 일수
    flat_day = (gapd >= p["rsi_flat_gap"]) if p["rsi_flat_gap"] else np.zeros(n, bool)
    eq, curL = 1.0, 0.0
    out = np.empty(n)
    mod = None
    trades, n_rebal = [], 0
    for j in range(n):
        if j > 0:
            base = mix_ret(curL, j)
            if mod is not None:
                avg = len(mod["b"]) / np.sum(1 / np.array(mod["b"]))
                modL = 3 * p["alloc"] * len(mod["b"]) / 2 * mod["part"]
                ex = max(modL - max(curL, 0), 0) / 3
                if curL < 0:
                    ex = min(ex, 1 + curL)
                sold, px = 0.0, None
                if mod["part"] == 1.0 and p["rsi_exit"] == "close":
                    # 종가 기준 익절(LOC): 종가가 5일선 이상 & +3% 이상이면 전량, 또는 종가 +7% 이상
                    lvl = S4[j] / 4
                    if P[j] >= lvl and tv[j] >= avg * (1 + p["hyb_profit"]):
                        sold, px = p["hyb_frac"], tv[j]
                    elif tv[j] >= avg * (1 + p["tp"]):
                        sold, px = 1.0, tv[j]
                elif mod["part"] == 1.0:
                    lvl = S4[j] / 4
                    p5 = None
                    if H[j] >= lvl:
                        p5 = tq_at(j, lvl) if Lw[j] <= lvl else tq_at(j, Lw[j])
                    if p5 is not None and p5 >= avg * (1 + p["hyb_profit"]):
                        sold, px = p["hyb_frac"], p5
                    elif tv[j] * hi3[j] >= avg * (1 + p["tp"]):
                        sold, px = 1.0, max(avg * (1 + p["tp"]), tv[j - 1] * 0 + avg * (1 + p["tp"]))
                elif j > mod["fs"]:
                    if not mod["b10"] and P[j] > ma10n[j]:
                        mod["b10"], mod["pk"] = True, d10n[j]
                    elif mod["b10"]:
                        mod["pk"] = max(mod["pk"], d10n[j])
                        if mod["pk"] >= p["big"]:
                            if d10n[j] <= mod["pk"] - p["drop"]:
                                sold, px = 1.0, tv[j]
                        else:
                            l10 = S9[j] / 9
                            if Lw[j] <= l10:
                                sold, px = 1.0, tq_at(j, min(l10, H[j]))
                    if not sold and not mod["b10"] and Pn[j] < ma5n[j] and tv[j] >= avg:
                        sold, px = 1.0, tv[j]
                if not sold and p["rsi_stop"] is not None and tv[j] / avg - 1 <= -p["rsi_stop"]:
                    sold, px = 1.0, tv[j]
                if not sold and p["rsi_tstop"] is not None and j - mod["a"] >= p["rsi_tstop"]:
                    sold, px = 1.0, tv[j]
                if ex > 0:
                    rr = sold * (px / tv[j - 1] - 1) + (1 - sold) * r3[j] if sold else r3[j]
                    base += ex * (rr - cv[j])
                eq *= 1 + base
                if sold:
                    mod["real"] += mod["part"] * sold * (px / avg - 1 - p["fee"])
                    eq *= 1 - p["fee"] * ex * sold
                    if mod["part"] == 1.0 and sold < 1.0:
                        mod["part"], mod["fs"] = 1.0 - sold, j
                    else:
                        mod["part"] = 0.0
                    if mod["part"] == 0.0:
                        trades.append((mod["a"], j, mod["real"]))
                        mod = None
            else:
                eq *= 1 + base
        if mod is not None and flat_day[j] and p["rsi_flat_mode"] != "nobuy" and (
                p["rsi_flat_mode"] == "all" or tv[j] >= len(mod["b"]) / np.sum(1 / np.array(mod["b"]))):   # 다음 날 쉬면 종가 정리
            avg = len(mod["b"]) / np.sum(1 / np.array(mod["b"]))
            exn = max(3 * p["alloc"] * len(mod["b"]) / 2 * mod["part"] - max(curL, 0), 0) / 3
            mod["real"] += mod["part"] * (tv[j] / avg - 1 - p["fee"])
            eq *= 1 - p["fee"] * exn
            trades.append((mod["a"], j, mod["real"]))
            mod = None
        bull_ok = ((not p["rsi_bull_only"]) or (not ind["bear"].iloc[j])) and not flat_day[j]
        if p["rsi"] and bull_ok and (rok is None or rok[j]) and not np.isnan(rsi[j]) and rsi[j] <= p["rsi_thr"] and (mod is None or (len(mod["b"]) < 2 and mod["part"] == 1.0)):
            if mod is None:
                mod = dict(b=[], part=1.0, b10=False, pk=0.0, fs=None, real=0.0, a=j, bear=bool(bear_arr[j]))
            mod["b"].append(tv[j])
            eq *= 1 - p["fee"] * p["alloc"] / 2
            if p["bear_full"] and bear_arr[j] and len(mod["b"]) < 2:      # v14: 하락장이면 한 번에 100%
                mod["b"].append(tv[j])
                eq *= 1 - p["fee"] * p["alloc"] / 2
        Lt = LM[j]
        if p["kill_short"] and mod is not None and mod.get("bear") and Lt < 0:   # v14: 하락장 RSI 매수 중이면 숏 정리
            Lt = 0.0
        if bon is not None and bon[j]:          # v19: 바닥 반등 구간이면 TQQQ 100%
            Lt = 3.0
        if p["exec_mode"] == "loc_cash" and j > 0:
            # 주문 가능 금액 제약: 어제 종가 기준 현금으로만 새로 살 수 있음 (같은 종가에 판 돈으로는 못 삼)
            if (Lt > 0 and curL < 0) or (Lt < 0 and curL > 0):
                Lt = 0.0                                  # 오늘은 반대 포지션 정리만, 새 방향은 다음 날
            elif Lt < curL <= 0:
                modw = 0.0 if mod is None else min(max(3 * p["alloc"] * len(mod["b"]) / 2 * mod["part"] / 3, 0), 1 + curL)
                cash_w = max(1 + curL - modw, 0)
                Lt = max(Lt, curL - cash_w)
        if p["exec_mode"] in ("loc_only", "loc_cash") and j > 0 and (abs(Lt - curL) >= p["band"] or (Lt == 0 and curL != 0)):
            # LOC로 가능한 것만 당일: 떨어진 날 늘리기 / 오른 날 줄이기. 나머지는 오늘 못 하고 내일 다시 판단
            up_day = r1[j] > 0
            if (Lt > curL and up_day) or (Lt < curL and not up_day):
                out[j] = eq
                continue
        if abs(Lt - curL) >= p["band"] or (Lt == 0 and curL != 0):
            if p["instr"] == "tqqq_cash":     # 실제 매매 금액 비중 = TQQQ 비중 변화 + PSQ 비중 변화
                turn = abs(max(Lt, 0) - max(curL, 0)) / 3 + abs(max(-Lt, 0) - max(-curL, 0))
            else:
                turn = abs(Lt - curL)
            eq *= 1 - p["fee"] * turn
            curL = Lt
            n_rebal += 1
        out[j] = eq
    final = dict(curL=curL, eq=eq, tv_last=tv[-1], P_last=P[-1],
                 mod=None if mod is None else dict(nb=len(mod["b"]), part=mod["part"], avg_tv=len(mod["b"]) / np.sum(1 / np.array(mod["b"])),
                                                   a=mod["a"], buys_tv=list(mod["b"])),
                 S4=Pc.iloc[-4:].sum(), rsi=rsi[-1], bear=bool(ind["bear"].iloc[-1]), disp=float(ind["disp"].iloc[-1]),
                 rv=float(ind["rv"].iloc[-1]), dist=bool(ind["dist"].iloc[-1]), Lm=float(LM[-1]),
                 ovl=None if ov is None else {k: bool(v.iloc[-1]) for k, v in ov["flags"].items()},
                 semi=bool(ind["semi"].iloc[-1]) if "semi" in ind else False)
    return pd.Series(out, index=idx), dict(trades=trades, n_rebal=n_rebal, Lmain=Lmain, final=final, ind=ind)


def stats(eq, start, end=None):
    e = eq[(eq.index >= start) & ((eq.index <= end) if end else True)]
    e = e / e.iloc[0]
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    mo = e.resample("ME").last().pct_change().dropna()
    return dict(연복리=(e.iloc[-1] ** (1 / yrs) - 1) * 100 if e.iloc[-1] > 0 else -100, 낙폭=(e / e.cummax() - 1).min() * 100,
                월평균=mo.mean() * 100, 월승률=(mo > 0).mean() * 100)


def after_tax(eq, start, capital=2e7, rate=0.22, ded=2.5e6):
    """매년 연간 이익(대부분 실현된다고 가정)에 공제 후 22% 과세 -> 세후 연복리"""
    e = eq[eq.index >= start]
    e = e / e.iloc[0]
    ye = e.resample("YE").last()
    vals = np.r_[1.0, ye.to_numpy()]
    bal = capital
    for i in range(1, len(vals)):
        g = bal * (vals[i] / vals[i - 1] - 1)
        bal += g - (max(g - ded, 0) * rate if g > 0 else 0)
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    return ((bal / capital) ** (1 / yrs) - 1) * 100, bal
