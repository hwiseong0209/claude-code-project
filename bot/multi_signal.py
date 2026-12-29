#!/usr/bin/env python3
"""여러 신호 알림 봇 (master_v3). 텔레그램으로 보내기만 함, 주문은 사람이 직접.

신호 6개를 한 통장으로. 우선순위(한 번 평균 수익 높은 순, research/strategy2b/kr_fix.py):
  ★코스닥(KODEX 코스닥150레버리지 자기 RSI, 전략 1) > 속슬(전략 1) > KORU(전략 1) > ★코스피->KORU 전액 > ★나스닥(QQQ)->TQQQ 전액 > UPRO(전략 1)
통장: 비어 있으면 온 신호를 삼. 더 높은 신호가 오면 들고 있던 것을 팔고 갈아탐. 낮은 신호는 무시(many_pri.macct와 같음).
알림: 봉 끝나기 10분 전(신호가 있든 없든. 🟢 지금 값이면 신호 / ⚠️ 1% 안쪽 / ❌ 멀다, 기준 가격으로), 봉 끝난 뒤(신호 없음도), 매매 순간.
계산은 sig_core(시험과 같은 코드). 속슬은 soxl_signal의 상태 기계를 그대로 씀(따로 검증된 것).
자료: 미국 = 야후 1분봉을 15분봉으로(4-20시. 야후 15분봉 기록은 19시대가 빠져 있어 처음 한 번 29일 전보다 옛날 것만 씀),
      한국 = 네이버 1분봉 + (처음 한 번) 야후 1시간봉·일봉. 끝난 봉은 multi_bars.pkl에 얼려 둠(다시 받아도 안 바뀜).
"""
import argparse
import datetime as dt
import json
import os
import sys
import time
import urllib.request

import numpy as np
import pandas as pd

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import sig_core as S  # noqa: E402

DIR = os.environ.get("MULTI_STATE_DIR", HERE)
STATE = os.path.join(DIR, "multi_state.json")
BARS = os.path.join(DIR, "multi_bars.pkl")
PRI = ["KQ", "SOXL", "KORU", "KK", "NQ", "UPRO"]
RANK = {k: i for i, k in enumerate(PRI)}
NAME = {"KQ": "★코스닥", "SOXL": "속슬", "KORU": "KORU", "KK": "★코스피→KORU", "NQ": "★나스닥→TQQQ", "UPRO": "UPRO"}
GOOD = {"KQ": "코스닥150레버리지", "SOXL": "속슬", "KORU": "KORU", "KK": "KORU", "NQ": "TQQQ", "UPRO": "UPRO"}
SIGN = {"KK": "코스피 ", "NQ": "QQQ "}
FEE = {"KQ": .0023}
HALF = {"KQ", "SOXL", "KORU", "UPRO"}
US = ["KORU", "UPRO", "QQQ", "TQQQ"]
KR = {"KQ": "233740", "KK": "KOSPI"}
Q15, H1, M1 = pd.Timedelta("15min"), pd.Timedelta("1h"), pd.Timedelta("60s")
GRACE, LATE, PRE = 65, 600, 600
FREEZE = pd.Timedelta("45min")        # 미국 15분봉은 끝나고 이만큼 지나면 얼림
KEEP_DAYS = 400


def empty():
    return pd.DataFrame({"o": [], "c": []}, index=pd.DatetimeIndex([]), dtype=float)


def fee(k):
    return FEE.get(k, .002)


def ny(ts):
    return pd.Timestamp(ts, unit="s", tz="UTC").tz_convert("America/New_York").tz_localize(None)


def kst(ts):
    return pd.Timestamp(ts, unit="s", tz="UTC").tz_convert("Asia/Seoul").tz_localize(None)


def k2n(t):
    return pd.Timestamp(t).tz_localize("Asia/Seoul").tz_convert("America/New_York").tz_localize(None)


def n2k(t):
    """뉴욕 시각(시간대 없는) -> 한국 시각. 11월 서머타임 끝나는 밤 1시대는 두 번 있어서 앞의 것으로"""
    return pd.Timestamp(t).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").tz_convert("Asia/Seoul").tz_localize(None)


def n2s(t):
    """뉴욕 시각(시간대 없는) -> 초"""
    return int(pd.Timestamp(t).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward").timestamp())


def hm(t_ny):
    return f"{n2k(t_ny):%H:%M}"


def money(k, x):
    return f"{x:,.0f}원" if k == "KQ" else f"${x:,.2f}"


def sigmoney(k, x):
    """신호를 보는 상품의 가격(★코스피는 지수, ★나스닥은 QQQ)"""
    return f"{x:,.0f}원" if k == "KQ" else (f"코스피 {x:,.2f}" if k == "KK" else f"{SIGN.get(k, '')}${x:,.2f}")


# ---------- 자료 받기 ----------
class Net:
    """실제 가격 받기. 실패하면 예외"""
    @staticmethod
    def _get(u, t=25):
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=t) as f:
            return json.load(f)

    def yahoo(s, sym, iv, rng, tz, prepost=True):
        err = None
        for h in ("query1", "query2"):
            try:
                span = f"range={rng}" if isinstance(rng, str) else f"period1={int(rng[0])}&period2={int(rng[1])}"
                j = s._get(f"https://{h}.finance.yahoo.com/v8/finance/chart/{sym}?interval={iv}&{span}" + ("&includePrePost=true" if prepost else ""))["chart"]["result"][0]
                if not j.get("timestamp"):
                    return empty()
                q = j["indicators"]["quote"][0]
                ix = pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert(tz).tz_localize(None)
                return pd.DataFrame({"o": q["open"], "c": q["close"]}, index=ix).dropna(subset=["c"])
            except Exception as e:  # noqa: BLE001
                err = e
        raise err

    def us15(s, sym, now_ny):
        """처음 한 번: 야후 15분봉 60일(옛날 날은 19시대가 빠져 있음)"""
        d = s.yahoo(sym, "15m", "60d", "America/New_York")
        d.index = d.index.floor(Q15); d = d[~d.index.duplicated(keep="last")]; d["o"] = d.o.fillna(d.c)
        return d[(d.index.weekday < 5) & (d.index.hour >= 4) & (d.index.hour < 20) & (d.index + M1 <= now_ny)].astype(float)

    def us1m(s, sym, a_s, b_s):
        """야후 1분봉 [a_s, b_s)(초), 7일씩 나눠 받음. 마지막 것은 아직 만들어지는 중일 수 있음"""
        fr, t = [], a_s
        while t < b_s:
            u = min(t + 7 * 86400, b_s); fr.append(s.yahoo(sym, "1m", (t, u), "America/New_York")); t = u
        d = pd.concat(fr) if fr else empty()
        d.index = pd.DatetimeIndex(d.index).floor(M1); d = d[~d.index.duplicated(keep="last")].sort_index(); d["o"] = d.o.fillna(d.c)
        return d.astype(float)

    def kr_yahoo(s, code):
        sym = {"233740": "233740.KS", "KOSPI": "^KS11"}[code]
        h = s.yahoo(sym, "60m", "730d", "Asia/Seoul", prepost=False); d = s.yahoo(sym, "1d", "2y", "Asia/Seoul", prepost=False)
        h.index = h.index.floor(H1); h = h[~h.index.duplicated(keep="last")]; h["o"] = h.o.fillna(h.c)
        d.index = d.index.normalize(); d = d[~d.index.duplicated(keep="last")]
        return h.astype(float), d.c.astype(float)

    def kr_min(s, code, since_kst, now_kst):
        kind = "index" if code == "KOSPI" else "item"
        j = s._get(f"https://api.stock.naver.com/chart/domestic/{kind}/{code}/minute?startDateTime={since_kst:%Y%m%d}0900&endDateTime={now_kst:%Y%m%d%H%M%S}")
        if not j:
            return empty()
        d = pd.DataFrame(j); d.index = pd.to_datetime(d.localDateTime, format="%Y%m%d%H%M%S")
        d = d.rename(columns={"openPrice": "o", "currentPrice": "c"})[["o", "c"]].astype(float)
        return d[d.index <= now_kst]


def agg15(mn, now):
    """미국 1분봉 -> 15분봉(평일 4-20시, 시작한 지 1분 지난 것)"""
    if not len(mn):
        return empty()
    g = mn.groupby(mn.index.floor(Q15)); z = pd.DataFrame({"o": g.o.first(), "c": g.c.last()})
    return z[(z.index.weekday < 5) & (z.index.hour >= 4) & (z.index.hour < 20) & (z.index + M1 <= now)]


def hours(mn):
    """1분봉 -> 1시간봉(15시 칸은 15:30 동시호가까지)"""
    if not len(mn):
        return empty()
    g = mn.groupby(mn.index.floor(H1)); return pd.DataFrame({"o": g.o.first(), "c": g.c.last()})


def day_done(mn_day, day, now_k):
    """한국 하루가 끝났나: 15:30 동시호가 1분봉이 끝났거나 다음 날"""
    return now_k.normalize() > day or (len(mn_day) and mn_day.index[-1] >= day + pd.Timedelta(hours=15, minutes=30) and now_k >= day + pd.Timedelta(hours=15, minutes=31))


class Store:
    """끝난 봉을 얼려 두는 곳. us[sym] = 15분봉(뉴욕), kr[code] = dict(h 1시간봉(한국), dc 야후로 채운 날의 공식 종가)"""
    def __init__(s, path):
        s.path = path; s.us, s.kr = {}, {}
        if path and os.path.exists(path):
            x = pd.read_pickle(path); s.us, s.kr = x["us"], x["kr"]

    def save(s):
        if s.path:
            tmp = s.path + ".tmp"; pd.to_pickle(dict(us=s.us, kr=s.kr), tmp); os.replace(tmp, s.path)

    def us_frame(s, sym, fresh, now):
        """얼린 것 + 새로 받은 것(얼린 것보다 뒤만). 끝난 지 FREEZE 지난 15분봉은 얼림"""
        old = s.us.get(sym)
        if old is not None and len(old):
            fresh = fresh[fresh.index > old.index[-1]]
        z = fresh if old is None or not len(old) else pd.concat([old, fresh])
        s.us[sym] = z[(z.index + Q15 + FREEZE <= now) & (z.index >= now - pd.Timedelta(days=KEEP_DAYS))]
        return z

    def kr_need(s, code):
        return code not in s.kr

    def kr_seed(s, code, h, dc, first_naver_day):
        """야후 1시간봉·일봉으로 네이버 이전 날을 채움"""
        h = h[h.index.normalize() < first_naver_day]; dc = dc[(dc.index < first_naver_day) & dc.index.isin(h.index.normalize().unique())]
        s.kr[code] = dict(h=h, dc=dc)                      # 일봉이 빠진 날은 1시간봉 종가 그대로(시험과 같음)

    def kr_frame(s, code, mn, now_k):
        """얼린 날 + 네이버 1분봉의 날. 끝난 날은 얼림. 돌려줌: (1시간봉, 공식 종가 고칠 날, 끝난 1분봉, 1분봉 전부)"""
        k = s.kr[code]; last = k["h"].index[-1].normalize() if len(k["h"]) else pd.Timestamp(0)
        done = mn[mn.index + M1 <= now_k]; new = done[done.index.normalize() > last]
        for day, g in new.groupby(new.index.normalize()):
            if day_done(g, day, now_k):
                k["h"] = pd.concat([k["h"], hours(g)]); last = day
        h = k["h"][k["h"].index >= now_k - pd.Timedelta(days=KEEP_DAYS + 400)]; k["h"] = h
        live = done[done.index.normalize() > last]
        z = pd.concat([h, hours(live)]) if len(live) else h
        return z, k["dc"], done, mn


# ---------- 상품별 상태 ----------
def flats(t_last_end, s_form):
    """마지막 봉 끝 ~ 지금 봉 시작 사이의 밤 칸(가격 그대로인 봉) 수: core.P와 같은 규칙"""
    n, t = 0, pd.Timestamp(t_last_end)
    while t < s_form:
        if (t.hour >= 20 and t.weekday() in (6, 0, 1, 2, 3)) or (t.hour < 4 and t.weekday() < 5):
            n += 1
        t += pd.Timedelta(hours=4)
    return n


def done15(z, now):
    """끝난 15분봉만"""
    return z[z.index + Q15 + M1 <= now]


def us_cut(zc, now, lastmin, market=None):
    """미국: 봉을 만들 때 쓸 자료의 끝(cut)과 지금 만들어지는 봉 시작. 바로 앞 봉은 GRACE 뒤 그 상품의 마지막 1분봉(끝 1분 전 것)이 들어왔으면 확정.
    거래가 드문 상품(UPRO는 장외 마지막 1분에 거래가 없는 날이 절반)은 다른 상품의 마지막 1분이 들어온 뒤 1분 더 기다려 확정(그 1분에 거래가 없었던 것). 아니면 LATE."""
    s_now = now.floor(pd.Timedelta(hours=4)); last = s_now - pd.Timedelta(hours=4); fin = s_now - M1
    has_last = ((zc.index >= last) & (zc.index < s_now)).any()
    done = (not has_last or now >= s_now + pd.Timedelta(seconds=LATE)
            or (now >= s_now + pd.Timedelta(seconds=GRACE) and lastmin is not None and lastmin >= fin)
            or (now >= s_now + pd.Timedelta(seconds=GRACE + 60) and market is not None and market >= fin))
    return (s_now if done else last), s_now


def kr_cut(mn, now):
    """한국(한국 시각): (cut, 지금 봉 시작, 지금 봉 끝). 9-13시 봉은 12:59 1분봉, 오후 봉은 15:30 동시호가 1분봉이 들어오면(또는 LATE 뒤) 확정"""
    d = now.normalize(); A, B, E = d + pd.Timedelta(hours=9), d + pd.Timedelta(hours=13), d + pd.Timedelta(hours=15, minutes=30)
    g, late = pd.Timedelta(seconds=GRACE), pd.Timedelta(seconds=LATE)
    last = mn.index[-1] if len(mn) else None
    if now < B:
        return A, A, B
    if now < E:
        ok = now >= B + late or (now >= B + g and last is not None and last >= B - M1)
        return (B if ok else A), B, E
    ok = now >= E + late or (now >= E + g and last is not None and last >= E)
    return (A + pd.Timedelta(days=1), A + pd.Timedelta(days=1), B + pd.Timedelta(days=1)) if ok else (B, B, E)


def kr_end(t):
    """한국 봉 시작 -> 끝(한국 시각)"""
    return t + (pd.Timedelta(hours=4) if t.hour == 9 else pd.Timedelta(hours=2, minutes=30))


def product(k, D, now, soxl):
    """한 상품의 지금 상태. now = 뉴욕 시각. T 거래(시각은 뉴욕), st 끝까지 간 상태, c 지금 봉 앞까지의 종가, price 지금 가격,
    b 지금 봉 끝, active 지금 봉에 자료가 있나, last_e 확정된 마지막 봉 끝, live/stop_e 아직 확정 안 된 봉 안의 끝난 하위 봉(손절 보기)"""
    if k == "SOXL":
        return soxl
    o = dict(k=k)
    if k in ("KORU", "UPRO", "NQ"):
        sym = "QQQ" if k == "NQ" else k; z = D[sym]; zc = done15(z, now); lm = D.get("lastmin", {}); mk = max([v for v in lm.values() if v is not None], default=None); cut, s_form = us_cut(zc, now, lm.get(sym), mk); p = S.us_bars(zc[zc.index < cut])
        nflat = flats(p.e[-1], s_form) if cut == s_form else 0; fo = z[z.index >= s_form].o
        o.update(c=np.r_[p.c, [p.c[-1]] * nflat], price=float(z.c.iloc[-1]), b=s_form + pd.Timedelta(hours=4),
                 active=bool(s_form.weekday() < 5 and 4 <= s_form.hour < 20 and len(fo)), bar_open=float(fo.iloc[0]) if len(fo) else None, last_e=p.e[-1],
                 pend=s_form if cut != s_form else None)
        if k != "NQ":
            T, st = S.half(p, fee(k), t0="2000")
            o.update(T=T, st=st, live=zc[(zc.index >= cut) & (zc.index < cut + pd.Timedelta(hours=4))], stop_e=cut + pd.Timedelta(hours=4))
            return o
        ts = pd.DatetimeIndex(p.e); nxt = cut + pd.Timedelta(hours=4)
    else:                                                   # KQ, KK: 한국 봉
        z, dc, mn, raw = D[k]; now_k = n2k(now); cut, s_form, b = kr_cut(mn, now_k); p = S.kr_bars(z[z.index < cut], dc); ts = S.kr_ts(p)
        today = raw[raw.index >= s_form]; nxt = k2n(kr_end(cut))
        o.update(c=p.c, price=float(raw.c.iloc[-1]) if len(raw) else float(p.c[-1]), b=k2n(b), active=bool(len(today)) and now_k < b,
                 bar_open=float(today.o.iloc[0]) if len(today) else None, last_e=ts[-1], pend=k2n(kr_end(cut)) if kr_end(cut) <= now_k else None)
        if k == "KQ":
            T, st = S.half(p, fee(k), t0="2000")
            for x in T:                                     # 시각을 진짜 봉 끝으로(오후 봉은 15:30)
                x.update(d=ts[x["i"]], e=ts[x["j"]], legs=[(ts[x["i"]], ts[x["j"]], x["legs"][0][2], x["p1"])] + ([(ts[x["k2"]], ts[x["j"]], x["legs"][1][2], x["p2"])] if x["p2"] else []))
            zz = z[(z.index >= cut) & (z.index < kr_end(cut))]
            fin = [(t.hour < 15 and t + H1 + M1 <= now_k) or (t.hour == 15 and ((mn.index >= t.normalize() + pd.Timedelta(hours=15, minutes=30)).any() or now_k >= t.normalize() + pd.Timedelta(hours=15, minutes=40))) for t in zz.index]
            o.update(T=T, st=st, live=zz[np.array(fin, bool)] if len(zz) else zz, stop_e=nxt)
            return o
    tz_ = D["KORU" if k == "KK" else "TQQQ"]; zc = done15(tz_, now)    # tz_ = 시작한 하위 봉(시가는 확정, 마지막 종가는 아직 움직임)
    T, st = S.full(p, tz_, fee(k), ts=ts, bl=Q15, t0="2000")
    for x in T:
        x["sig_t"] = ts[x["i"]]; x["sell_t"] = ts[x["j"]] if (x["w"] == "매도" or x.get("sell_at") is not None) else None
    o.update(T=T, st=st, tprice=float(tz_.c.iloc[-1]), zs=tz_, nzc=len(zc), nxt=nxt)
    if st.get("wait"):
        o["pending"] = ts[st["wait"]["i"]]
    return o


def live_stop(o):
    """열린 거래가 아직 확정 안 된 봉의 끝난 하위 봉에서 손절가에 닿았는지(시험과 같은 첫 종가). (시험의 끝 시각, 가격, 알 수 있게 된 시각)"""
    pos = o["st"].get("pos")
    if not pos:
        return None
    lim = pos["p1"] * .8
    if o["k"] in HALF:
        q = o["live"]; hit = q[q.c <= lim]
        return (o["stop_e"], float(hit.c.iloc[0])) if len(hit) else None
    zs = o["zs"]; q = zs.iloc[pos["k"]:o["nzc"]]; q = q[q.index + Q15 <= o["nxt"]]; hit = q[q.c <= lim]
    return (hit.index[0] + Q15, float(hit.c.iloc[0])) if len(hit) else None


# ---------- 기준 가격 ----------
def mark(cond_now, near):
    return "🟢" if cond_now else ("⚠️" if near else "❌")


def levels(o, held):
    """이번 봉 마감 때 볼 가격: [(표시, 글)]"""
    k, c, P = o["k"], o["c"], o["price"]; st = o["st"]; pos = st.get("pos"); out = []
    if len(c) < 20:
        return out
    if pos is None:
        if o.get("pending") is not None:
            return [("🟢", f"{NAME[k]} 신호 나옴 → {GOOD[k]} 다음 시작가에 전액")]
        if not st.get("arm"):
            return [("⏸", f"{NAME[k]} 손절 뒤 쉬는 중 (RSI가 30 위로 갔다 와야 다시)")]
        X = S.px(c, 30); what = "1차 매수" if k in HALF else f"→ {GOOD[k]} 전액"
        return [(mark(P <= X, P <= X * 1.01), f"{NAME[k]} {what} · {sigmoney(k, X)} 이하로 끝나면 (지금 {sigmoney(k, P)})")]
    if not held:
        return out
    if k in HALF:
        Sx = max(S.px(c, 40), pos["av"] * (1 + fee(k)) * 1.0001)
        out.append((mark(P >= Sx, P >= Sx * .99), f"{NAME[k]} 매도 · {sigmoney(k, Sx)} 이상으로 끝나면 (지금 {sigmoney(k, P)})"))
        if not pos["p2"]:
            X2 = min(S.px(c, pos["r1"]), pos["p1"], o["bar_open"] if o.get("bar_open") else np.inf)
            out.append((mark(P < X2, P < X2 * 1.01), f"{NAME[k]} 2차 매수 · {sigmoney(k, X2)} 미만 음봉으로 끝나면 (지금 {sigmoney(k, P)})"))
    elif pos.get("sell_at") is None:
        X40 = S.px(c, 40); tp = pos["p1"] * (1 + fee(k)); tP = o["tprice"]
        out.append((mark(P >= X40 and tP > tp, P >= X40 * .99 and tP > tp * .99),
                    f"{NAME[k]} 매도 · {sigmoney(k, X40)} 이상으로 끝나고 {GOOD[k]} {money(k, tp)} 위면 (지금 {sigmoney(k, P)} / {money(k, tP)})"))
    return out


# ---------- 사건과 글 ----------
def events(P, t0):
    """모든 사건: (시각, 종류, 상품, 가격, 열쇠, 거래, 묶을 봉 끝 또는 None=따로)"""
    E = []
    for k in PRI:
        for x in P[k]["T"]:
            d = pd.Timestamp(x["d"])
            if d < t0:
                continue
            base = f"{k}|{d.isoformat()}"
            if x["w"] == "손절":
                E.append((pd.Timestamp(x.get("seen_t", x["e"])), "손절", k, x["x"], base + "|손절", x, None))
            if k in ("KK", "NQ"):
                sg = pd.Timestamp(x["sig_t"]); now_buy = d - sg < pd.Timedelta(minutes=20)
                E.append((sg, "신호", k, None, f"{k}|sig|{sg.isoformat()}", x, sg))
                E.append((d, "1차", k, x["p1"], base + "|1차", x, sg if now_buy else None))
                if x.get("sell_t") is not None:
                    se = pd.Timestamp(x["sell_t"]); E.append((se, "매도신호", k, None, base + "|매도신호", x, se))
                    if x["w"] == "매도":
                        e = pd.Timestamp(x["e"]); E.append((e, "매도", k, x["x"], base + "|매도", x, se if e - se < pd.Timedelta(minutes=20) else None))
            else:
                E.append((d, "1차", k, x["p1"], base + "|1차", x, d))
                if x.get("k2", -1) >= 0:
                    t2 = pd.Timestamp(x["legs"][1][0]); E.append((t2, "2차", k, x["p2"], base + "|2차", x, t2))
                if x["w"] == "매도":
                    e = pd.Timestamp(x["e"]); E.append((e, "매도", k, x["x"], base + "|매도", x, e))
        if k in ("KK", "NQ") and P[k].get("pending") is not None:
            sg = pd.Timestamp(P[k]["pending"]); E.append((sg, "신호", k, None, f"{k}|sig|{sg.isoformat()}", None, sg))
    return E


ORD = {"매도": 0, "손절": 0, "매도신호": 1, "신호": 2, "1차": 3, "2차": 4}


def held(hold, t, k, tr, strict):
    """거래 tr(상품 k)을 시각 t에 통장이 들고 있었나. hold = [(산 시각, 상품)]"""
    d = pd.Timestamp(tr["d"])
    if (d, k) not in hold:
        return False
    return not any(d < a and (a < t if strict else a <= t) and b != k for a, b in hold)


def prio_note(k, cur):
    if not cur or cur[2] == k:
        return ""
    return f" ({GOOD[cur[2]]} 팔고 갈아탐)" if RANK[k] < RANK[cur[2]] else f" ({NAME[cur[2]]} 보유 중이라 안 삼)"


def avg_of(x):
    return 2 / (1 / x["p1"] + 1 / x["p2"]) if x.get("p2") else x["p1"]


def event_text(t, kind, k, x, tr, took, hold, cur):
    """사건 한 줄과 기록(시험용). 글이 없으면 ('', None)"""
    n, g = NAME[k], GOOD[k]
    if kind == "신호":
        if tr is None:
            return f"🟢 {n} 신호 → {g} 전액 매수, 다음 시작가(미국 프리장 4시 시작, 한국 18시)에{prio_note(k, cur)}", ("신호", k, t, None, "대기")
        w = took.get((pd.Timestamp(tr["d"]).isoformat(), k))
        if pd.Timestamp(tr["d"]) - t < pd.Timedelta(minutes=20):
            return "", None                                 # 바로 사는 경우는 매수 줄 하나로
        if w and w[0] == "안 삼":
            return f"· {n} 신호 → 안 삼 ({NAME[w[1]]} 보유 중)", ("신호", k, t, None, "안 삼")
        return f"🟢 {n} 신호 → {g} 전액 매수, {hm(tr['d'])} 시작가에", ("신호", k, t, None, "대기")
    if kind == "1차":
        w = took.get((t.isoformat(), k))
        if not w:
            return "", None
        if w[0] == "안 삼":
            return f"· {n} {'1차 ' if k in HALF else ''}신호 → 안 삼 ({NAME[w[1]]} 보유 중)", ("1차", k, t, x, "안 삼|" + w[1])
        head = (f"🔁 {GOOD[w[1]]} 전부 팔고 → " if w[0] == "갈아탐" else "🟢 ") + (f"{n} 1차 매수 (돈의 50%)" if k in HALF else f"{n}: {g} 전액 매수")
        return f"{head} · {money(k, x)}\n   손절 {money(k, x * .8)} 미리 걸어 두기", ("1차", k, t, x, w[0] + ("" if w[1] is None else "|" + w[1]))
    if not held(hold, t, k, tr, kind in ("매도", "손절", "매도신호")):
        return "", None
    if kind == "2차":
        return f"🟢 {n} 2차 매수 (나머지 50%) · {money(k, x)}\n   평단 {money(k, 2 / (1 / tr['p1'] + 1 / x))} · 손절 {money(k, tr['p1'] * .8)} 그대로(수량만 늘리기)", ("2차", k, t, x, "")
    if kind == "매도신호":
        if tr["w"] == "매도" and pd.Timestamp(tr["e"]) - t < pd.Timedelta(minutes=20):
            return "", None
        return f"💰 {n} 매도 신호 → {g} 전부 팔기, 다음 시작가(미국 프리장 4시 시작, 한국 18시)에", ("매도신호", k, t, None, "")
    av = avg_of(tr)
    if kind == "매도":
        return f"💰 {n} 매도 → {g} 전부 팔기 · {money(k, x)} (평단 대비 {x / av - 1 - fee(k):+.1%})", ("매도", k, t, x, "")
    if kind == "손절":
        return f"🛑 {n} 손절 → {g} 전부 팔기 · {money(k, x)} (평단 대비 {x / av - 1 - fee(k):+.1%})", ("손절", k, t, x, "")
    return "", None


def acct_line(cur, P):
    if not cur:
        return "통장: 현금"
    k, x = cur[2], cur[3]; o = P[k]; tp = o.get("tprice", o["price"]); av = avg_of(x) if k in HALF else x["p1"]
    stage = "" if k not in HALF else (" 1차+2차" if x.get("p2") else " 1차")
    return f"통장: {NAME[k]}{stage} 보유 · 평단 {money(k, av)} · 지금 {money(k, tp)} ({tp / av - 1:+.1%}) · 손절 {money(k, x['p1'] * .8)}"


# ---------- 한 번 실행 ----------
def run(st, D, now_s, soxl):
    """한 번 실행(1분마다). D = 가격 자료, soxl = 속슬 상태. 보낼 글 목록. st['rec']에 시험용 기록"""
    now = ny(now_s); out = []; t0 = pd.Timestamp(st["t0"])
    P = {k: product(k, D, now, soxl) for k in PRI}
    for k in PRI:                                       # 아직 확정 안 된 봉의 손절
        if k == "SOXL" or not P[k]["T"] or P[k]["T"][-1]["w"] != "보유":
            continue
        hit = live_stop(P[k])
        if hit:
            x = P[k]["T"][-1]; seen = st.setdefault("stop_seen", {}).setdefault(f"{k}|{pd.Timestamp(x['d']).isoformat()}", now.isoformat())
            P[k]["T"][-1] = dict(x, w="손절", e=hit[0], x=hit[1], seen_t=pd.Timestamp(seen)); P[k]["st"] = dict(pos=None, arm=False)
    for k in PRI:
        for x in P[k]["T"]:
            sk = f"{k}|{pd.Timestamp(x['d']).isoformat()}"
            if x["w"] == "손절" and sk in st.get("stop_seen", {}):
                x["seen_t"] = pd.Timestamp(st["stop_seen"][sk])
    st["stop_seen"] = dict(list(st.get("stop_seen", {}).items())[-100:])
    TR = {k: [x for x in P[k]["T"] if pd.Timestamp(x["d"]) >= t0] for k in PRI}
    dec, cur = S.account(TR, RANK, t0)
    took = {(pd.Timestamp(t).isoformat(), k): (w, prev) for t, w, k, prev in dec}
    hold = [(pd.Timestamp(t), k) for t, w, k, prev in dec if w in ("삼", "갈아탐")]
    seen = set(st.setdefault("ev", [])); pend = {k: P[k].get("pend") for k in PRI}

    def ready(t, k):
        """같은 시각(또는 앞)에 봉이 끝났는데 아직 확정 안 된, 순위가 더 높은 상품이 있으면 기다림(그 상품 신호가 이 결정을 바꿀 수 있음)"""
        return now >= t + pd.Timedelta(seconds=LATE + 120) or not any(pend[j] is not None and pd.Timestamp(pend[j]) <= t for j in PRI if RANK[j] < RANK[k])
    E = sorted([e for e in events(P, t0) if e[4] not in seen and e[0] <= now and ready(e[0], e[2])], key=lambda e: (e[0], ORD[e[1]], RANK[e[2]]))
    grp, solo = {}, []
    for t, kind, k, x, key, tr, g in E:
        seen.add(key); st["ev"].append(key)
        line, rec = event_text(t, kind, k, x, tr, took, hold, cur)
        if rec:
            st.setdefault("rec", []).append([rec[0], rec[1], pd.Timestamp(rec[2]).isoformat(), rec[3], rec[4], now.isoformat(), pd.Timestamp(tr["d"]).isoformat() if tr else None])
        if line:
            (solo if g is None else grp.setdefault(pd.Timestamp(g).isoformat(), [])).append(line)
    st["ev"] = st["ev"][-800:]; st["rec"] = st.get("rec", [])[-3000:]
    # 봉 마감 알림: 그 봉 끝에 봉이 있던 상품이 모두 확정되면(또는 LATE 뒤) 한 번
    exp = st.setdefault("exp", {}); posted = set(st.setdefault("post", []))
    for k in PRI:
        if P[k].get("active"):
            b = pd.Timestamp(P[k]["b"]).isoformat(); exp.setdefault(b, [])
            if k not in exp[b]:
                exp[b].append(k)
    for b in sorted(set(exp) | set(grp)):
        bt = pd.Timestamp(b); ks = exp.get(b, [])
        if b in posted or bt > now:
            continue
        if not (all(pd.Timestamp(P[k]["last_e"]) >= bt for k in ks) or now >= bt + pd.Timedelta(seconds=LATE)):
            continue
        posted.add(b); st["post"].append(b)
        my = grp.pop(b, [])
        if bt < t0 or not (ks or my):
            continue
        quiet = [NAME[k] for k in ks if not any(NAME[k] in l for l in my)]
        L = [f"🔔 {hm(bt)} 마감"] + my + (["신호 없음: " + " · ".join(quiet)] if quiet else []) + [acct_line(cur, P)]
        out.append("\n".join(L))
    for b, my in grp.items():                           # 묶을 마감 알림이 이미 나갔으면 따로
        (solo.extend(my) if b in posted else st.setdefault("hold", {}).setdefault(b, []).extend(my))
    for b in list(st.get("hold", {})):
        if b in posted:
            solo += st["hold"].pop(b)
    if solo:
        out.append("\n".join(solo + [acct_line(cur, P)]))
    for b in [b for b in exp if pd.Timestamp(b) < now - pd.Timedelta(days=2)]:
        exp.pop(b)
    st["post"] = st["post"][-300:]
    # 10분 전 알림
    pre = set(st.setdefault("pre", [])); G = {}
    for k in PRI:
        o = P[k]; b = pd.Timestamp(o["b"])
        if o.get("active") and b - pd.Timedelta(seconds=PRE) <= now < b:
            G.setdefault(b.isoformat(), []).append(k)
    for b, ks in sorted(G.items()):
        if b in pre or pd.Timestamp(b) < t0:
            continue
        st["pre"].append(b); L = []
        for k in ks:
            for m, t in levels(P[k], cur is not None and cur[2] == k):
                L.append(f"{m} {t}" + (prio_note(k, cur) if m in ("🟢", "⚠️") and ("매수" in t or "전액" in t) else ""))
        if L:
            out.append("\n".join([f"⏰ {hm(pd.Timestamp(b))} 마감 10분 전"] + L + [acct_line(cur, P)]))
    st["pre"] = st["pre"][-300:]
    st["hb"] = now_s
    return out


# ---------- 속슬(soxl_signal 그대로) ----------
def soxl_trades(st, events_):
    """속슬 사건을 거래 목록으로 이어 붙임(통장 계산용). 1차·2차·매도 시각은 봉 끝, 손절은 알게 된 시각"""
    L = st.setdefault("soxl_tr", [])
    for e in events_:
        end = (pd.Timestamp(e["s"]) + pd.Timedelta(hours=4)).isoformat()
        if e["kind"] == "1차":
            L.append(dict(d=end, e=end, w="보유", p1=e["x"], p2=0, x=e["x"]))
        elif L and L[-1]["w"] == "보유":
            if e["kind"] == "추매":
                L[-1]["p2"] = e["x"]; L[-1]["t2"] = end
            elif e["kind"] in ("매도", "손절"):
                L[-1].update(e=end if e["kind"] == "매도" else ny(e["t"]).isoformat(), w=e["kind"], x=e["x"])
    st["soxl_tr"] = L[-100:]
    out = []
    for x in st["soxl_tr"]:
        y = dict(x, d=pd.Timestamp(x["d"]), e=pd.Timestamp(x["e"]), k2=1 if x.get("p2") else -1)
        y["legs"] = [(y["d"], y["e"], 0, x["p1"])] + ([(pd.Timestamp(x["t2"]), y["e"], 0, x["p2"])] if x.get("p2") else [])
        out.append(y)
    return out


def soxl_view(X, sst, m, trades, now_s=None):
    """soxl_signal 상태 -> product()와 같은 모양"""
    c = np.array([b[2] for b in sst["bars"]], float); s = dt.datetime.fromisoformat(sst["next"]); kind = X.slot_kind(s)
    a, b = X.epoch(s), X.epoch(s + dt.timedelta(hours=4)); q = [x for x in m if a <= x[0] < b]
    active = bool(q) and (kind == "T" and s.date().isoformat() not in X.HOLIDAY or kind == "O" and not X.day_closed(s)) and not sst.get("skip")
    pos = sst["pos"]; st = dict(arm=bool(sst["armed"]) and not sst.get("skip"), pos=None)
    if pos:
        st["pos"] = dict(p1=pos["p1"], p2=pos.get("p2") or 0, r1=pos["r1"], av=X.avg(pos))
    last = pd.Timestamp(dt.datetime.fromisoformat(sst["bars"][-1][0]) + dt.timedelta(hours=4))
    if pd.Timestamp(s) > last:                          # 마지막 봉 뒤 휴장·주말이 지나간 것도 확정으로
        last = pd.Timestamp(s)
    pend = pd.Timestamp(s + dt.timedelta(hours=4)) if kind is not None and now_s is not None and b <= now_s else None
    return dict(k="SOXL", T=trades, st=st, c=c, price=float(m[-1][2]) if m else float(c[-1]), b=pd.Timestamp(s + dt.timedelta(hours=4)),
                active=active, bar_open=float(q[0][1]) if q else None, last_e=last, pend=pend)


# ---------- 실제로 돌리기 ----------
def load_state(now_s):
    if os.path.exists(STATE):
        with open(STATE, encoding="utf-8") as f:
            return json.load(f)
    return dict(t0=ny(now_s).isoformat(), ev=[], post=[], pre=[], outbox=[], fail={})


def save_state(st):
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False, default=str)
    os.replace(tmp, STATE)


def gather(net, store, now_s):
    """가격 모으기. 돌려줌: D(없는 것은 빠짐), 실패 목록"""
    now, now_k = ny(now_s), kst(now_s); D, err = {}, []
    E0 = empty(); D["lastmin"] = {}
    for s in US:
        old = store.us.get(s); ok = old is not None and len(old) and old.index[-1] >= now - pd.Timedelta(days=25)
        try:
            if ok:
                mins = net.us1m(s, n2s(old.index[-1] + Q15), now_s + 60); fresh = agg15(mins, now)
            else:                                           # 처음(또는 오래 멈춘 뒤): 29일 1분봉 + 그 앞은 15분봉
                mins = net.us1m(s, now_s - 29 * 86400, now_s + 60); z15 = net.us15(s, now); first = mins.index[0].normalize() if len(mins) else now.normalize()
                fresh = pd.concat([z15[z15.index < first], agg15(mins, now)]); store.us.pop(s, None)
            D[s] = store.us_frame(s, fresh, now); D["lastmin"][s] = mins.index[-1] if len(mins) else None
        except Exception as e:  # noqa: BLE001
            err.append((s, repr(e)[:150]))
            if old is not None and len(old):
                D[s] = old                                  # 얼린 것만으로(지금 봉은 안 보임)
    for k, code in KR.items():
        try:
            first = store.kr_need(code); today = now_k.normalize()
            since = today - pd.Timedelta(days=14) if first else max(min(store.kr[code]["h"].index[-1].normalize() + pd.Timedelta(days=1), today), today - pd.Timedelta(days=14))
            mn = net.kr_min(code, since, now_k)
            if first:
                h, dc = net.kr_yahoo(code); store.kr_seed(code, h, dc, mn.index[0].normalize() if len(mn) else today)
            D[k] = store.kr_frame(code, mn, now_k)
        except Exception as e:  # noqa: BLE001
            err.append((k, repr(e)[:150]))
            if not store.kr_need(code):
                D[k] = store.kr_frame(code, E0, now_k)
    return D, err


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--hello", action="store_true"); ap.add_argument("--check", action="store_true"); a = ap.parse_args()
    import soxl_signal as X
    if a.check:
        return watchdog(X)
    now_s = time.time(); st = load_state(now_s); st.setdefault("fail", {}); st.setdefault("outbox", [])
    sst = X.load(); fresh = sst.pop("fresh", False); ev, m = [], []
    try:                                                # 속슬: soxl_signal.main()과 같은 순서(보내기만 빼고)
        nxt = X.epoch(dt.datetime.fromisoformat(sst["next"])); m = X.fetch(nxt)
        try:
            m = sorted(m + X.perp(nxt)); sst["pfail"] = 0
        except Exception as e:  # noqa: BLE001
            sst["pfail"] = sst.get("pfail", 0) + 1; print("주간거래 가격 실패", repr(e)[:200])
        x = X.split_fix(sst, m)
        if x:
            st["outbox"].append(f"ℹ️ SOXL 주식 수가 바뀌어(분할·병합) 저장된 가격에 {x:.3g}배를 곱했어요.")
        ev = [e for e in X.advance(sst, m, now_s) if e["kind"] != "빈봉"]
        for e in ev:
            sst["log"] = (sst.get("log") or [])[-60:] + [[e["kind"], e["s"], round(e["x"], 4)]]
        if fresh:
            ev = []
        X.save(sst); st["fail"]["SOXL"] = 0
    except Exception as e:  # noqa: BLE001
        st["fail"]["SOXL"] = st["fail"].get("SOXL", 0) + 1; print("속슬 가격 실패", repr(e)[:200])
    T = soxl_trades(st, ev)
    store = Store(BARS); D, err = gather(Net(), store, now_s); store.save()
    bad = {k for k, _ in err}
    for k, msg in err:
        print("가격 실패", k, msg)
    for k in US + list(KR):
        st["fail"][k] = st["fail"].get(k, 0) + 1 if k in bad else 0
    for k, n in st["fail"].items():
        if n == 30:
            st["outbox"].append(f"🚨 {NAME.get(k, k)} 가격을 30분째 못 받고 있어요. 그동안 알림이 늦거나 빠질 수 있어요.")
    msgs = []
    if all(k in D for k in US + list(KR)):
        try:
            msgs = run(st, D, now_s, soxl_view(X, sst, m, T, now_s)); st["fail"]["calc"] = 0
            if a.hello:
                msgs.append(hello_text(st, D, now_s, soxl_view(X, sst, m, T, now_s)))
        except Exception as e:  # noqa: BLE001
            msgs = []; print("계산 오류", repr(e)[:300]); st["fail"]["calc"] = st["fail"].get("calc", 0) + 1
            if st["fail"]["calc"] == 5:
                st["outbox"].append(f"🚨 신호 계산에 오류가 나요: {e!r}"[:300])
        st["outbox"].extend(msgs)
    st["hb"] = now_s; save_state(st)
    while st["outbox"]:
        X.send(st["outbox"][0]); st["outbox"].pop(0); save_state(st)
    if a.hello and not any(x.startswith("✅ 신호 봇 v3") for x in msgs):
        print("시작 글을 못 만들었어요:", err or "계산 오류"); return 2
    return 0


def hello_text(st, D, now_s, soxl):
    now = ny(now_s); P = {k: product(k, D, now, soxl) for k in PRI}
    L = ["✅ 신호 봇 v3가 켜졌어요", "순서: ★코스닥 > 속슬 > KORU > ★코스피→KORU > ★나스닥→TQQQ > UPRO", "통장은 지금부터 나오는 신호만 따라가요(현금에서 시작)", "", "지금 기준 가격:"]
    L += [f"{m_} {t}" for k in PRI for m_, t in levels(P[k], False)]
    L += ["", "봉 끝나기 10분 전과 끝난 뒤에 알려 드려요. 주문은 직접 하세요."]
    return "\n".join(L)


def watchdog(X):
    """5분마다: 봇이 1분마다 돌고 있는지. 멈췄으면 다시 켜고 알림"""
    st = load_state(time.time()); age = time.time() - st.get("hb", time.time())
    if age > 300:
        os.system("systemctl restart multisignal.timer >/dev/null 2>&1; systemctl start --no-block multisignal.service >/dev/null 2>&1")
        dog = os.path.join(DIR, "multi_dog.txt")                 # 봇 상태 파일과 따로(동시에 쓰다 덮어쓰지 않게)
        try:
            last = float(open(dog).read())
        except (OSError, ValueError):
            last = 0
        if time.time() - last > 3600:
            open(dog, "w").write(str(time.time()))
            X.send(f"🚨 신호 봇이 {age / 60:.0f}분 동안 멈춰 있어서 다시 켰어요. 그동안 알림이 빠졌을 수 있어요.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
