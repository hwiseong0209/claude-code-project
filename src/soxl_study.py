"""스레드 주장 2) 'SOXL 롱이 털리면 샌디스크·마이크론·하이닉스가 조금 늦게 같이 빠진다' 검증.

A) SOXL 급락(5분, 평소 변동성의 4배 이상) 직후 3종목 숏 -> 수수료 뺀 손익
B) 1분 수익률 선행-후행 상관: SOXL이 움직인 뒤 몇 분 뒤에 3종목이 따라가나
C) 텔레그램 채널의 SOXL 롱 청산 몰림 직후 3종목 (11/18~11/22)
바이낸스 무기한 선물 1분봉, 2026-05-15 ~ 2026-11-22
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, load_1m  # noqa: E402

COST = 0.0014
STOCKS = {"SNDKUSDT": "샌디스크", "MUUSDT": "마이크론", "SKHYNIXUSDT": "SK하이닉스"}


def session_label(idx):
    """대략적인 시장 시간대 (UTC). 미국 정규장 13:30~21:00(서머타임 포함 넉넉히), 한국장 00:00~06:30."""
    h = idx.hour + idx.minute / 60
    wd = idx.weekday < 5
    us = wd & (h >= 13.5) & (h < 21)
    kr = wd & (h >= 0) & (h < 6.5)
    return np.where(us, "미국장", np.where(kr, "한국장", "장외/주말"))


def main():
    soxl = load_1m("SOXLUSDT")
    st = {s: load_1m(s) for s in STOCKS}
    start = max(soxl.index.min(), *(d.index.min() for d in st.values()))
    soxl = soxl[soxl.index >= start]

    # ---------- A) SOXL 급락 이벤트 ----------
    c5 = soxl["close"].resample("5min", label="right", closed="right").last()
    r5 = c5.pct_change()
    z = r5 / r5.rolling(7 * 288, min_periods=288).std().shift(1)
    print(f"기간: {start:%Y-%m-%d} ~ {soxl.index.max():%Y-%m-%d}")
    for thr in [3, 4, 6]:
        ev, last = [], None
        for t in z.index[(z <= -thr).values]:
            if last is None or t - last >= pd.Timedelta(minutes=60):
                ev.append(t)
                last = t
        rows = []
        for t in ev:
            e = t + pd.Timedelta(minutes=1)  # 감지 1분 뒤 진입
            for s, d in st.items():
                if e not in d.index:
                    continue
                i = d.index.get_loc(e)
                p0 = d["open"].iat[i]
                same = d["close"].asof(t - pd.Timedelta(minutes=1)) / d["close"].asof(t - pd.Timedelta(minutes=6)) - 1
                row = dict(t=t, s=s, same=same, sess=session_label(pd.DatetimeIndex([t]))[0])
                for h in [5, 15, 30, 60]:
                    row[f"r{h}"] = d["close"].iat[min(i + h - 1, len(d) - 1)] / p0 - 1
                rows.append(row)
        g = pd.DataFrame(rows)
        if g.empty:
            continue
        print(f"\n=== A) SOXL 5분 급락(평소의 {thr}배 이상) {len(ev)}회 -> 1분 뒤 3종목 숏 (수수료 0.14% 차감) ===")
        print(f"(참고) SOXL 급락 '같은 5분' 동안 3종목 평균: {g.same.mean()*100:+.2f}%  ← 이미 같이 빠졌는지")
        for s, gg in g.groupby("s"):
            parts = []
            for h in [5, 15, 30, 60]:
                sh = -gg[f"r{h}"] - COST
                parts.append(f"{h}분 승률 {(sh>0).mean()*100:3.0f}% 평균 {sh.mean()*100:+.2f}%")
            print(f"{STOCKS[s]:6s} n={len(gg):3d} | " + " | ".join(parts))
        by_sess = g.assign(sh15=-g["r15"] - COST).groupby("sess")["sh15"].agg(["count", "mean", lambda x: (x > 0).mean()])
        by_sess.columns = ["건수", "15분 평균", "15분 승률"]
        by_sess["15분 평균"] = (by_sess["15분 평균"] * 100).round(2)
        by_sess["15분 승률"] = (by_sess["15분 승률"] * 100).round(0)
        print("시간대별(3종목 합산):", by_sess.to_dict("index"))

    # ---------- B) 선행-후행 상관 ----------
    print("\n=== B) SOXL 1분 수익률 vs 3종목 'N분 뒤' 1분 수익률 상관 (0분 = 같은 분) ===")
    sr = soxl["close"].pct_change()
    sess = pd.Series(session_label(sr.index), index=sr.index)
    for s, d in st.items():
        dr = d["close"].pct_change().reindex(sr.index)
        out = []
        for name in ["미국장", "장외/주말"]:
            m = sess == name
            cs = [round(sr[m].corr(dr.shift(-lag)[m]), 3) for lag in range(0, 4)]
            out.append(f"{name}: " + " ".join(f"{lag}분 {c:+.3f}" for lag, c in enumerate(cs)))
        print(f"{STOCKS[s]:6s} | " + " | ".join(out))

    # ---------- C) 텔레그램 SOXL 롱 청산 ----------
    tg = os.path.join(DATA, "telegram_liqs.csv")
    if os.path.exists(tg):
        df = pd.read_csv(tg, parse_dates=["ts"])
        sx = df[(df.symbol == "SOXL") & (df.liq == "long") & (df.ts < pd.Timestamp("2026-11-23", tz="UTC"))]
        mm = sx.groupby(sx.ts.dt.floor("1min")).usd.sum()
        grid = pd.date_range(df.ts.min().floor("1min"), pd.Timestamp("2026-11-22 23:59", tz="UTC"), freq="1min")
        m5 = mm.reindex(grid, fill_value=0).rolling(5).sum()
        print(f"\n=== C) 텔레그램: SOXL 롱 청산 {len(sx)}건, 총 ${sx.usd.sum()/1e6:.1f}M (11/18~11/22) ===")
        for thr in [100_000, 300_000]:
            ev, last = [], None
            for t in m5.index[(m5 >= thr).values]:
                if last is None or t - last >= pd.Timedelta(minutes=30):
                    ev.append(t)
                    last = t
            rows = []
            for t in ev:
                e = t + pd.Timedelta(minutes=1)
                for s, d in st.items():
                    if e in d.index:
                        i = d.index.get_loc(e)
                        p0 = d["open"].iat[i]
                        rows.append({h: -(d["close"].iat[min(i + h - 1, len(d) - 1)] / p0 - 1) - COST for h in [5, 15, 60]})
            r = pd.DataFrame(rows)
            if len(r):
                print(f"5분 합계 ≥${thr/1e3:.0f}K: 이벤트 {len(ev)}회 x 3종목 숏 | " +
                      " | ".join(f"{h}분 승률 {(r[h]>0).mean()*100:.0f}% 평균 {r[h].mean()*100:+.2f}%" for h in [5, 15, 60]))


if __name__ == "__main__":
    main()
