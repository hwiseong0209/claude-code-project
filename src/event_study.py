"""이벤트 스터디: 청산 이벤트 직후 BTC/ETH 가격이 어떻게 움직였나.

진입가 = 이벤트 시각 T(5분 구간 종료) + 1분 뒤 1분봉 시가 (데이터 지연 1분 가정)
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import ROUND_TRIP_COST, detect_events, five_min_features, load_1m, split_label  # noqa: E402

HORIZONS = [5, 15, 30, 60, 240]


def forward_returns(k, entry_ts, horizons=HORIZONS):
    o, c = k["open"], k["close"]
    idx = k.index
    rows = []
    for t in entry_ts:
        i = idx.searchsorted(t)
        if i >= len(idx) or idx[i] != t:
            rows.append([np.nan] * len(horizons))
            continue
        p0 = o.iat[i]
        rows.append([c.iat[min(i + h - 1, len(idx) - 1)] / p0 - 1 for h in horizons])
    return pd.DataFrame(rows, columns=[f"r{h}" for h in horizons], index=entry_ts)


def run(ret_z=4.0, oi_z=3.0, cooldown=60):
    f = five_min_features("BTCUSDT")
    ev = detect_events(f, ret_z, oi_z, cooldown_min=cooldown)
    ev["entry"] = ev["ts"] + pd.Timedelta(minutes=1)
    ev["split"] = split_label(ev["ts"])
    out = {}
    for sym in ["BTCUSDT", "ETHUSDT"]:
        k = load_1m(sym)
        fr = forward_returns(k, ev["entry"])
        fr.index = ev.index
        out[sym] = pd.concat([ev, fr], axis=1)
    return out


def summarize(df, label):
    lines = []
    for (side, split), g in df.groupby(["side", "split"]):
        # 롱청산 -> '같이 타기' = 숏, 숏청산 -> '같이 타기' = 롱
        sign = -1 if side == "long_liq" else 1
        row = {"side": side, "split": split, "n": len(g)}
        for h in HORIZONS:
            follow = sign * g[f"r{h}"] - ROUND_TRIP_COST
            row[f"follow_win{h}"] = (follow > 0).mean()
            row[f"follow_avg{h}"] = follow.mean()
            fade = -sign * g[f"r{h}"] - ROUND_TRIP_COST
            row[f"fade_win{h}"] = (fade > 0).mean()
            row[f"fade_avg{h}"] = fade.mean()
        lines.append(row)
    t = pd.DataFrame(lines)
    print(f"\n=== {label} ===")
    for kind in ["follow", "fade"]:
        cols = ["side", "split", "n"] + [f"{kind}_win{h}" for h in HORIZONS] + [f"{kind}_avg{h}" for h in HORIZONS]
        x = t[cols].copy()
        for h in HORIZONS:
            x[f"{kind}_win{h}"] = (x[f"{kind}_win{h}"] * 100).round(1)
            x[f"{kind}_avg{h}"] = (x[f"{kind}_avg{h}"] * 100).round(3)
        print(f"-- {kind} ({'같이 타기' if kind == 'follow' else '반대로 들어가기'}) | win=승률% avg=평균손익% (비용 차감)")
        print(x.to_string(index=False))
    return t


if __name__ == "__main__":
    rz = float(sys.argv[1]) if len(sys.argv) > 1 else 4.0
    oz = float(sys.argv[2]) if len(sys.argv) > 2 else 3.0
    res = run(rz, oz)
    for sym, df in res.items():
        summarize(df, f"{sym} after BTC events (ret_z>={rz}, oi_z<=-{oz})")
