#!/usr/bin/env python3
"""나스닥 전략 주문표 봇 v2 — 평일 한국시간 10:00부터(v21_3: 내 평단 표시; v21_2: 미국 장 데이터가 다 들어온 첫 시각, 30분마다 확인; v21_1은 10:00 한 번, 전엔 17:00) '오늘 밤 걸어 둘 LOC 주문표'를 텔레그램으로 보냄.

전략(확정): QQQ 종가 신호, 실행은 TQQQ(+현금)·PSQ. 주문은 전부 LOC(장 마감 지정가) — 체결가 = 공식 종가 = 백테스트 가격
 상승장(QQQ >= 250일선): 레버리지 = 60% / 20일 변동성 (최대 3배)
 하락장: 10일 이격도 99->90 에 비례해 반등 롱 0->3배
 숏: 하락장 & 분배일(25일 중 6일+) & 이격도 >= 100 -> PSQ 1배 / 정리: 250일선 회복·분배일 감소·20일·이격도 < 95
 SOXL(v8): SOXX RSI14 <= 32/27/23 -> SOXL 1:1:2 LOC 매수, 평단 +7% 장중 지정가 매도 (v10: 현금은 나스닥 먼저, 문턱 20% 이내일 때만)
 v10 보호장치(새 안정형): 효율지수 반등필터·200일선 과열·변동성 급증·VIX 역전·금리 급등·월말월초/FOMC 100%·숏 ADX 확인·하락장 RSI 제한 (final_engine.overlays)
 v11: + 산타랠리(다음 장이 12/24~1/3이면 상승장 TQQQ 100%, 하락장 반등 100%) / v10_1: 연말 절세 신호(표시·계산만)
 v12: + 상승장에서 10일 변동성 > 60일 변동성 x1.65 이고 QQQ < 20일선이면 TQQQ 절반 (종가 기준, 계단에 반영)
 v13: 하락장 숏을 2배로 — PSQ(−1배) 대신 QID(−2배) 100% (같은 숏 크기를 절반 현금으로)
 v14: 하락장 RSI≤30이면 제한 없이 TQQQ 한 번에 100%(QID 정리) + 250일선 아래라도 8주선 위·12개월 모멘텀+면 상승장
 v15: v14 + 반도체 약세(SMH가 QQQ보다 60일간 뒤처진 정도가 과거 3년 상위 10%)면 상승장 TQQQ 현금
 RSI: 종가 RSI14 <= 30 -> TQQQ 절반씩 2회 (v14: 하락장은 한 번에 100%) / 매도(전부 종가): 5일선 위 마감 & +3% 이상 전량, +7% 이상 전량, -30% 손절
 내일 종가가 얼마든 엔진이 원하는 보유가 되도록 '가격별 LOC 계단'을 미리 걸어 둠(실제 보유 기준으로 계산 -> 어긋나도 다음 날 자동 수렴)
실행 백테스트(bot/exec_bt.py)는 이 파일의 함수(grid_targets·build_orders·apply_fills)를 그대로 호출함.
"""
import argparse
import datetime as dt
import json
import math
import os
import re
import sys
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

HOME = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HOME)
sys.path.insert(0, os.path.join(os.path.dirname(HOME), "src"))
import final_engine as E  # noqa: E402

SDIR = os.environ.get("NASDAQ_STATE_DIR", HOME)
STATE = os.path.join(SDIR, "nasdaq_state.json")
SYNC = os.path.join(SDIR, "nasdaq_sync.json")
LOG = os.path.join(SDIR, "nasdaq_log.csv")
LAST_TXT = os.path.join(SDIR, "nasdaq_last.txt")
LAST_PNG = os.path.join(SDIR, "nasdaq_last.png")
LOCK = os.path.join(SDIR, "nasdaq.lock")
SENT = os.path.join(SDIR, "nasdaq_sent.json")   # v21_2: 오늘 밤 장 주문표를 보냈는지(데이터 다 들어온 판인지) 기록
CAPITAL_KRW = float(os.environ.get("NASDAQ_CAPITAL_KRW", "20000000"))
PARAMS = dict(instr="tqqq_cash", exec_mode="loc_cash", dist_lag=1, rsi_exit="close", ovl=E.V13, **E.V15_RUN)   # v15: v13 + 하락장 RSI 100% + 8주선 복귀(v14) + 반도체 약세 현금
BOUNCE = dict(u=0.10, N=20, g=-0.20, hold=40, lag=1, slope=-0.005, bubble=0.40)   # v20: 하락장 바닥 반등 — 20일 최저가가 250선 아래(−20% 이내)이고 250일선 20일 기울기 >= −0.5%일 때, 종가 >= 최저×1.10이면 다음 날부터 TQQQ 100% 40일 (종가 <= 최저면 끝). v21: 직전 1년에 250선 대비 +40% 넘게 과열됐던 하락(닷컴형 거품 붕괴)은 제외
PARAMS = dict(PARAMS, bounce=BOUNCE)
MID_K = float(os.environ.get("NASDAQ_MID_K", "1.0"))   # v22 시험용: 중간선거 해 규칙 (1.0이면 끔)
OVL22 = dict(E.V13, rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6, spike=tuple(E.V13["spike"][:4]) + (0.4,))   # v22: 보호장치 숫자 조정(후보 D)
if MID_K != 1.0: OVL22["mid_k"] = MID_K
PARAMS = dict(PARAMS, ovl=OVL22)
PARAMS = dict(PARAMS, bear_full=False, gate_off=False)   # v22: 하락장 RSI 매수 v13식(12개월 수익>현금일 때만, 두 번에 나눠)
WINDOW = 900            # 주문표 계산 때 최근 900거래일만 사용(전체 이력과 결과 동일 확인, 속도용)
FEE = 0.001             # 토스 해외주식 수수료 0.1%
SEC = 0.0000206         # 미국 SEC 수수료(매도만) $20.60 / 100만 달러 (2026.4.4~)
FORCE = dict(tb=1.30, ts=0.70, pb=1.25, ps=0.80)   # '무조건' 주문 지정가 배수(전날 종가 대비)
FORCE_NARROW = dict(tb=1.10, ts=0.90, pb=1.10, ps=0.90)   # 토스가 먼 지정가를 거부할 때('좁게' 명령)
FRAC = 0.15             # 자잘한 계단 묶기 기준(최대 보유 대비)
SHORT, SHORT_K = "QID", 2.0      # v13: 하락장 숏은 2배 인버스 QID (v12까지 PSQ 1배)
LIVE = False


# ------------------------------------------------------------------ 미국 장 달력 (NYSE)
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


def now_et():
    from zoneinfo import ZoneInfo
    return dt.datetime.now(ZoneInfo("America/New_York"))


def last_done_session(t=None):
    """t(뉴욕 시각) 기준으로 종가까지 끝난 마지막 정규장 날짜 (16:10 이후면 그날)"""
    t = t or now_et()
    d = t.date()
    if is_session(d) and t.time() >= dt.time(16, 10):
        return d
    d -= dt.timedelta(days=1)
    while not is_session(d):
        d -= dt.timedelta(days=1)
    return d


def tonight_session(t):
    """한국 사용자 기준 '오늘 밤' 미국 장 날짜: 뉴욕 16:00 전이면 그날, 지나면 다음 날 (한국 오전에 돌려도 맞게)"""
    return t.date() if t.time() < dt.time(16, 0) else t.date() + dt.timedelta(days=1)


def next_session(d):
    d = d + dt.timedelta(days=1)
    while not is_session(d):
        d += dt.timedelta(days=1)
    return d


# ------------------------------------------------------------------ 데이터
def http_json(url, tries=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(5 * (i + 1))
    raise RuntimeError(f"데이터 요청 실패 {url.split('?')[0]}: {last!r}")


_cache = {}


def _trim(j, upto):
    """장중·미완성 봉 제거: upto(뉴욕 날짜)보다 뒤 봉은 버림"""
    r = j["chart"]["result"][0]
    ts = r.get("timestamp") or []
    from zoneinfo import ZoneInfo
    ny = ZoneInfo("America/New_York")
    n = sum(1 for t in ts if dt.datetime.fromtimestamp(t, ny).date() <= upto)
    if n == len(ts):
        return j
    r["timestamp"] = ts[:n]
    for q in r["indicators"].get("quote", []):
        for k in list(q):
            q[k] = q[k][:n]
    for q in r["indicators"].get("adjclose", []):
        for k in list(q):
            q[k] = q[k][:n]
    return j


def live_loader(t):
    if t not in _cache:
        p1, p2 = 915148800, int(time.time()) + 86400
        j = http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1={p1}&period2={p2}&interval=1d&events=div%2Csplit")
        if "KRW" not in t:
            j = _trim(j, last_done_session())
        _cache[t] = j
    return _cache[t]


def raw_close(t):
    r = (E.LOADER or (lambda x: json.load(open(os.path.join(E.Y, f"{x}.json")))))(t)["chart"]["result"][0]
    ix = pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({"close": q["close"], "high": q["high"], "low": q["low"]}, index=ix).dropna()
    return df[~df.index.duplicated(keep="last")]


def raw_ohlc(t):
    """시가·고가·저가·종가 (분할 수정, 배당 미수정). 종가 없는 날은 뺌, 시가·고가 빈칸은 종가로"""
    r = (E.LOADER or (lambda x: json.load(open(os.path.join(E.Y, f"{x}.json")))))(t)["chart"]["result"][0]
    ix = pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)
    q = r["indicators"]["quote"][0]
    df = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=ix, dtype=float).dropna(subset=["close"])
    for k in ("open", "high", "low"):
        df[k] = df[k].fillna(df["close"])
    return df[~df.index.duplicated(keep="last")]


def adj_close(t):
    r = (E.LOADER or (lambda x: json.load(open(os.path.join(E.Y, f"{x}.json")))))(t)["chart"]["result"][0]
    ix = pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)
    s_ = pd.Series(r["indicators"]["adjclose"][0]["adjclose"], index=ix, dtype=float).dropna()
    return s_[~s_.index.duplicated(keep="last")]


def slice_market(m, k):
    """처음 k행만 (k = 마지막으로 포함할 행 + 1)"""
    out = dict(m)
    for key, v in m.items():
        if isinstance(v, pd.Series):
            out[key] = v.iloc[:k]
    out["idx"] = m["idx"][:k]
    return out


def window(m, n=WINDOW):
    k = len(m["idx"])
    out = dict(m)
    for key, v in m.items():
        if isinstance(v, pd.Series):
            out[key] = v.iloc[max(0, k - n):]
    out["idx"] = m["idx"][max(0, k - n):]
    return out


# ------------------------------------------------------------------ 전략 상태 -> 비중 (검증 완료 코드, 변경 없음)
def weights(final, alloc=1.0):
    L = final["curL"]
    modL = 0.0 if final["mod"] is None else 3 * alloc * final["mod"]["nb"] / 2 * final["mod"]["part"]
    if L >= 0:
        return max(L, modL) / 3, 0.0
    pw = -L / SHORT_K
    return min(modL / 3, 1 - pw), pw


def append_day(m, P_raw, q_raw_last):
    m2 = dict(m)
    nxt = pd.Timestamp(E.next_session(m["idx"][-1].date()))       # v10: 실제 다음 장 날짜(휴장 반영)
    f = m["P"].iloc[-1] / q_raw_last
    Pa = P_raw * f
    r1 = Pa / m["P"].iloc[-1] - 1
    c = m["cash"].iloc[-1]
    # RSI 익절·손절도 전부 종가 기준(LOC) -> 가상 하루 = 종가 P 하나로 충분
    add = dict(P=Pa, H=Pa, L=Pa, r1=r1, r2=2 * r1 - c, r3=3 * r1 - 2 * c - 0.0095 / 252, ri=-r1 + c - 0.0145 / 252,
               hi3=1.0, lo3=1.0, dist_c=m["dist_c"].iloc[-1], dist_v=m["dist_v"].iloc[-1], cash=c)
    if "tom_eve" in m:                                             # v10 신호: 외부 값은 전날 것만 쓰므로 마지막 값 복사, 달력은 계산
        tf, ff = E.cal_flags(nxt)
        add.update(vix=m["vix"].iloc[-1], vix3m=m["vix3m"].iloc[-1], tnx=m["tnx"].iloc[-1], tom_eve=tf, fomc_eve=ff)
        if "smh" in m:                                             # v14 반도체 경보: 전날 값만 쓰므로 마지막 값 복사
            add.update(smh=m["smh"].iloc[-1], qqq=m["qqq"].iloc[-1])
        if "santa_eve" in m:
            add["santa_eve"] = E.santa_flag(nxt)
    for key, v in add.items():
        m2[key] = pd.concat([m[key], pd.Series([v], index=[nxt])])
    m2["idx"] = m["idx"].append(pd.DatetimeIndex([nxt]))
    return m2


def _pava_dec(y, w):
    """가중 단조(비증가) 회귀: x 오름차순 y -> 비증가 근사"""
    blocks = []   # [합(wy), 합(w), 개수]
    for yi, wi in zip(y, w):
        blocks.append([yi * wi, wi, 1])
        while len(blocks) > 1 and blocks[-2][0] / blocks[-2][1] < blocks[-1][0] / blocks[-1][1]:
            a = blocks.pop()
            blocks[-1][0] += a[0]
            blocks[-1][1] += a[1]
            blocks[-1][2] += a[2]
    out = []
    for sw, ww, c in blocks:
        out += [sw / ww] * c
    return np.array(out)


def bounce_info(P):
    """v19: 오늘 종가까지로 본 바닥 반등 상태 (주문표 글 표시용 — 목표 비중 계산은 엔진이 함). on=오늘 밤 목표 TQQQ 100%"""
    cfg = PARAMS.get("bounce")
    if not cfg:
        return None
    r0 = E.bounce_signal(P, dict(cfg, lag=0))
    if not r0[-1]:
        return dict(on=False)
    k = len(r0) - 1
    while k > 0 and r0[k - 1]:
        k -= 1
    lo = float(np.min(P[k - cfg["N"] + 1:k + 1]))
    return dict(on=True, day=len(r0) - k, hold=cfg["hold"], lo_ratio=lo / float(P[-1]))


def grid_targets(m):
    """전날까지 데이터 m으로, 내일 QQQ 종가가 (1+x)배일 때 엔진 목표 비중 tw(TQQQ)·pw(PSQ)"""
    mp = window(m)
    _, ib = E.run(mp, **PARAMS)
    q_adj = float(mp["P"].iloc[-1])
    cache = {}

    def tgt(x):
        key = round(x, 6)
        if key not in cache:
            _, info = E.run(append_day(mp, q_adj * (1 + x), q_adj), **PARAMS)
            tw, pw = weights(info["final"])
            cache[key] = (round(tw, 4), round(pw, 4))
        return cache[key]
    xs = sorted(set([x / 1000 for x in range(-200, 201, 5)] + [-1e-5, 1e-5]))
    for x in xs:
        tgt(x)
    for a, b in zip(xs[:-1], xs[1:]):
        if cache[round(a, 6)] != cache[round(b, 6)]:
            lo, hi = a, b
            for _ in range(5):
                mid = (lo + hi) / 2
                if tgt(mid) == cache[round(a, 6)]:
                    lo = mid
                else:
                    hi = mid
    f = ib["final"]
    ovl = None
    if PARAMS.get("ovl"):
        ma = append_day(mp, q_adj, q_adj)
        ia = E.indicators(ma, dict(E.DEFAULT, **PARAMS))
        ov = E.overlays(ma, ia, E.V10 if PARAMS["ovl"] is True else PARAMS["ovl"])
        ovl = {k: bool(v.iloc[-1]) for k, v in ov["flags"].items()}
        ovl["semi"] = bool(ia["semi"].iloc[-1]) if "semi" in ia else False      # v15: 오늘 밤 계단에 적용되는 반도체 경보
    return dict(ovl=ovl, x=np.array(sorted(cache)), tw=np.array([cache[c][0] for c in sorted(cache)]), pw=np.array([cache[c][1] for c in sorted(cache)]),
                rv=float(f["rv"]), mod=f["mod"], tv_last=float(f["tv_last"]), S4=float(f["S4"]), q_adj=q_adj, curL=float(f["curL"]), final=f,
                bz=bounce_info(mp["P"].to_numpy()))


def group_small(raw, q0, mx_t, mx_p, frac=0.05):
    """자잘한 주문(최대 보유의 5% 미만)은 바로 다음(종가에서 더 먼) 큰 주문에 합침 -> 주문 개수 줄이기"""
    out = []
    for tk, side in sorted(set((o[0], o[1]) for o in raw)):
        os_ = sorted([o for o in raw if o[0] == tk and o[1] == side], key=lambda o: abs(o[4] / q0 - 1))
        thr = max(2, int(frac * (mx_t if tk == "TQQQ" else mx_p)))
        pend = 0
        for o in os_:
            if o[2] + pend >= thr:
                out.append((o[0], o[1], o[2] + pend, o[3], o[4]))
                pend = 0
            else:
                pend += o[2]
        if pend:
            if out and out[-1][0] == tk and out[-1][1] == side:
                t_ = out[-1]
                out[-1] = (t_[0], t_[1], t_[2] + pend, t_[3], t_[4])
            else:
                o = os_[-1]
                out.append((o[0], o[1], pend, o[3], o[4]))
    return out


def _phi(z):
    return 0.5 * (1 + math.erf(z / math.sqrt(2)))


def _one_side(cands, q0, sig):
    """같은 종목에 매수·매도가 같이 있으면 체결 확률이 높은 쪽만 남김 (토스가 동시 주문을 막을 때용)"""
    out = []
    for tk in ("TQQQ", SHORT):
        b = [o for o in cands if o[0] == tk and "매수" in o[1]]
        s = [o for o in cands if o[0] == tk and "매도" in o[1]]
        if b and s:
            xb = [o[4] / q0 - 1 for o in b if o[4] is not None]
            xs = [o[4] / q0 - 1 for o in s if o[4] is not None]
            if tk == "TQQQ":      # TQQQ 매수는 QQQ가 낮을 때, 매도는 높을 때
                pb = 1.0 if len(xb) < len(b) else _phi(max(xb) / sig)
                ps = 1.0 if len(xs) < len(s) else 1 - _phi(min(xs) / sig)
            else:                 # PSQ 매수는 QQQ가 높을 때, 매도는 낮을 때
                pb = 1.0 if len(xb) < len(b) else 1 - _phi(min(xb) / sig)
                ps = 1.0 if len(xs) < len(s) else _phi(max(xs) / sig)
            out += b if pb >= ps else s
        else:
            out += b + s
    return out


def _step_fit(y, w, k):
    """단조 목표 y(격자별 주식 수)를 계단 k칸 이하로 근사: 확률 가중 제곱오차 최소(구간 나누기 DP). 반환: 격자별 계단 값"""
    n = len(y)
    k = max(1, min(k, n))
    W = np.r_[0.0, np.cumsum(w)]
    WY = np.r_[0.0, np.cumsum(w * y)]
    WYY = np.r_[0.0, np.cumsum(w * y * y)]
    i = np.arange(n + 1)[:, None]
    j = np.arange(n + 1)[None, :]
    sw = W[j] - W[i]
    with np.errstate(divide="ignore", invalid="ignore"):
        C = (WYY[j] - WYY[i]) - (WY[j] - WY[i]) ** 2 / sw
    C = np.where(j > i, np.maximum(C, 0.0), np.inf)
    D = np.full(n + 1, np.inf)
    D[0] = 0.0
    back = []
    for _ in range(k):
        M = D[:, None] + C
        a = np.argmin(M, axis=0)
        D = M[a, np.arange(n + 1)]
        back.append(a)
    # 끝(n)에서 되짚기: 가장 좋은 칸 수(<= k) 선택은 마지막 단계 값으로(칸이 많을수록 오차 작거나 같음)
    cuts, e = [n], n
    for a in reversed(back):
        s_ = a[e]
        cuts.append(s_)
        e = s_
        if e == 0:
            break
    cuts = sorted(set(cuts))
    h = np.empty(n)
    for s_, e_ in zip(cuts[:-1], cuts[1:]):
        h[s_:e_] = (WY[e_] - WY[s_]) / (W[e_] - W[s_]) if W[e_] > W[s_] else y[s_]
    return h


def build_orders(g, ht, hp, cash, q0, t0, s0, frac=FRAC, force_mult=FORCE, sides="both", fee=FEE, method="dp", kt=4, kp=3, snap=0.05, wmode="t3", cashcap=True, other=0.0):
    """실제 보유(ht, hp 주식 수, cash 달러) 기준 오늘 밤 LOC 주문표.
    반환: [(종목, 'LOC 매수'/'LOC 매도', 수량, 지정가, QQQ 기준가 또는 None(무조건))]"""
    x = g["x"]
    T = t0 * (1 + 3 * x)
    S = s0 * (1 - SHORT_K * x)
    eqP = cash + other + ht * T + hp * S          # other: v11 TMF·SOXL(기본) 평가액 (계단 크기엔 포함, 매수 가능 현금엔 미포함)
    yt = g["tw"] * eqP / T
    yp = g["pw"] * eqP / S
    sig = max(g["rv"], 0.12) / np.sqrt(252)
    if wmode == "normal":
        w = (np.exp(-0.5 * (x / sig) ** 2) + 1e-6) * np.gradient(x)
    elif wmode == "t3":          # 꼬리 두꺼운 분포(자유도 3): 폭락·폭등 날 계단도 정확히
        w = (1 + (x / sig) ** 2 / 3) ** -2 * np.gradient(x)
    else:                        # "flat": 모든 가격 똑같이
        w = np.gradient(x) + 0 * x
    if method == "pava":         # 진단용: 격자 그대로(묶지 않음)
        st = np.floor(_pava_dec(yt, w))
        sp = np.floor(_pava_dec(yp[::-1], w[::-1])[::-1])
        raw_only = True
    else:
        raw_only = False
    if method == "dp":
        # 계단을 최대 kt(TQQQ)·kp(PSQ)칸으로: 내일 종가 확률 x 금액 오차가 가장 작은 모양 -> 주문 수 = 칸 경계 수
        mt = _pava_dec(yt, w)
        mp = _pava_dec(yp[::-1], w[::-1])[::-1]
        st = np.floor(_step_fit(mt, w * T ** 2, kt))
        sp = np.floor(_step_fit(mp, w * S ** 2, kp)) if mp.max() > 0 else np.zeros_like(mp)
        if snap > 0:      # 지금 보유와 차이가 계좌의 snap 미만인 칸은 '그대로 보유' (자잘한 매일 매매 방지, 단조성 유지됨)
            eq0 = cash + other + ht * t0 + hp * s0
            st = np.where(np.abs(st - ht) * t0 < snap * eq0, ht, st)
            sp = np.where((np.abs(sp - hp) * s0 < snap * eq0) & (sp > 0), hp, sp)   # v18: 숏 목표 0이면 5% 미만 잔여도 전량 정리
    elif method != "pava":
        st = np.floor(_pava_dec(yt, w))
        sp = np.floor(_pava_dec(yp[::-1], w[::-1])[::-1])
    raw = []
    # 계단 기준 보유: 양 끝 보정 주문이 먼저 체결된다고 보고 그 범위 안으로 맞춤
    ht_b = min(max(ht, st[-1]), st[0])
    hp_b = min(max(hp, sp[0]), sp[-1])
    for i in range(len(x) - 1):
        mid = (x[i] + x[i + 1]) / 2
        Tm, Sm, Pm = t0 * (1 + 3 * mid), s0 * (1 - SHORT_K * mid), q0 * (1 + mid)   # v17: 숏 지정가도 2배(QID) 식 (v16까지 1배 식이라 QQQ 기준의 절반에서 체결)
        if st[i] != st[i + 1]:
            hi_, lo_ = st[i], st[i + 1]
            if lo_ >= ht_b:
                raw.append(("TQQQ", "LOC 매수", hi_ - lo_, Tm, Pm))
            elif hi_ <= ht_b:
                raw.append(("TQQQ", "LOC 매도", hi_ - lo_, Tm, Pm))
            else:
                raw.append(("TQQQ", "LOC 매수", hi_ - ht_b, Tm, Pm))
                raw.append(("TQQQ", "LOC 매도", ht_b - lo_, Tm, Pm))
        if sp[i] != sp[i + 1]:
            hi_, lo_ = sp[i + 1], sp[i]
            if lo_ >= hp_b:
                raw.append((SHORT, "LOC 매수", hi_ - lo_, Sm, Pm))
            elif hi_ <= hp_b:
                raw.append((SHORT, "LOC 매도", hi_ - lo_, Sm, Pm))
            else:
                raw.append((SHORT, "LOC 매수", hi_ - hp_b, Sm, Pm))
                raw.append((SHORT, "LOC 매도", hp_b - lo_, Sm, Pm))
    # 가격과 상관없이 맞춰야 하는 부분(계단 양 끝이 지금 보유와 다를 때) -> 넉넉한 지정가 LOC = 사실상 종가 체결
    fm = force_mult
    force = []
    if st[-1] > ht:
        force.append(("TQQQ", "LOC 매수", st[-1] - ht, np.floor(t0 * fm["tb"] * 100) / 100, None))
    if st[0] < ht:
        force.append(("TQQQ", "LOC 매도", ht - st[0], np.ceil(t0 * fm["ts"] * 100) / 100, None))
    if sp[0] > hp:
        force.append((SHORT, "LOC 매수", sp[0] - hp, np.floor(s0 * fm["pb"] * 100) / 100, None))
    if sp[-1] < hp:
        force.append((SHORT, "LOC 매도", hp - sp[-1], np.ceil(s0 * fm["ps"] * 100) / 100, None))
    force = [(a, b, int(c), d, e) for a, b, c, d, e in force if int(c) > 0]
    raw = [(a, b, int(c), (np.floor(d * 100) / 100 if "매수" in b else np.ceil(d * 100) / 100), e) for a, b, c, d, e in raw if c > 0]
    if method == "group":
        raw = group_small(raw, q0, max(float(st.max()), ht, 1), max(float(sp.max()), hp, 1), frac)
    cands = force + sorted(raw, key=lambda o: abs(o[4] / q0 - 1))
    if sides == "one":
        keep = set(id(o) for o in _one_side(cands, q0, sig))
        cands = [o for o in cands if id(o) in keep]
    used, orders = 0.0, []
    sold = {"TQQQ": 0, SHORT: 0}
    have = {"TQQQ": int(ht), SHORT: int(hp)}
    # 매수: 주문 가능 금액 = 지금 현금(같은 종가에 판 돈은 못 씀), 지정가 x 수량 x (1+수수료)만큼 묶임
    # 매도: 토스는 매도 주문 수량을 미리 묶음 -> 종목별 매도 합계 <= 보유
    for o in cands:
        if "매수" in o[1] and not cashcap:      # 진단용: 증거금 묶임 없다고 가정
            qq = o[2]
        elif "매수" in o[1]:
            qq = min(o[2], int(max(cash - used, 0) // (o[3] * (1 + fee))))
            if qq <= 0 or (qq < 3 and qq < o[2]):     # 현금 부족으로 잘려 1~2주만 남은 주문은 생략
                continue
            used += qq * o[3] * (1 + fee)
        else:
            qq = min(o[2], have[o[0]] - sold[o[0]])
            if qq <= 0:
                continue
            sold[o[0]] += qq
        orders.append((o[0], o[1], int(qq), float(o[3]), None if o[4] is None else float(o[4])))
    return orders


def apply_fills(orders, ht, hp, cash, T1, S1, fee=FEE, sec=SEC):
    """다음 정규장 종가(T1: TQQQ, S1: PSQ)로 LOC 체결: 매수는 종가 <= 지정가, 매도는 종가 >= 지정가"""
    fills = []
    for tk, side, qq, lp, _ in orders:
        px = T1 if tk == "TQQQ" else S1
        if "매수" in side and px <= lp:
            cash -= qq * px * (1 + fee)
            if tk == "TQQQ":
                ht += qq
            else:
                hp += qq
            fills.append((tk, side, qq, px))
        if "매도" in side and px >= lp:
            qq = min(qq, ht if tk == "TQQQ" else hp)
            if qq <= 0:
                continue
            cash += qq * px * (1 - fee - sec)
            if tk == "TQQQ":
                ht -= qq
            else:
                hp -= qq
            fills.append((tk, side, qq, px))
    return ht, hp, cash, fills


def module_info(g, t0):
    """RSI 반등 매매 중이면 표시용 정보 (매도·손절은 이미 LOC 계단에 들어 있음)"""
    mod = g["mod"]
    if mod is None:
        return None
    avg = mod["avg_tv"] * t0 / g["tv_last"]
    lvl = g["S4"] / 4 * 1.0     # QQQ(수정가) 기준 5일선 조건 가격
    return dict(avg=avg, nb=mod["nb"], tp3=avg * 1.03, tp7=avg * 1.07, stop=avg * 0.70, ma5_q=lvl / g["q_adj"])


# ------------------------------------------------------------------ SOXL 모듈 (v7)
# SOXX(1배 반도체, SOXL의 기초) 종가 RSI14 <= 32 / 27 / 23 -> SOXL 1:1:2 분할 LOC 매수 (그 RSI가 되는 SOXX 가격을 SOXL 3배로 환산)
# 매도: 평단 +7% 장중 지정가(전량). v10: 현금은 나스닥 LOC 계단이 먼저 쓰고, 남은 현금으로 SOXL (문턱이 오늘 종가 20% 안일 때만 주문)
SOXL_CFG = dict(on=True, thr=(32.0, 27.0, 23.0), w=(0.25, 0.25, 0.5), tp=0.07, near=0.20, cap=1.0, first="nasdaq")   # v10: 나스닥 먼저


def new_sx():
    return dict(k=0, avg=0.0, budget=0.0, t0=None)


def rsi_state(x):
    """x: SOXX 수정 종가(마지막 = 기준일) -> (종가, 상승 평균, 하락 평균) Wilder 14"""
    d = x.diff()
    up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    return float(x.iloc[-1]), float(up.iloc[-1]), float(dn.iloc[-1])


def rsi_of(xs):
    return 100.0 if xs[2] == 0 else 100 - 100 / (1 + xs[1] / xs[2])


def rsi_price(cprev, up, dn, thr):
    """다음 종가가 몇 이하면 RSI <= thr 인가"""
    def r(P):
        dd = P - cprev
        u = (13 * up + max(dd, 0)) / 14
        d_ = (13 * dn + max(-dd, 0)) / 14
        return 100.0 if d_ == 0 else 100 - 100 / (1 + u / d_)
    lo, hi = cprev * 0.2, cprev * 1.6
    if r(lo) > thr:
        return None
    if r(hi) <= thr:
        return hi
    for _ in range(40):
        mid = (lo + hi) / 2
        if r(mid) <= thr:
            lo = mid
        else:
            hi = mid
    return lo


def soxl_ticket(sx, hs, cash, tot, c0, xs, cfg=SOXL_CFG, fee=FEE):
    """반환: SOXL 주문 [종목, 종류, 수량, 가격, 차수(j), SOXX 문턱(수정가)], 묶이는 현금, 이번 사이클 예산"""
    orders, res = [], 0.0
    if not cfg["on"] or not (c0 > 0) or xs is None:
        return orders, 0.0, float(sx.get("budget", 0.0))
    k = int(sx["k"])
    budget = float(sx["budget"]) if k > 0 else cfg["cap"] * tot
    for j in range(k, 3):
        pa = rsi_price(xs[0], xs[1], xs[2], cfg["thr"][j])
        if pa is None:
            break
        p = math.floor(c0 * (1 + 3 * (pa / xs[0] - 1)) * 100) / 100
        if p <= 0 or p < c0 * (1 - cfg["near"]):
            break
        q = min(int(cfg["w"][j] * budget // (p * (1 + fee))), int(max(cash - res, 0.0) // (p * (1 + fee))))
        if q <= 0:
            continue
        orders.append(["SOXL", "LOC 매수", int(q), float(p), j, float(pa)])
        res += q * p * (1 + fee)
    if hs > 0:
        orders.append(["SOXL", "지정가 매도", int(hs), float(math.ceil(sx["avg"] * (1 + cfg["tp"]) * 100) / 100), None, None])
    return orders, res, budget


def apply_soxl(orders, hs, cash, sx, O1, H1, C1, day, budget, fee=FEE, sec=SEC):
    """다음 정규장: 지정가 매도(장중 고가 >= 가격이면 그 가격, 시가가 위면 시가) 먼저, 그다음 LOC 매수(종가 <= 가격)"""
    fills = []
    sx = dict(sx)
    if any(pd.isna(v) for v in (O1, H1, C1)):
        return hs, cash, sx, fills
    for o in orders:
        if o[1] == "지정가 매도" and hs > 0 and H1 >= o[3]:
            px = max(O1, o[3])
            cash += hs * px * (1 - fee - sec)
            fills.append(("SOXL", "지정가 매도", int(hs), float(px)))
            hs, sx = 0.0, new_sx()
    for o in orders:
        if o[1] == "LOC 매수" and o[2] > 0 and C1 <= o[3]:
            cost = o[2] * C1 * (1 + fee)
            if cost > cash + 1e-6:
                continue
            cash -= cost
            if hs == 0:
                sx = dict(k=0, avg=0.0, budget=float(budget), t0=str(pd.Timestamp(day).date()))
            sx["avg"] = (sx["avg"] * hs + o[2] * C1) / (hs + o[2])
            hs += o[2]
            sx["k"] = max(int(sx["k"]), int(o[4]) + 1)
            fills.append(("SOXL", "LOC 매수", int(o[2]), float(C1)))
    return hs, cash, sx, fills


def make_ticket(g, ht, hp, cash, hs, sx, q0, t0, s0, c0, xs, sides="both", fm=FORCE, cfg=SOXL_CFG):
    """하루치 주문표 전체. v10: 나스닥 계단 먼저(매수 LOC가 묶는 현금) -> 남은 현금으로 SOXL
    (v9까지는 SOXL 먼저. v10 보호장치와 함께 쓰면 SOXL이 현금을 먼저 묶어 월말·FOMC·반등 매수를 막아 손해 -> 순서 바꿈)"""
    tot = cash + ht * t0 + hp * s0 + (hs * c0 if hs > 0 else 0.0)
    if cfg.get("first", "soxl") == "nasdaq":
        orders = build_orders(g, ht, hp, cash, q0, t0, s0, sides=sides, force_mult=fm)
        res_n = sum(o[2] * o[3] * (1 + FEE) for o in orders if "매수" in o[1])
        so, res, budget = soxl_ticket(sx, hs, max(cash - res_n, 0.0), tot, c0, xs, cfg)
        return orders, so, budget
    so, res, budget = soxl_ticket(sx, hs, cash, tot, c0, xs, cfg)
    orders = build_orders(g, ht, hp, max(cash - res, 0.0), q0, t0, s0, sides=sides, force_mult=fm)
    return orders, so, budget


def apply_ticket(tk, ht, hp, cash, hs, sx, T1, S1, O1, H1, C1, day, skip=()):
    orders = [tuple(o) for o in tk["orders"] if o[0] not in skip]
    ht, hp, cash, f1 = apply_fills(orders, ht, hp, cash, T1, S1)
    f2 = []
    if tk.get("soxl") and "SOXL" not in skip:
        hs, cash, sx, f2 = apply_soxl(tk["soxl"], hs, cash, sx, O1, H1, C1, day, tk.get("budget", 0.0))
    return ht, hp, cash, hs, sx, f1 + f2


# ------------------------------------------------------------------ 상태·동기화
def load_json(p):
    try:
        return json.load(open(p)) if os.path.exists(p) else None
    except Exception:  # noqa: BLE001
        return None


def save_json(p, obj):
    json.dump(obj, open(p + ".tmp", "w"), ensure_ascii=False, indent=1)
    os.replace(p + ".tmp", p)


def load_state():
    return load_json(STATE)


def save_state(st):
    save_json(STATE, st)


SELL_COST = FEE + SEC     # v21_6: 보여 주는 수익률은 전부 수수료 뺀 값 (토스처럼)


def liq(cash, ht, hp, hs, t, s, c):
    """v21_6: 지금 종가에 다 팔면 받을 돈 (팔 때 수수료·SEC 수수료 뺌) — 수익률·고점·MDD 계산용, 주문 계산에는 안 씀"""
    return cash + (ht * t + hp * s + (hs * c if hs > 0 else 0.0)) * (1 - SELL_COST)


def net_ret(px, avg):
    """v21_6: 종목 수익률 = 수수료 뺀 값. 평단(토스 평균단가, 수수료 미포함) + 살 때 수수료 vs 종가 − 팔 때 수수료"""
    return px * (1 - SELL_COST) / (avg * (1 + FEE)) - 1


def avg_after(avg, h0, fills):
    """v21_3 표시용 평단(토스처럼 수수료 뺀 체결가 기준). 매수 = 가중평균, 매도 = 그대로, 0주 = 없음, 모르면 None.
    주문 계산에는 안 씀 (SOXL 평단은 원래대로 sx['avg'])"""
    avg, h = dict(avg or {}), dict(h0)
    for f in fills:
        sym, side, qty, px = f[0], f[1], float(f[2]), float(f[3])
        if sym not in h:
            continue
        if "매수" in side:
            a = avg.get(sym)
            avg[sym] = px if h[sym] <= 0 else ((a * h[sym] + px * qty) / (h[sym] + qty) if a else None)
            h[sym] += qty
        else:
            h[sym] -= qty
            if h[sym] <= 0:
                avg[sym] = None
    return avg


def won(x):
    return f"{x:,.0f}원"


def build(as_of=None):
    """상태 갱신(지난 주문표 체결 반영 / 실계좌 동기화 / 분할 감지) + 새 주문표(나스닥 + SOXL). as_of: 테스트용(그 날짜까지 데이터만)"""
    m = E.market("NDX")
    if as_of is not None:
        m = slice_market(m, int((m["idx"] <= pd.Timestamp(as_of)).sum()))
    idx = m["idx"]
    q, t3, ps = raw_close("QQQ").reindex(idx), raw_close("TQQQ").reindex(idx), raw_close(SHORT).reindex(idx)
    so = raw_ohlc("SOXL").reindex(idx) if SOXL_CFG["on"] else None
    xa = adj_close("SOXX") if SOXL_CFG["on"] else None
    xa = xa[xa.index <= idx[-1]] if xa is not None else None
    try:
        fx = float(raw_close("KRW%3DX")["close"].iloc[-1])
    except Exception:  # noqa: BLE001
        fx = 1450.0
    last = idx[-1]
    for nm, ser in (("QQQ", q), ("TQQQ", t3), (SHORT, ps)):
        if pd.isna(ser.close.iloc[-1]):
            raise RuntimeError(f"{nm} {last.date()} 종가 데이터 없음")
    st = load_state()
    first = st is None
    notes, fills, fill_day = [], [], None
    sync_mode = None                    # v17: 주문표 글에 '실계좌로 맞춤' 표시용 (전략 계산과 무관)
    if first:
        cash0 = CAPITAL_KRW / fx
        st = dict(start=str(last.date()), capital_krw=CAPITAL_KRW, fx_start=fx, ht=0.0, hp=0.0, cash=cash0,
                  units=cash0, peak=1.0, mdd=0.0, sides="both", ticket=None, ref=None)
    st.setdefault("units", st.get("capital_krw", CAPITAL_KRW) / st.get("fx_start", fx))
    st.setdefault("sides", "both")
    st.setdefault("hs", 0.0)
    st.setdefault("sx", new_sx())
    if st.get("short_tk", "PSQ") != SHORT and st.get("hp", 0) > 0:
        notes.append(f"⚠️ 예전 숏 종목({st.get('short_tk', 'PSQ')}) {st['hp']:.0f}주 보유 중 → 토스에서 전량 매도 후 '보유 TQQQ 수량 평단 현금 $' 를 보내 주세요")
    tk = st.get("ticket")
    base = pd.Timestamp(tk["base"]) if tk else None
    later = idx[idx > base] if tk else idx[:0]
    nxt = later[0] if len(later) else None
    if nxt is not None and (pd.isna(t3.close.loc[nxt]) or pd.isna(ps.close.loc[nxt])):
        raise RuntimeError(f"{nxt.date()} TQQQ/{SHORT} 종가 데이터 없음 -> 체결 계산 불가")

    def soxl_px(d):
        if so is None or d not in so.index or pd.isna(so.close.loc[d]):
            return (np.nan, np.nan, np.nan)
        return float(so.open.loc[d]), float(so.high.loc[d]), float(so.close.loc[d])
    # 1) 분할 감지: 지난 주문표 때 본 가격과 지금 데이터의 같은 날 가격 비교
    split = {}
    ref = st.get("ref")
    if ref and pd.Timestamp(ref["base"]) in idx:
        rb = pd.Timestamp(ref["base"])
        for sym, ser, key in (("TQQQ", t3, "ht"), (SHORT, ps, "hp"), ("SOXL", so, "hs")):
            if sym not in ref or ser is None or pd.isna(ser.close.loc[rb]) or not ref[sym]:
                continue
            r = ref[sym] / float(ser.close.loc[rb])
            if abs(r - 1) > 0.02:
                split[sym] = r
                st[key] = float(round(st[key] * r))
                if (st.get("avg") or {}).get(sym):
                    st["avg"][sym] /= r
                if sym == "SOXL" and st["sx"]["avg"]:
                    st["sx"]["avg"] /= r
                notes.append(f"⚠️ {sym} 주식 분할/병합 감지(x{r:.3g}) → 보유 {st[key]:.0f}주로 환산, 그날 {sym} 주문은 미체결로 처리. 토스 보유 수량을 '보유 …'로 보내 주세요")
    # 2) 실계좌 동기화(텔레그램 '보유 …')
    sync = load_json(SYNC) if as_of is None or os.environ.get("NASDAQ_TEST_SYNC") else None
    eq_virtual = eq_virtual_n = None
    if sync:                                    # v16: 보내 준 실계좌 보유는 항상 바로 적용 (예전 상태 파일·첫 실행 모두)
        sess = pd.Timestamp(sync["session"])
        post = nxt is not None and sess >= nxt      # 체결 끝난 뒤 보낸 보유
        fills_v = []
        if nxt is not None:
            ht_v, hp_v, cash_v, hs_v, _, fills_v = apply_ticket(tk, st["ht"], st["hp"], st["cash"], st["hs"], st["sx"],
                                                                float(t3.close.loc[nxt]), float(ps.close.loc[nxt]), *soxl_px(nxt), nxt, skip=split)
        else:
            ht_v, hp_v, cash_v, hs_v = st["ht"], st["hp"], st["cash"], st["hs"]
        _a0 = dict(st.get("avg") or {})
        _av = avg_after(_a0, {"TQQQ": st["ht"], SHORT: st["hp"]}, fills_v)        # v21_3 표시용 평단
        _na = {}
        for sym, old, virt, new in (("TQQQ", st["ht"], ht_v, float(sync["ht"])), (SHORT, st["hp"], hp_v, float(sync["hp"]))):
            if new <= 0:
                _na[sym] = None
            elif post and abs(new - virt) < 0.5:
                _na[sym] = _av.get(sym)
            elif abs(new - old) < 0.5:
                _na[sym] = _a0.get(sym)
            else:
                _na[sym] = None
        for sym, hk, ak in (("TQQQ", "ht", "avg_t"), (SHORT, "hp", "avg_p")):   # v21_5: '보유 TQQQ 25 52.30 …'의 평단 (표시용)
            if sync.get(ak) and float(sync[hk]) > 0:
                _na[sym] = float(sync[ak])
        t_l, s_l, c_l = float(t3.close.iloc[-1]), float(ps.close.iloc[-1]), soxl_px(last)[2]
        eq_virtual = cash_v + ht_v * t_l + hp_v * s_l + (hs_v * c_l if hs_v > 0 else 0.0)
        eq_virtual_n = liq(cash_v, ht_v, hp_v, hs_v, t_l, s_l, c_l)     # v21_6: 수수료 뺀 값
        st["ht"], st["hp"], st["cash"] = float(sync["ht"]), float(sync["hp"]), float(sync["cash"])
        st["avg"] = _na
        if "hs" in sync:
            st["hs"] = float(sync["hs"])
            if st["hs"] > 0:
                sx = dict(st["sx"])
                if sync.get("avg"):
                    sx["avg"] = float(sync["avg"])
                    sx.pop("guess", None)
                elif not sx["avg"]:
                    sx["avg"] = c_l
                    sx["guess"] = True              # v21_5: 평단 모름 -> 익절가는 전날 종가 기준(원래대로), 표에는 '모름'으로
                if not sx["k"]:
                    sx["k"] = 1
                if not sx["budget"]:
                    sx["budget"] = SOXL_CFG["cap"] * (st["cash"] + st["ht"] * t_l + st["hp"] * s_l + st["hs"] * c_l)
                st["sx"] = sx
            else:
                st["sx"] = new_sx()
        if post:
            tk = None
        sx_txt = f" · SOXL {st['hs']:.0f}" if st["hs"] else ""
        sync_mode = "post" if post else "pre"
        print(f"🔄 실계좌 보유로 맞춤({'그 장 종가 체결 반영 후' if post else '그 뒤 종가 체결은 봇이 반영'}): TQQQ {st['ht']:.0f} · {SHORT} {st['hp']:.0f}{sx_txt} · 현금 ${st['cash']:,.0f}")
        st["confirmed"] = True                  # 실계좌 보유 확인됨
    if st.get("hs", 0) > 0 and (st.get("sx") or {}).get("guess"):
        notes.append("⚠️ SOXL 평단 모름 → 익절가를 전날 종가 기준으로 잡음. 토스 평균단가를 '평단 SOXL 42.10'처럼 보내 주세요")
    # 3) 지난 주문표 체결 반영
    if tk and nxt is not None:
        _h0 = {"TQQQ": st["ht"], SHORT: st["hp"]}
        st["ht"], st["hp"], st["cash"], st["hs"], st["sx"], fills = apply_ticket(
            tk, st["ht"], st["hp"], st["cash"], st["hs"], st["sx"], float(t3.close.loc[nxt]), float(ps.close.loc[nxt]), *soxl_px(nxt), nxt, skip=split)
        st["avg"] = avg_after(st.get("avg"), _h0, fills)          # v21_3 표시용 평단 (주문 계산과 무관)
        fill_day = nxt
    elif sync and nxt is not None:
        fill_day = nxt
    q0, t0, s0 = float(q.close.iloc[-1]), float(t3.close.iloc[-1]), float(ps.close.iloc[-1])
    c0 = soxl_px(last)[2]
    eqv = st["cash"] + st["ht"] * t0 + st["hp"] * s0 + (st["hs"] * c0 if st["hs"] > 0 else 0.0)
    eqn = liq(st["cash"], st["ht"], st["hp"], st["hs"], t0, s0, c0)       # v21_6: 수익률·고점·MDD는 수수료 뺀 값으로
    net = bool(st.get("perf_net"))
    e_now, e_virt = (eqn, eq_virtual_n) if net else (eqv, eq_virtual)
    if e_virt is not None:          # 동기화 차이는 입출금처럼 처리(수익률 끊기지 않게)
        nav = e_virt / st["units"]
        st["units"] += (e_now - e_virt) / nav
        print(f"   (봇 계산과 차이 ${e_now - e_virt:+,.0f})")
    if not st.get("units"):             # 비상 실행(--hold) 첫날: 지금 계좌 = 기준
        st["units"] = e_now
    if st.get("perf_base") != "v17":  # v17: 수익률을 지금 실계좌 기준으로 새로 시작 (v16까지는 가상 시작금 기준이라 +116% 같은 틀린 값)
        st["units"], st["peak"], st["mdd"], st["perf_base"] = e_now, 1.0, 0.0, "v17"
        st["perf_start"] = str(last.date() if as_of is not None else dt.datetime.now(dt.timezone(dt.timedelta(hours=9))).date())   # 한국 날짜
    if not net:                         # v21_6 처음 한 번: 기준을 수수료 뺀 값으로 옮김 (지금까지 수익률·고점·MDD는 그대로 이어짐)
        if eqv > 0 and eqn == eqn:
            st["units"] *= eqn / eqv
        st["perf_net"] = True
    rel = eqn / st["units"]
    st["peak"] = max(st["peak"], rel)
    st["mdd"] = min(st["mdd"], rel / st["peak"] - 1)
    st["eqn"] = eqn                         # v21_7: 누적손익 기준 잡을 때 씀 (텔레그램 '누적손익 100000')
    cum = st.get("cum")
    if cum and eq_virtual_n is not None and eq_virtual_n == eq_virtual_n and eqn == eqn:
        cum["flow"] = float(cum.get("flow", 0.0)) + (eqn - eq_virtual_n)    # 보유 맞춤 차이 = 입출금처럼 (손익에서 뺌)
    cum_krw = (float(cum["krw0"]) + (eqn - float(cum["eq0"]) - float(cum.get("flow", 0.0))) * fx) if cum else None
    g = grid_targets(m)
    fm = FORCE_NARROW if st.get("force") == "narrow" else FORCE
    xs = rsi_state(xa) if (xa is not None and len(xa) > 30 and xa.index[-1] == last) else None
    orders, sorders, budget = make_ticket(g, st["ht"], st["hp"], st["cash"], st["hs"], st["sx"], q0, t0, s0,
                                          c0 if c0 == c0 else 0.0, xs, sides=st["sides"], fm=fm)
    st["ticket"] = dict(base=str(last.date()), orders=[list(o) for o in orders], soxl=sorders, budget=budget, q0=q0, t0=t0, s0=s0,
                        c0=(c0 if c0 == c0 else None))
    st["ref"] = {"base": str(last.date()), "TQQQ": t0, SHORT: s0, "SOXL": (c0 if c0 == c0 else None)}
    st["short_tk"] = SHORT
    fin = g["final"]
    ma250 = float(m["P"].rolling(250).mean().iloc[-1]) * q0 / float(m["P"].iloc[-1])
    dc, dv = m["dist_c"], m["dist_v"]
    dcount = int(((dc.pct_change() <= -0.002) & (dv > dv.shift(1))).astype(int).iloc[-25:].sum())
    tw, pw = weights(fin)
    xraw = None
    if xs is not None:
        try:
            xr = raw_close("SOXX").close
            xraw = float(xr.loc[last]) / xs[0]          # SOXX 실제가 / 수정가 (표시용)
        except Exception:  # noqa: BLE001
            xraw = None
    return dict(first=first, last=last, q0=q0, t0=t0, s0=s0, c0=c0, fx=fx, fin=fin, st=st, rel=rel, eqv=eqv, cum_krw=cum_krw, orders=orders,
                sorders=sorders, xs=xs, xraw=xraw, mod=module_info(g, t0), g=g, fills=fills, fill_day=fill_day, ma250=ma250,
                dcount=dcount, tw=tw, pw=pw, notes=notes, sync_used=bool(sync and not first), sync_mode=sync_mode)


def order_line(i, o, q0):
    tk, side, qty, lim, P = o
    if P is None:
        return f" {i}. {tk} {side} {qty}주 @ ${lim:.2f}  (무조건: 넉넉한 지정가 → 사실상 종가 체결)"
    up = ("매도" in side) == (tk == "TQQQ")      # TQQQ는 QQQ와 같은 방향, 숏(PSQ/QID)은 반대
    return f" {i}. {tk} {side} {qty}주 @ ${lim:.2f}  (≈ QQQ 종가 {P:.2f} {'이상' if up else '이하'}, {(P / q0 - 1) * 100:+.1f}%)"


def soxl_line(i, o, b):
    tk, side, qty, lim, j, pa = o
    if side == "지정가 매도":
        return f" {i}. SOXL 지정가 매도 {qty}주 @ ${lim:.2f}  (평단 +{SOXL_CFG['tp'] * 100:.0f}%, 장중에 닿으면 체결 · 안 팔리면 내일 다시)"
    xr = b.get("xraw")
    ref = f"≈ SOXX 종가 {pa * xr:.2f} 이하" if xr else "SOXX RSI 문턱"
    return f" {i}. SOXL LOC 매수 {qty}주 @ ${lim:.2f}  ({j + 1}차, SOXX RSI ≤ {SOXL_CFG['thr'][j]:.0f} · {ref})"


OVL_TXT = dict(vts="VIX 공포(기간구조 역전) → 상승장 레버리지 ½", rate="10년 금리 급등 → 상승장 레버리지 ½",
               vol="변동성 급증 → 상승장 레버리지 ½", ext="200일선 +20% 과열 → 상승장 레버리지 ⅔",
               er="일직선 하락 → 하락장 반등 매수 쉼", spike="단기 급락 신호(10일 변동성 급등 + 20일선 이탈) → 상승장 TQQQ ½")


def protect_line(b):
    """v10 보호장치 상태 (오늘 밤 주문표에 이미 반영됨)"""
    o = (b.get("g") or {}).get("ovl")
    if not o:
        return ""
    on = [OVL_TXT[k] for k in ("spike", "vts", "rate", "vol", "ext", "er") if o.get(k)]
    cal = [t for k, t in (("tom", "월말·월초"), ("fomc", "FOMC 발표"), ("santa", "산타랠리")) if o.get(k)]
    s = "🛡 보호장치: " + (" / ".join(on) if on else "꺼짐(정상)")
    if o.get("semi"):
        s += "\n📉 반도체 약세 경보 (SMH가 QQQ보다 크게 뒤처짐) → 상승장 TQQQ는 현금"
    if cal:
        s += f"\n📅 다음 장은 {'·'.join(cal)} → 상승장이면 TQQQ 100%" + (" (" + "·".join(t for k, t in (("fomc", "FOMC"), ("santa", "산타")) if o.get(k)) + "는 하락장도 반등 100%)" if (o.get("fomc") or o.get("santa")) else "") + (" — 단, 반도체 경보 중에는 상승장 TQQQ 현금이 우선" if o.get("semi") else "")
    if not o.get("short_ok"):
        s += f"\n   숏({SHORT}) 신규 진입은 하락추세(ADX) 확인 전까지 보류"
    if not o.get("rsi_ok") and not PARAMS.get("gate_off"):
        s += "\n   하락장 RSI 매수 보류 (12개월 모멘텀 음수 또는 금리 급등)"
    left = (E.FOMC_LAST - b["last"].date()).days
    if left < 90:
        s += f"\n⚠️ FOMC 일정이 {E.FOMC_LAST}까지만 들어 있음 → 다음 해 일정 추가 필요"
    return s


# ------------------------------------------------------------------ 연말 절세 (표시·계산만, 전략 주문표와 무관)
TAX_D = 2_500_000       # 해외주식 양도세 기본공제(원)
TAX_R = 0.22            # 세율(지방세 포함)
TAX_COST = 0.0025       # 팔고 다시 사기 비용(수수료 0.1% x 2 + 호가 차이 약 0.05%)
TAX_SAFE = 0.95         # 공제 채우기는 남은 한도의 95%까지만(가격·환율 변동 여유)
TAXF = os.path.join(SDIR, "nasdaq_tax.json")


def prev_session(d):
    d = d - dt.timedelta(days=1)
    while not is_session(d):
        d -= dt.timedelta(days=1)
    return d


def tax_days(y):
    """(권장일, 마지막 매도일): 미국 T+1 결제라 그해 마지막 거래일 하루 전 매도분까지 그해 귀속. 권장은 그 하루 전"""
    d = dt.date(y, 12, 31)
    while not is_session(d):
        d -= dt.timedelta(days=1)
    last = prev_session(d)
    return prev_session(last), last


def tax_plan(real, pl, qty, px, fx):
    """올해 실현손익 real(원), 종목별 평가손익 pl(원)·수량 qty·현재가 px($)로 '팔고 바로 다시 살' 수량 계산.
    실현 > 250만: 넘는 만큼만 손실 확정 / 실현 < 250만: 남은 한도(95%)까지 이익 실현 / 비용이 효과보다 크면 안 함"""
    rows, cost, done = [], 0.0, 0.0
    cands = []
    for s, v in pl.items():
        n = float(qty.get(s) or 0)
        if n >= 1 and v and px.get(s):
            per = v / n
            cands.append((s, n, per, abs(per) / (px[s] * fx)))
    cands.sort(key=lambda c: -c[3])          # 판 금액 대비 손익이 큰 종목부터(비용 최소)
    tax0 = max(real - TAX_D, 0.0) * TAX_R
    if real > TAX_D:
        kind, need = "loss", real - TAX_D
        for s, n, per, _ in cands:
            if per >= 0 or need <= 0:
                continue
            k = int(min(n, math.ceil(need / -per)))
            rows.append((s, k, k * per))
            done += k * per
            need += k * per
            cost += k * px[s] * fx * TAX_COST
        after = real + done
        benefit = tax0 - max(after - TAX_D, 0.0) * TAX_R
    elif real < TAX_D:
        kind, room = "gain", (TAX_D - real) * TAX_SAFE
        for s, n, per, _ in cands:
            if per <= 0 or room <= 0:
                continue
            k = int(min(n, math.floor(room / per)))
            if k < 1:
                continue
            rows.append((s, k, k * per))
            done += k * per
            room -= k * per
            cost += k * px[s] * fx * TAX_COST
        after = real + done
        benefit = done * TAX_R                 # 원가가 올라가 나중에 덜 내는 세금(최대)
    else:
        kind, after, benefit = "none", real, 0.0
    ok = bool(rows) and benefit > cost
    return dict(kind=kind, rows=rows if ok else [], real=real, after=after if ok else real, tax0=tax0,
                tax1=max((after if ok else real) - TAX_D, 0.0) * TAX_R, benefit=benefit if ok else 0.0, cost=cost if ok else 0.0,
                skipped=bool(rows) and not ok)


def man(x, sign=False):
    """원 -> '288만 원' 식 (1만 미만은 원 그대로)"""
    if abs(x) < 1e4:
        return f"{x:+,.0f}원" if sign else f"{x:,.0f}원"
    return (f"{x / 1e4:+,.0f}만 원" if sign else f"{x / 1e4:,.0f}만 원")


TAX_EX = "실현 -288만 TQQQ 150만"


def _wd(d):
    return f"{d:%m/%d}({'월화수목금토일'[d.weekday()]})"


def tax_text(p, y, today=None):
    safe, last = tax_days(y)
    lines = [f"🧾 절세 계산 (올해 실현손익 {man(p['real'], True)})"]
    if p["rows"]:
        lines.append("👉 할 일: " + " / ".join(f"{s} {k}주 팔고 → 바로 {k}주 다시 사기" for s, k, _ in p["rows"]))
        lines.append("   순서: ① 밤 11:30 장 열리면 현재가로 팔고 바로 다시 사기 → ② 그다음 평소 LOC 주문")
        if p["kind"] == "loss":
            lines.append(f"결과: 올해 실현 {man(p['real'], True)} → {man(p['after'], True)} · 세금 {man(p['tax0'])} → {man(p['tax1'])} ({man(p['benefit'])} 아낌)")
        else:
            lines.append(f"결과: 올해 실현 {man(p['real'], True)} → {man(p['after'], True)} · 올해 세금 {man(p['tax1'])}")
            lines.append(f"이득: 나중에 낼 세금 최대 {man(p['benefit'])} 줄어듦 (공제 250만 원은 해마다 사라져서 채워 두는 것)")
        lines.append(f"비용: 수수료 약 {man(p['cost'])} · 주식 수는 그대로라 전략·봇은 안 바뀜 (봇에 따로 알릴 것 없음)")
    else:
        if p["skipped"]:
            why = "팔고 다시 사는 수수료가 아끼는 세금보다 큼"
        elif p["kind"] == "loss":
            why = "손실 난 종목이 없음"
        elif p["kind"] == "gain":
            why = "이익 난 종목이 없음" + (" (올해 실현이 마이너스라 손실 확정은 효과 없음)" if p["real"] < 0 else "")
        else:
            why = "이미 공제 한도와 같음"
        lines.append(f"👉 할 일 없음 — {why} · 올해 세금 {man(p['tax0'])}")
    lines.append(f"기한: 미국 {_wd(safe)} 권장 · {_wd(last)} 마지막 (토스 연말 공지로 확인) · SOXL은 계산에서 뺌")
    return "\n".join(lines)


def tax_season(d):
    return d.month == 12 and d <= tax_days(d.year)[1]


def tax_line(session):
    """12월 주문표에 붙는 연말 절세 안내 (마지막 매도일까지)"""
    if not tax_season(session):
        return ""
    safe, last = tax_days(session.year)
    how = f"'{TAX_EX}'처럼 보내면(실현 = 올해 이미 판 손익, TQQQ = 지금 TQQQ 평가손익) 팔고 다시 살 수량이 답장으로 옴"
    if session < safe:
        left = int(np.busday_count(session, safe, holidays=sorted(nyse_holidays(session.year))))
        return f"🧾 연말 절세 D-{left}: {_wd(safe)} 저녁 (보내는 방법은 그날 주문표에)"
    s = f"🧾 오늘이 연말 절세 {'권장일' if session == safe else '마지막 날'}: LOC 넣기 전에 {how}"
    t = load_json(TAXF)
    if t and t.get("year") == session.year and t.get("text"):
        s += f"\n   (보낸 값 기준 {t.get('at', '')[5:16].replace('T', ' ')}) " + t["text"].split("\n")[1].strip()
    return s


NUM = "①②③④⑤⑥⑦⑧⑨⑩⑪⑫⑬⑭⑮"


def _num(i):
    return NUM[i - 1] if 0 < i <= len(NUM) else f"{i}."


def _side(side):
    return side.replace("LOC ", "")             # 'LOC 매수' -> '매수' (주문 방법은 머리줄에)


def _hold_txt(ht, hp, hs=0.0):
    parts = [f"TQQQ {ht:.0f}주"] if ht > 0 else []
    parts += [f"{SHORT} {hp:.0f}주"] if hp > 0 else []
    parts += [f"SOXL {hs:.0f}주"] if hs > 0 else []
    return " · ".join(parts) if parts else "현금 100%"


def scenario_lines(b):
    """v17: 오늘 QQQ 종가 구간별로 어떤 LOC가 체결되고 보유가 어떻게 끝나는지 (apply_fills 규칙 그대로, 표시용)"""
    st, q0, t0, s0 = b["st"], b["q0"], b["t0"], b["s0"]
    orders = [tuple(o) for o in b["orders"]]
    cuts = sorted({o[4] / q0 - 1 for o in orders if o[4] is not None}, reverse=True)
    if not cuts:
        return []
    bands = []                                          # [위 경계, 아래 경계, 결과]  (None = 끝없음)
    for k in range(len(cuts) + 1):
        hi = cuts[k - 1] if k > 0 else None
        lo = cuts[k] if k < len(cuts) else None
        x = (hi + lo) / 2 if hi is not None and lo is not None else (lo + 0.01 if hi is None else hi - 0.01)
        T1, S1 = t0 * (1 + 3 * x), s0 * (1 - SHORT_K * x)
        hit = [_num(i) for i, (tk, side, qq, lp, _) in enumerate(orders, 1)
               if ("매수" in side and (T1 if tk == "TQQQ" else S1) <= lp) or ("매도" in side and (T1 if tk == "TQQQ" else S1) >= lp)]
        ht, hp, _, _ = apply_fills(orders, st["ht"], st["hp"], st["cash"], T1, S1)
        res = ("".join(hit) + " 체결" if hit else "체결 없음") + " → " + _hold_txt(ht, hp, st.get("hs", 0.0))
        if bands and bands[-1][2] == res:               # 결과가 같은 이웃 구간은 합침
            bands[-1][1] = lo
        else:
            bands.append([hi, lo, res])
    out = []
    for hi, lo, res in bands:
        if hi is None and lo is None:
            lab = "어떤 종가든"
        elif hi is None:
            lab = f"{lo * 100:+.1f}% 이상"
        elif lo is None:
            lab = f"{hi * 100:+.1f}% 이하"
        else:
            lab = f"{lo * 100:+.1f}% ~ {hi * 100:+.1f}%"
        out.append(f" • {lab} → {res}")
    return out


def alert_lines(b):
    """v17: 보호장치·경보를 짧게 (오늘 밤 주문표에 이미 반영됨)"""
    o = (b.get("g") or {}).get("ovl")
    if not o:
        return []
    out = []
    bz = (b.get("g") or {}).get("bz")
    if bz and bz.get("on"):
        out.append(f"🚀 바닥 반등 구간 {bz['day']}일째/{bz['hold']}일 → TQQQ 100% 목표 (위 주문대로) · QQQ 종가 {b['q0'] * bz['lo_ratio']:.2f} 이하로 마감하면 다음 날부터 원래 규칙")
    for k in ("spike", "vts", "rate", "vol", "ext", "er"):
        if o.get(k):
            why, act = OVL_TXT[k].split("→")
            out.append(f"⚠️ {why.split('(')[0].strip()} → {act.strip()}")
    if o.get("semi"):
        out.append("⚠️ 반도체 약세 → 상승장 TQQQ 대신 현금")
    cal = [t for k, t in (("tom", "월말·월초"), ("fomc", "FOMC"), ("santa", "산타랠리")) if o.get(k)]
    if cal:
        out.append(f"📅 다음 장 {'·'.join(cal)} → 상승장이면 TQQQ 100%" + (" (FOMC·산타는 하락장도 반등 100%)" if (o.get("fomc") or o.get("santa")) else "")
                   + (" — 반도체 경보 중엔 상승장 TQQQ 현금 우선" if o.get("semi") else ""))
    if not o.get("short_ok"):
        out.append(f"⏸ {SHORT} 신규 진입 보류 (하락추세 확인 전)")
    if not o.get("rsi_ok") and not PARAMS.get("gate_off"):
        out.append("⏸ 하락장 RSI 매수 보류")
    if (E.FOMC_LAST - b["last"].date()).days < 90:
        out.append(f"⚠️ FOMC 일정이 {E.FOMC_LAST}까지만 들어 있음 → 다음 해 일정 추가 필요")
    return out


def _pct1(r):
    """+2.1% / -2.1% / 0.0% (반올림해서 0이면 부호 없음)"""
    v = round(r * 100, 1)
    return f"{v:+.1f}%" if v else "0.0%"


def _pct2(r):
    """v21_6: 종목 수익률은 토스처럼 소수 둘째 자리 (+0.77%)"""
    v = round(r * 100, 2)
    return f"{v:+.2f}%" if v else "0.00%"


def _avg_txt(sym, h, px, st):
    """v21_3: 'TQQQ 301주(평단 $49.24 · 지금 −2.1%)'"""
    if h <= 0:
        return f"{sym} 0주"
    a = (st.get("avg") or {}).get(sym)
    if not a:
        return f"{sym} {h:.0f}주(평단 모름 → '평단 {sym} 52.30'처럼 보내 주세요)"
    return f"{sym} {h:.0f}주(평단 ${a:,.2f} · 지금 {_pct2(net_ret(px, a))})"


def _hold_one(sym, h, px, a):
    """v21_5: 'TQQQ 25주 (평단 $50.00 · +1.0%)' — 0주는 안 보임"""
    if h <= 0:
        return None
    if not a:
        return f"{sym} {h:.0f}주 (평단 모름)"
    return f"{sym} {h:.0f}주 (평단 ${a:,.2f} · {_pct2(net_ret(px, a))})" if px == px and px else f"{sym} {h:.0f}주 (평단 ${a:,.2f})"


def action_lines(b, warn=None, session=None):
    """v21_5: 꼭 알아야 할 것만 (휴장·새 주문표 이유·직접 해야 할 일·백테스트와 다른 설정·연말 절세 당일)"""
    st = b["st"]
    out = [warn] if warn else []
    tl = tax_line(session or next_session(b["last"].date()))
    if tl.startswith("🧾 오늘이"):
        out.append(tl)
    out += [n.strip() for n in b["notes"]]
    if not st.get("confirmed"):
        out.append("⚠️ 실계좌 미확인 → '보유 TQQQ 수량 평단 현금 (달러)' 보내 주세요")
    if st.get("sides", "both") != "both" or st.get("force") == "narrow":     # v17: 백테스트와 다른 설정이면 눈에 띄게
        on = (["한쪽 주문"] if st.get("sides", "both") != "both" else []) + (["무조건 주문 좁게"] if st.get("force") == "narrow" else [])
        out.append(f"⚙️ 설정 '{'·'.join(on)}' 켜져 있음 → 백테스트와 다른 주문 ('양쪽'·'넓게' 보내면 원래대로)")
    return out


def message(b, session=None, warn=None):
    """v21_5: 주문표 = 걸 주문 + 계좌 요약 + 보유·평단만 (사용자 선택 12/19). 시장 지표·전략 상태·경보 줄은 뺌"""
    st = b["st"]
    nxt = session or next_session(b["last"].date())
    wd = "월화수목금토일"[nxt.weekday()]
    lines = [f"🧭 나스닥 주문표 · 미국 {nxt:%m/%d}({wd}) 장 · {b['last']:%m/%d} 종가 기준", ""]
    act = action_lines(b, warn, nxt)
    if act:
        lines += act + [""]
    hs = st.get("hs") or 0.0
    ps_ = st.get("perf_start")
    lines.append(f"💼 내 계좌 ${b['eqv']:,.0f} (≈{b['eqv'] * b['fx'] / 1e4:,.0f}만원)")
    if ps_:
        lines.append(f"   {ps_[5:].replace('-', '/')}부터 {_pct1(b['rel'] - 1)} · 고점 대비 {_pct1(b['rel'] / st['peak'] - 1)} · MDD {_pct1(st['mdd'])}")
    ck = b.get("cum_krw")
    if ck is not None and ck == ck:
        lines.append(f"   누적손익 {ck:+,.0f}원")
    sx = st.get("sx") or new_sx()
    hold = [_hold_one("TQQQ", st["ht"], b["t0"], (st.get("avg") or {}).get("TQQQ")),
            _hold_one(SHORT, st["hp"], b["s0"], (st.get("avg") or {}).get(SHORT)),
            _hold_one("SOXL", hs, b.get("c0"), None if sx.get("guess") else sx.get("avg"))]
    lines += ["", "📦 보유"] + [f"   {x}" for x in hold if x] + [f"   현금 ${st['cash']:,.0f}"]
    so = b.get("sorders") or []
    lines += ["", "📋 걸 주문 (LOC = 종가 주문)"]
    if b["orders"] or so:
        for i, (tk, side, qty, lim, P) in enumerate(b["orders"], 1):
            lines.append(f" {_num(i)} {tk} {_side(side)} {qty}주 @ ${lim:.2f}" + ("  (무조건)" if P is None else ""))
        for i, o in enumerate(so, len(b["orders"]) + 1):
            tk, side, qty, lim, j, pa = o
            if side == "지정가 매도":
                lines.append(f" {_num(i)} SOXL 지정가 매도 {qty}주 @ ${lim:.2f}  (장중 닿으면)")
            else:
                lines.append(f" {_num(i)} SOXL 매수 {qty}주 @ ${lim:.2f}  ({j + 1}차)")
    else:
        lines.append(" 없음 (그대로 보유)")
    return "\n".join(lines)

FONTS = ["/usr/share/fonts/truetype/nanum/NanumGothicBold.ttf", "/usr/share/fonts/truetype/nanum/NanumBarunGothicBold.ttf",
         "/usr/share/fonts/truetype/nanum/NanumSquareB.ttf"]


def ticket_png(b, warn=None):
    """주문표를 표 이미지(PNG 바이트)로. 글꼴·Pillow 없으면 None (그때는 글 주문표만)"""
    try:
        from io import BytesIO
        from PIL import Image, ImageDraw, ImageFont
    except Exception:  # noqa: BLE001
        return None
    fp = next((f for f in FONTS if os.path.exists(f)), None)
    if fp is None:
        return None

    def font(sz):
        return ImageFont.truetype(fp, sz)
    st, fin = b["st"], b["fin"]
    nxt = next_session(b["last"].date())
    wd = "월화수목금토일"[nxt.weekday()]
    # v21_3: 보유 표(평단·전날 종가·수익률·비중 칸 따로) + 주문 표, 표마다 제목 줄
    COLS_H = [("보유 종목", 220), ("수량", 170), ("평단", 200), ("전날 종가", 210), ("수익률", 200), ("비중", 200)]
    COLS_O = [("#", 60), ("종목", 150), ("주문방법", 190), ("가격", 180), ("수량", 160), ("체결 조건 (QQQ 종가)", 460)]
    W = sum(c[1] for c in COLS_O)
    NAVY, HEAD, BLUE, GREEN, RED, YEL = "#10294a", "#1b436e", "#eaf2fb", "#e3f4ea", "#fce7e3", "#fff4d6"
    UPC, DNC = "#d61f1f", "#1f5fd6"           # 토스처럼 이익 빨강, 손실 파랑
    eq = b["eqv"]
    hold = []          # (배경, [칸 글자], [칸 글자색])
    for tk, h, px in (("TQQQ", st["ht"], b["t0"]), (SHORT, st["hp"], b["s0"]), ("SOXL", st.get("hs", 0.0), b.get("c0"))):
        if h > 0 and px == px and px:
            a = ((st.get("sx") or {}).get("avg") if not (st.get("sx") or {}).get("guess") else None) if tk == "SOXL" else (st.get("avg") or {}).get(tk)
            r = round(net_ret(px, a), 4) if a else None      # v21_6: 수수료 뺀 수익률
            hold.append((BLUE, [tk, f"{h:,.0f}주", f"${a:,.2f}" if a else "모름", f"${px:,.2f}", _pct2(r) if r is not None else "-",
                                f"{h * px / eq * 100:.0f}%"], [None, None, None, None, (UPC if r and r > 0 else (DNC if r and r < 0 else None)), None]))
    hold.append((BLUE, ["현금", f"${st['cash']:,.0f}", "", "", "", f"{st['cash'] / eq * 100:.0f}%"], None))
    ps_ = st.get("perf_start")
    COLS_A = [("내 계좌", 240), (f"{ps_[5:].replace('-', '/')}부터" if ps_ else "수익률", 240), ("고점 대비", 240), ("MDD", 240), ("누적손익", 240)]   # v21_7: 누적손익 칸
    _ret, _dd, _mdd = b["rel"] - 1, b["rel"] / st["peak"] - 1, st["mdd"]

    def _c(v):
        v = round(v, 3)
        return UPC if v > 0 else (DNC if v < 0 else None)
    ck = b.get("cum_krw")
    ck = ck if (ck is not None and ck == ck) else None
    acct = [("#f3f3f3", [f"${eq:,.0f}", _pct1(_ret) if ps_ else "-", _pct1(_dd), _pct1(_mdd), f"{ck:+,.0f}원" if ck is not None else "-"],
             [None, _c(_ret) if ps_ else None, _c(_dd), _c(_mdd), _c(ck) if ck is not None else None])]
    rows = []
    for i, (tk, side, qty, lim, P) in enumerate(b["orders"], 1):
        buy = "매수" in side
        if P is None:
            cond = "무조건 (사실상 종가 체결)"
        else:
            up = (not buy) == (tk == "TQQQ")
            cond = f"{P:,.2f} {'이상' if up else '이하'} ({(P / b['q0'] - 1) * 100:+.1f}%)"
        rows.append((GREEN if buy else RED, [_num(i), tk, "LOC매수" if buy else "LOC매도", f"${lim:,.2f}", f"{qty:,}주", cond], None))
    n0 = len(b["orders"])
    for i, o in enumerate(b.get("sorders") or [], n0 + 1):
        tk, side, qty, lim, j, pa = o
        if side == "지정가 매도":
            rows.append((RED, [_num(i), "SOXL", "지정가매도", f"${lim:,.2f}", f"{qty:,}주", f"평단 +{SOXL_CFG['tp'] * 100:.0f}% 닿으면 (장중)"], None))
        else:
            xr = b.get("xraw")
            cond = f"SOXX {pa * xr:,.2f} 이하 (RSI≤{SOXL_CFG['thr'][j]:.0f})" if xr else f"SOXX RSI≤{SOXL_CFG['thr'][j]:.0f}"
            rows.append((GREEN, [_num(i), "SOXL", "LOC매수", f"${lim:,.2f}", f"{qty:,}주", cond], None))
    if not b["orders"] and not b.get("sorders"):
        rows.append((YEL, ["", "", "주문 없음", "", "", "그대로 보유"], None))
    TH, RH, HH, FH = 76, 70, 66, 64
    WH = 60 if warn else 0
    H = TH + WH + 3 * HH + RH * (len(hold) + len(acct) + len(rows)) + FH
    im = Image.new("RGB", (W, H), "white")
    d = ImageDraw.Draw(im)

    def center(text, x0, y0, x1, y1, sz, color="black"):
        f = font(sz)
        while d.textlength(text, font=f) > (x1 - x0) - 16 and sz > 14:
            sz -= 2
            f = font(sz)
        bb = d.textbbox((0, 0), text, font=f)
        d.text(((x0 + x1 - (bb[2] - bb[0])) / 2 - bb[0], (y0 + y1 - (bb[3] - bb[1])) / 2 - bb[1]), text, font=f, fill=color)

    def section(cols, rws, y):
        y0 = y
        d.rectangle([0, y, W, y + HH], fill=HEAD)
        x = 0
        for name, w in cols:
            center(name, x, y, x + w, y + HH, 30, "white")
            x += w
        y += HH
        for bg, cells, colors in rws:
            d.rectangle([0, y, W, y + RH], fill=bg)
            x = 0
            for k, (txt, (_, w)) in enumerate(zip(cells, cols)):
                center(txt, x, y, x + w, y + RH, 32, (colors[k] if colors and colors[k] else "black"))
                x += w
            y += RH
        for yy in [y0] + [y0 + HH + RH * i for i in range(len(rws) + 1)]:
            d.line([0, yy, W, yy], fill="black", width=2)
        x = 0
        for _, w in cols[:-1]:
            x += w
            d.line([x, y0, x, y], fill="black", width=2)
        return y
    d.rectangle([0, 0, W, TH], fill=NAVY)
    center(f"나스닥 주문표 · 미국 {nxt:%m/%d}({wd}) 장", 0, 0, W, TH, 34, "white")
    y = TH
    if warn:
        d.rectangle([0, y, W, y + WH], fill="#fde2e1")
        center(re.sub(r"^[^\w$(]+", "", warn.split("\n")[0])[:60], 0, y, W, y + WH, 26, "#b3261e")
        y += WH
    y = section(COLS_H, hold, y)
    y = section(COLS_A, acct, y)
    y = section(COLS_O, rows, y)
    d.rectangle([0, 0, W - 1, H - 1], outline="black", width=2)
    regime = "하락장" if fin["bear"] else ("상승장·8주선 복귀" if b["q0"] < b["ma250"] else "상승장")
    Lm = float(fin["Lm"])
    goal = f"숏 {SHORT} {abs(Lm) / SHORT_K * 100:.0f}%" if Lm < 0 else (f"TQQQ {Lm / 3 * 100:.0f}%" if Lm > 0 else "현금 100%")
    center(f"{b['last']:%m/%d} 종가 기준 · QQQ {b['q0']:.2f} · 가격은 TQQQ·{SHORT} 자체 가격으로 입력 · 조건은 QQQ 종가 참고",
           0, y, W, H, 22, "#444444")
    buf = BytesIO()
    im.save(buf, "PNG")
    return buf.getvalue()


def send_photo(png, caption=""):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat or not png:
        return
    bd = f"----nasdaqbot{int(time.time() * 1000)}"
    parts = []
    for k, v in (("chat_id", str(chat)), ("caption", caption[:1000])):
        parts.append(f"--{bd}\r\nContent-Disposition: form-data; name=\"{k}\"\r\n\r\n{v}\r\n".encode())
    parts.append(f"--{bd}\r\nContent-Disposition: form-data; name=\"photo\"; filename=\"ticket.png\"\r\nContent-Type: image/png\r\n\r\n".encode())
    parts.append(png)
    parts.append(f"\r\n--{bd}--\r\n".encode())
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendPhoto", data=b"".join(parts),
                                 headers={"Content-Type": f"multipart/form-data; boundary={bd}"})
    urllib.request.urlopen(req, timeout=60)


def send_ticket(text, png, caption=""):
    """v21_5: 표 이미지 한 장(+ 꼭 알아야 할 것만 설명) — 이미지가 안 되면 글 주문표"""
    if png:
        try:
            send_photo(png, caption)
            return
        except Exception as e:  # noqa: BLE001
            print("사진 전송 실패:", e)
    send_telegram(text)


def send_telegram(text):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        print(text)
        return
    for i in range(0, len(text), 3900):
        data = urllib.parse.urlencode(dict(chat_id=chat, text=text[i:i + 3900])).encode()
        urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data), timeout=30)


def data_fresh(expect):
    """야후 일봉이 expect(뉴욕 날짜) 장까지 들어왔는지 (QQQ·TQQQ·PSQ·^IXIC 모두, ^IXIC 거래량 포함)"""
    _cache.clear()
    ok = True
    for t in ("QQQ", "TQQQ", SHORT, "%5EIXIC") + (("SOXL", "SOXX") if SOXL_CFG["on"] else ()) + (("%5EVIX", "%5EVIX3M") if PARAMS.get("ovl") else ()) + (("SMH",) if PARAMS.get("semi") else ()):
        r = live_loader(t)["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        if not r.get("timestamp"):
            return False
        from zoneinfo import ZoneInfo
        d = dt.datetime.fromtimestamp(r["timestamp"][-1], ZoneInfo("America/New_York")).date()
        ok &= d >= expect and q["close"][-1] is not None and (t != "%5EIXIC" or bool(q["volume"][-1]))
    return ok


def main(dry=False, as_of=None, wait=True, note=None):
    warn, session, fresh, tonight = None, None, None, None
    if LIVE and as_of is None:
        expect = last_done_session()
        deadline = time.time() + (25 * 60 if wait else 0)
        fresh = data_fresh(expect)
        while not fresh and time.time() < deadline:
            time.sleep(300)
            fresh = data_fresh(expect)
        if not fresh:
            warn = (f"⚠️ 데이터에 미국 {expect:%m/%d} 장이 아직 없음 → 아래는 그 전 종가 기준. "
                    "들어오면 새 주문표가 자동으로 옴(평일 21:30까지 30분마다 확인). 임시 휴장이 아니었다면 이걸로 주문 넣지 마세요")
        tonight = tonight_session(now_et())
        if not is_session(tonight) and not warn:
            session = next_session(tonight)
            warn = f"💤 오늘 밤(미국 {tonight:%m/%d})은 휴장 — 주문 넣지 마세요. 아래는 다음 장 {session:%m/%d}용"
    import fcntl
    with open(LOCK, "w") as lk:            # 감시 봇의 '보유' 재계산과 동시에 상태를 쓰지 않게
        fcntl.flock(lk, fcntl.LOCK_EX)
        out = _finish(dry, as_of, note, warn, session)
    if tonight is not None and not dry:     # v21_2: 보낸 기록 (자동 재시도가 같은 밤 주문표를 또 보내지 않게)
        save_json(SENT, dict(night=str(tonight), expect=str(expect), fresh=bool(fresh), sent=True, at=now_et().isoformat(timespec="seconds")))
    return out


def _kst(t):
    from zoneinfo import ZoneInfo
    return t.astimezone(ZoneInfo("Asia/Seoul"))


AUTO_FINAL = (17, 0)        # v21_2: 한국 17:00까지 데이터가 안 들어오면 그 전 종가 기준(경고) 주문표를 보냄


def main_auto(now=None):
    """v21_2 자동 실행(평일 한국 10:00~21:30, 30분마다):
    - 오늘 밤 장 주문표를 데이터 다 들어온 판으로 이미 보냈으면 아무것도 안 함
    - 데이터가 다 들어왔으면 주문표 보냄 (주문 계산은 v21과 같음)
    - 안 들어왔으면: 첫 번째만 '⏳ 데이터 늦음' 한 줄, 17:00에는 그 전 종가 기준 + 경고 주문표, 그 뒤 들어오면 새 주문표 한 번 더"""
    import fcntl
    with open(LOCK + ".auto", "w") as lk:          # 타이머·설치가 겹쳐 돌아도 한 번만 보내게
        fcntl.flock(lk, fcntl.LOCK_EX)
        return _auto(now or now_et())


def _auto(now):
    k = _kst(now)
    tonight, expect = tonight_session(now), last_done_session(now)
    mk = load_json(SENT) or {}
    same = mk.get("night") == str(tonight)
    if same and mk.get("fresh"):
        print(f"오늘 밤(미국 {tonight}) 주문표 이미 보냄 -> 건너뜀")
        return "skip"
    final = (k.hour, k.minute) >= AUTO_FINAL
    fresh = data_fresh(expect)
    if not fresh:
        if same and mk.get("sent"):
            print("그 전 종가 기준 주문표 이미 보냄, 데이터 기다리는 중")
            return "wait"
        if not final:
            if not (same and mk.get("notice")):
                send_telegram(f"⏳ 미국 {expect:%m/%d} 장 데이터가 아직 다 안 들어옴 → 30분마다 다시 확인해서 들어오는 대로 주문표 보냄"
                              "(17:00까지 안 들어오면 그 전 종가 기준 + 경고). 주문표 오기 전엔 주문 넣지 마세요")
                save_json(SENT, dict(night=str(tonight), expect=str(expect), fresh=False, sent=False, notice=True, at=now.isoformat(timespec="seconds")))
            print("데이터 아직 없음 -> 다음 시도")
            return "wait"
    note = "🔄 데이터가 늦게 들어와 다시 만든 주문표 — 아까 주문표 대신 이걸로 (이미 건 주문은 수정)" if (same and mk.get("sent")) else None
    main(dry=False, wait=False, note=note)
    return "sent"


def _finish(dry, as_of, note, warn, session):
    b = build(as_of)
    if note:
        warn = note + ("\n" + warn if warn else "")
    text = message(b, session=session, warn=warn)
    try:
        png = ticket_png(b, warn)
    except Exception as e:  # noqa: BLE001
        print("표 이미지 실패:", e)
        png = None
    if png:
        open(LAST_PNG, "wb").write(png)
    if not dry:
        open(LAST_TXT, "w").write(text)
        save_state(b["st"])
        if b["sync_used"] and os.path.exists(SYNC):
            os.replace(SYNC, SYNC + ".used")
        row = dict(date=str(b["last"].date()), eq_usd=b["eqv"], ht=b["st"]["ht"], hp=b["st"]["hp"], cash=b["st"]["cash"], q=b["q0"],
                   fills=json.dumps(b["fills"], ensure_ascii=False, default=float), orders=json.dumps(b["st"]["ticket"]["orders"], ensure_ascii=False))
        pd.DataFrame([row]).to_csv(LOG, mode="a", header=not os.path.exists(LOG), index=False)
        send_ticket(text, png, "\n".join(action_lines(b, warn, session)))
    else:
        print(text)
    return b, text


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="데이터 연결만 확인")
    ap.add_argument("--dry", action="store_true", help="보내지 않고 화면에만")
    ap.add_argument("--local", action="store_true", help="로컬 데이터로 (테스트)")
    ap.add_argument("--as-of", default=None, help="테스트: 이 날짜까지 데이터만 사용")
    ap.add_argument("--save", action="store_true", help="테스트: 상태 저장(텔레그램 없이)")
    ap.add_argument("--nowait", action="store_true", help="데이터 늦어도 기다리지 않음")
    ap.add_argument("--init-avg", default=None, help="v21_3 설치 때 한 번: 'TQQQ 301 49.24' = 지금 TQQQ가 301주이고 평단이 아직 없으면 49.24로")
    ap.add_argument("--auto", action="store_true", help="v21_2 자동 실행(타이머): 데이터 다 들어온 첫 시각에 한 번, 17:00 마지막")
    ap.add_argument("--hold", default=None, help="비상용: 서버 없이 실계좌 보유로 바로 주문표 (예: \"TQQQ 10 PSQ 0 현금 14000\")")
    a = ap.parse_args()
    if a.init_avg:
        import fcntl
        sym, n, px = a.init_avg.split()
        with open(LOCK, "w") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            st = load_state()
            key = "ht" if sym == "TQQQ" else "hp"
            if st and not (st.get("avg") or {}).get(sym) and abs(st.get(key, 0) - float(n)) < 0.5:
                st["avg"] = dict(st.get("avg") or {}, **{sym: float(px)})
                save_state(st)
                print(f"  평단 시작값: {sym} {float(n):.0f}주 ${float(px):.2f}")
            else:
                print(f"  평단 시작값 건너뜀(이미 있거나 수량이 {n}주가 아님) → 필요하면 텔레그램 '평단 {sym} 금액'")
        sys.exit(0)
    if a.hold:          # 비상 실행: 상태 파일 없이 보유만으로 계산 (전략 판단은 시장 데이터만으로 다시 계산되므로 결과 동일)
        import re as _re
        v = {k: float(_re.search(rx, a.hold, _re.I).group(1).replace(",", "")) for k, rx in
             (("ht", r"TQQQ\s*([\d,.]+)"), ("hp", r"(?:PSQ|QID|SQQQ)\s*([\d,.]+)"), ("cash", r"(?:현금|cash|\$)\s*\$?([\d,.]+)"))}
        if os.path.exists(STATE):
            os.replace(STATE, STATE + ".before_hold")
        save_state(dict(start=str(dt.date.today()), capital_krw=CAPITAL_KRW, fx_start=1.0, ht=v["ht"], hp=v["hp"], cash=v["cash"],
                        units=None, peak=1.0, mdd=0.0, sides="both", ticket=None, ref=None))
        a.dry = not (os.environ.get("TELEGRAM_TOKEN") and os.environ.get("TELEGRAM_CHAT_ID"))
    if not a.local:
        E.LOADER = live_loader
        LIVE = True
    try:
        if a.check:
            q = raw_close("QQQ")
            print("QQQ 마지막 종가일:", q.index[-1].date(), q.close.iloc[-1], "| ^IXIC:", raw_close("%5EIXIC").index[-1].date(),
                  "| 마지막 완료 장:", last_done_session(), "| 다음 장:", next_session(now_et().date() - dt.timedelta(days=1)))
        elif a.auto:
            main_auto()
        elif a.save:
            b = build(a.as_of)
            save_state(b["st"])
            print(message(b))
        else:
            main(dry=a.dry, as_of=a.as_of, wait=not (a.nowait or a.hold))
    except Exception as e:  # noqa: BLE001
        msg = f"⚠️ 나스닥 주문표 봇 오류: {e!r}\n→ 오늘은 주문 넣지 말고 확인 필요"
        print(msg)
        quiet = False
        if a.auto:                      # v21_2: 자동 재시도 중 오류는 17:00 이후 첫 번째만 알림 (30분 뒤 다시 시도하므로)
            _n = now_et()
            _mk = load_json(SENT) or {}
            quiet = (_kst(_n).hour, _kst(_n).minute) < AUTO_FINAL or _mk.get("err") == str(tonight_session(_n))
            if not quiet:
                save_json(SENT, dict(_mk, err=str(tonight_session(_n))))
        if not a.dry and not a.check and not quiet:
            try:
                send_telegram(msg)
            except Exception:  # noqa: BLE001
                pass
        raise
