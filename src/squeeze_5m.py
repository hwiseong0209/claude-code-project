"""TTM 스퀴즈 5분봉 검증 (LazyBear 수식, squeeze.py와 동일 규칙).

코인: BTC·ETH·SOL 선물 5분봉 2022-01 ~ 2026-11 (앞: ~2024-06 / 뒤: 2024-07~)
주식: QQQ·TQQQ·SOXL 정규장 5분봉 2024-12 ~ (장 마감 전 무조건 청산, 오버나잇 없음)
진입: 스퀴즈 5봉 이상 후 발사된 봉 종가 판단 -> 다음 봉 시가 / 청산: 2봉약화 또는 0교차
비용: 코인 시장가 0.07%/편도(지정가 0.02% 별도 표시), 주식 0.05%/편도. 레버리지 1배 기준.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402


def linreg_last(y, n=20):
    x = np.arange(n)
    xm = x.mean()
    w = (x - xm) / ((x - xm) ** 2).sum()
    yv = y.to_numpy()
    out = np.full(len(yv), np.nan)
    win = np.lib.stride_tricks.sliding_window_view(yv, n)
    out[n - 1:] = win.mean(1) + (win @ w) * (n - 1 - xm)
    return pd.Series(out, index=y.index)


def signals(df, n=20):
    c, h, l = df.close, df.high, df.low
    basis = c.rolling(n).mean()
    dev = 2.0 * c.rolling(n).std(ddof=0)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    rma = tr.rolling(n).mean()
    on = (dev < rma * 1.5)
    on_pro = (dev < rma * 1.0)
    mid = ((h.rolling(n).max() + l.rolling(n).min()) / 2 + basis) / 2
    return on.to_numpy(), on_pro.to_numpy(), linreg_last(c - mid, n).to_numpy()


def positions(sig, flat, no_entry, min_bars=5, exit_mode="2봉약화", long_only=False, pro=False):
    onv, prov, m = sig
    N = len(m)
    pos = np.zeros(N)
    cur, run, had = 0, 0, False
    for i in range(N):
        if np.isnan(m[i]):
            continue
        if cur != 0 and i >= 2:
            if exit_mode == "2봉약화":
                weak = (abs(m[i]) < abs(m[i - 1]) < abs(m[i - 2])) or np.sign(m[i]) != cur
            else:
                weak = np.sign(m[i]) != cur
            if weak:
                cur = 0
        if onv[i]:
            run += 1
            had = had or prov[i]
        else:
            if run >= min_bars and (had or not pro) and cur == 0 and not no_entry[i]:
                d = 1 if m[i] > 0 else -1
                if not (long_only and d < 0):
                    cur = d
            run, had = 0, False
        if flat[i]:
            cur = 0
        pos[i] = cur
    return pos


def evaluate(R, pos, cost, idx, split, bpy):
    P = np.r_[0, pos[:-1]]
    sw = np.abs(np.diff(np.r_[0, P]))
    ret = P * R - sw * cost
    gross = P * R
    # 거래 단위
    s = np.sign(P)
    start = (s != 0) & (np.r_[0, s[:-1]] != s)
    tid = np.cumsum(start) * (s != 0)
    g = pd.DataFrame(dict(t=tid, r=ret, gr=gross))
    g = g[g.t > 0]
    tr_net = g.groupby("t").r.apply(lambda x: np.prod(1 + x) - 1).to_numpy()
    tr_gr = g.groupby("t").gr.apply(lambda x: np.prod(1 + x) - 1).to_numpy()
    out = dict(거래수=len(tr_net), 승률=(tr_net > 0).mean() * 100, 수수료전_거래당=tr_gr.mean() * 100,
               수수료후_거래당=tr_net.mean() * 100)
    rs = pd.Series(ret, index=idx)
    for p, msk in (("전체", np.ones(len(rs), bool)), ("앞", idx < split), ("뒤", idx >= split)):
        r = rs[msk]
        if len(r) == 0:
            continue
        eq = (1 + r).cumprod()
        yrs = (r.index[-1] - r.index[0]).days / 365.25
        out[f"{p}_연수익"] = (eq.iloc[-1] ** (1 / yrs) - 1) * 100 if eq.iloc[-1] > 0 else -100
        out[f"{p}_낙폭"] = (eq / eq.cummax() - 1).min() * 100
    return out


VARIANTS = [(ex, pro, lo) for ex in ("2봉약화", "0교차") for pro in (False, True) for lo in (True, False)]


def crypto(sym):
    d = pd.read_parquet(os.path.join(DATA, f"{sym}USDT_1m.parquet"))
    b = d.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    R = (b.open.shift(-1) / b.open - 1).fillna(0).to_numpy()
    wd = b.index.dayofweek
    weekend = wd >= 5
    fri_last = (wd == 4) & (b.index.hour == 23) & (b.index.minute == 55)
    return b, R, weekend, weekend | fri_last


def stock(t):
    f5 = os.path.join(DATA, f"stock_{t}_5m.parquet")
    if os.path.exists(f5):
        b = pd.read_parquet(f5)
    else:
        d = pd.read_parquet(os.path.join(DATA, f"stock_{t}_1m.parquet"))
        b = d.resample("5min").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    et = b.index.tz_convert("America/New_York")
    mins = et.hour * 60 + et.minute
    b = b[(mins >= 570) & (mins < 960)]
    et = b.index.tz_convert("America/New_York")
    day = pd.Index(et.date)
    last = np.r_[day[1:] != day[:-1], True]
    R = (b.open.shift(-1) / b.open - 1).to_numpy().copy()
    R[last] = (b.close / b.open - 1).to_numpy()[last]
    R = np.nan_to_num(R)
    no_entry = last | np.r_[last[1:], True]       # 마지막 2봉은 신규 진입 안 함
    return b, R, last, no_entry


if __name__ == "__main__":
    rows = []
    split_c = pd.Timestamp("2024-07-01", tz="UTC")
    for sym in ("BTC", "ETH", "SOL"):
        b, R, weekend, flat_w = crypto(sym)
        sig = signals(b)
        never = np.zeros(len(b), bool)
        for ex, pro, lo in VARIANTS:
            name = f"{'프로' if pro else '기본'}·{ex}·{'롱만' if lo else '롱숏'}"
            for wk, flat, ne in (("평일만", flat_w, weekend), ("주말포함", never, never)):
                pos = positions(sig, flat, ne, exit_mode=ex, long_only=lo, pro=pro)
                for cname, cost in (("시장가", 0.0007), ("지정가", 0.0002)):
                    rows.append(dict(시장=f"{sym} 5분", 전략=name, 요일=wk, 비용=cname,
                                     **evaluate(R, pos, cost, b.index, split_c, 365 * 288)))
        bh = (1 + pd.Series(R, index=b.index)).cumprod()
        print("done", sym, flush=True)
    split_s = pd.Timestamp("2025-12-01", tz="UTC")
    for t in ("QQQ", "TQQQ", "SOXL"):
        try:
            b, R, last, ne = stock(t)
        except FileNotFoundError:
            print("데이터 없음", t)
            continue
        sig = signals(b)
        for ex, pro, lo in VARIANTS:
            name = f"{'프로' if pro else '기본'}·{ex}·{'롱만' if lo else '롱숏'}"
            pos = positions(sig, last, ne, exit_mode=ex, long_only=lo, pro=pro)
            rows.append(dict(시장=f"{t} 5분", 전략=name, 요일="정규장", 비용="0.05%",
                             **evaluate(R, pos, 0.0005, b.index, split_s, 252 * 78)))
        print("done", t, len(b), b.index.min(), b.index.max(), flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "squeeze_5m.csv"), index=False)
    pd.set_option("display.width", 260)
    pd.set_option("display.max_rows", 500)
    print(res.round(3).to_string(index=False))
