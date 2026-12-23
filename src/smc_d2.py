"""D전략 개선판: 기본 + (손익비 2:1 이상) + (오더블럭 겹침) + 둘 다.
주식은 정규장 시간만 사용, 장 마감 때 강제 정리(밤새 보유 안 함).

추가 규칙
- 손익비 필터: (1차 익절 목표 - 진입가) / (진입가 - 손절가) >= 2
- 오더블럭 겹침: 스윕~FVG 사이 상승 구간에 '유효한 오더블럭'이 있을 때만
    = 마지막 음봉(몸통이 캔들 길이의 30% 이상, 도지 제외) 바로 다음 봉이 양봉이고 몸통이 2배 이상
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402
from smc_d import CAP, HOLD_MIN, IS_END, MAKER, TAKER, account, max_streak, pivots  # noqa: E402

CAP = dict(CAP, SOXL=5, SNDK=5, MU=5)


def find_setups(b, N, session=None, K=10, W=20):
    o, h, l, c = (b[x].to_numpy() for x in ["open", "high", "low", "close"])
    n = len(c)
    (sh_conf, sh_px), (sl_conf, sl_px) = pivots(h, l, N)
    body = np.abs(c - o)
    rng = h - l
    same = np.ones(n, dtype=bool) if session is None else None
    fvg = np.zeros(n, dtype=bool)
    k = np.arange(1, n - 1)
    nb = np.maximum(body[k - 1], body[k + 1])
    ok = (c[k] > o[k]) & (h[k - 1] < l[k + 1]) & (body[k] >= 2 * nb) & (body[k] > 0)
    if session is not None:
        ok &= (session[k - 1] == session[k]) & (session[k] == session[k + 1])
    fvg[k] = ok
    events = {}
    for conf, p in zip(sl_conf, sl_px):
        s0 = conf + 1
        if s0 >= n:
            continue
        br = np.flatnonzero(l[s0:min(n, s0 + 500)] < p)
        if len(br) == 0:
            continue
        s = s0 + br[0]
        if c[s] > p:
            e, ext = s, l[s]
        else:
            back = np.flatnonzero(c[s + 1:min(n, s + 4)] > p)
            if len(back) == 0:
                continue
            e = s + 1 + back[0]
            ext = l[s:e + 1].min()
        if e not in events or ext < events[e][1]:
            events[e] = (p, ext)
    out = []
    for e, (lvl, ext) in sorted(events.items()):
        cand = np.flatnonzero(fvg[e:min(n - 1, e + K + 1)])
        if len(cand) == 0:
            continue
        kk = e + cand[0]
        if kk + 1 >= n or l[e + 1:kk + 2].min(initial=np.inf) < ext:
            continue
        if session is not None and session[e] != session[kk + 1]:
            continue
        entry = l[kk + 1]
        if entry <= ext:
            continue
        m = np.searchsorted(sh_conf, kk + 1, side="right")
        recent = sh_px[max(0, m - 30):m]
        above = np.sort(recent[recent > entry])
        if len(above) == 0:
            continue
        tp1 = above[0]
        # 오더블럭: 스윕 직전~FVG 가운데 봉 전까지 마지막 음봉
        has_ob = False
        for j in range(kk - 1, max(e - 2, 0), -1):
            if c[j] < o[j]:
                if rng[j] > 0 and body[j] / rng[j] >= 0.3 and c[j + 1] > o[j + 1] and body[j + 1] >= 2 * body[j]:
                    has_ob = True
                break
        end_bar = min(n, kk + 2 + W)
        close_by = None
        if session is not None:
            sess_end = kk + 1 + np.argmax(session[kk + 1:] != session[kk + 1]) if (session[kk + 1:] != session[kk + 1]).any() else n
            end_bar = min(end_bar, sess_end)
            close_by = sess_end
        if kk + 2 >= end_bar:
            continue
        out.append(dict(start_bar=kk + 2, end_bar=end_bar, close_by=close_by, entry=entry, sl=ext, tp1=tp1,
                        rr=(tp1 - entry) / (entry - ext), has_ob=has_ob))
    return out


def simulate(setups, bidx, m1, hold):
    t1, o1, h1, l1, c1 = m1
    out, busy = [], -1
    for s in setups:
        a = np.searchsorted(t1, bidx[s["start_bar"]])
        z = np.searchsorted(t1, bidx[s["end_bar"]]) if s["end_bar"] < len(bidx) else len(t1)
        if a >= len(t1) or a < busy:
            continue
        E, SL, TP = s["entry"], s["sl"], s["tp1"]
        fill = np.flatnonzero(l1[a:z] < E)
        pre = np.flatnonzero(h1[a:z] >= TP)
        if len(fill) == 0 or (len(pre) and pre[0] < fill[0]):
            continue
        f = a + fill[0]
        end = min(len(t1), f + hold)
        if s["close_by"] is not None:
            cb = np.searchsorted(t1, bidx[s["close_by"]]) if s["close_by"] < len(bidx) else len(t1)
            end = min(end, cb)
        end = max(end, f + 1)
        L, H, O, C = l1[f:end], h1[f:end], o1[f:end], c1[f:end]
        sl_hit, tp_hit = L <= SL, H >= TP
        tp_hit[0] = False
        i_sl = np.argmax(sl_hit) if sl_hit.any() else 10**9
        i_tp = np.argmax(tp_hit) if tp_hit.any() else 10**9
        absE, d = abs(E), (E - SL) / abs(E)
        if i_sl <= i_tp and i_sl < 10**9:
            px = min(SL, O[i_sl]) if i_sl > 0 else SL
            ret, ei, why = (px - E) / absE - MAKER - TAKER, i_sl, "손절"
        elif i_tp < 10**9:
            ret, ei, why = (TP - E) / absE - 2 * MAKER, i_tp, "익절"
        else:
            ret, ei, why = (C[-1] - E) / absE - MAKER - TAKER, len(C) - 1, "시간/장마감"
        busy = f + ei + 1
        out.append(dict(fill_ts=pd.Timestamp(t1[f], tz="UTC"), d=d, ret=ret, R=ret / d, why=why, rr=s["rr"]))
    return pd.DataFrame(out)


VARIANTS = {"기본": lambda s: True, "손익비2": lambda s: s["rr"] >= 2,
            "오더블럭": lambda s: s["has_ob"], "손익비2+오더블럭": lambda s: s["rr"] >= 2 and s["has_ob"]}


def prepare(k, tf, session_rule):
    """session_rule: None(코인 24시간) / 'us'(미국 정규장) / 'kr'(한국 정규장, UTC 00:00~06:30)."""
    if session_rule == "us":
        et = k.index.tz_convert("America/New_York")
        mins = et.hour * 60 + et.minute
        m = (et.weekday < 5) & (mins >= 570) & (mins < 960)
        k = k[m]
        b = k.tz_convert("America/New_York").resample(tf, label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna().tz_convert("UTC")
        sess = b.index.tz_convert("America/New_York").normalize().asi8
    elif session_rule == "kr":
        mins = k.index.hour * 60 + k.index.minute
        k = k[(k.index.weekday < 5) & (mins < 390)]
        b = k.resample(tf, label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
        sess = b.index.normalize().asi8
    else:
        b = k.resample(tf, label="left", closed="left").agg(
            {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
        sess = None
    return k, b, sess


def run(name, k, tf, N, session_rule, cap):
    k, b, sess = prepare(k, tf, session_rule)
    t1 = k.index.values.astype("datetime64[ns]").astype(np.int64)
    bidx = b.index.values.astype("datetime64[ns]").astype(np.int64)
    m_long = (t1, *(k[x].to_numpy() for x in ["open", "high", "low", "close"]))
    m_short = (t1, -k["open"].to_numpy(), -k["low"].to_numpy(), -k["high"].to_numpy(), -k["close"].to_numpy())
    b_short = pd.DataFrame({"open": -b.open, "high": -b.low, "low": -b.high, "close": -b.close}, index=b.index)
    setups = {"롱": find_setups(b, N, sess), "숏": find_setups(b_short, N, sess)}
    rows = []
    for vname, flt in VARIANTS.items():
        parts = []
        for side, mm in (("롱", m_long), ("숏", m_short)):
            tr = simulate([s for s in setups[side] if flt(s)], bidx, mm, HOLD_MIN[tf])
            if len(tr):
                parts.append(tr)
        if not parts:
            continue
        tr = pd.concat(parts).sort_values("fill_ts").reset_index(drop=True)
        crypto = session_rule is None
        periods = [("2022~24", tr.fill_ts < IS_END), ("2025~26", tr.fill_ts >= IS_END)] if crypto else \
                  [("전체", tr.fill_ts == tr.fill_ts)]
        if not crypto and tr.fill_ts.min() < pd.Timestamp("2025-12-01", tz="UTC"):
            cut = pd.Timestamp("2025-12-01", tz="UTC")
            periods = [("~2025.11", tr.fill_ts < cut), ("2025.12~", tr.fill_ts >= cut)]
        for pname, msk in periods:
            g = tr[msk.to_numpy()]
            if len(g) == 0:
                continue
            r = g["ret"].to_numpy()
            w, ls = r[r > 0], r[r <= 0]
            row = dict(종목=name, 봉=tf.replace("min", "분"), N=N, 규칙=vname, 기간=pname, 거래수=len(g),
                       승률=round((r > 0).mean() * 100, 1), 평균R=round(g.R.mean(), 2),
                       손익비=round(w.mean() / -ls.mean(), 2) if len(w) and len(ls) else np.nan,
                       최대연패=max_streak(r))
            for f in (0.01, 0.02):
                eq, mdd, _ = account(g, f, cap)
                row[f"계좌{int(f*100)}%"] = round(eq, 2)
                row[f"낙폭{int(f*100)}%"] = f"{mdd*100:.0f}%"
            rows.append(row)
    return rows


if __name__ == "__main__":
    which = sys.argv[1] if len(sys.argv) > 1 else "crypto"
    rows = []
    jobs = []
    if which == "crypto":
        for s in ["BTCUSDT", "ETHUSDT", "SOLUSDT"]:
            jobs.append((s.replace("USDT", ""), pd.read_parquet(os.path.join(DATA, f"{s}_1m.parquet")), None, CAP[s]))
    elif which == "stocks":
        for t in ["SOXL", "SNDK", "MU"]:
            p = os.path.join(DATA, f"stock_{t}_1m.parquet")
            if os.path.exists(p):
                jobs.append((f"{t}(주식)", pd.read_parquet(p), "us", 5))
        for s, rule in [("SOXLUSDT", "us"), ("SNDKUSDT", "us"), ("MUUSDT", "us"), ("SKHYNIXUSDT", "kr")]:
            jobs.append((s.replace("USDT", "") + "(선물)", pd.read_parquet(os.path.join(DATA, f"{s}_1m.parquet")), rule, 5))
    for name, k, rule, cap in jobs:
        for tf in ["5min", "15min"]:
            for N in [3, 5]:
                rows += run(name, k, tf, N, rule, cap)
                print("done", name, tf, N, flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, f"smc_d2_{which}.csv"), index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_columns", 30)
    print(res.to_string(index=False))
