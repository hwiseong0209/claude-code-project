"""인샘플(2022~2024)에서 조합 탐색 -> 아웃오브샘플(2025~2026.10)로 검증."""
import itertools
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from backtest import PathSet, stats  # noqa: E402
from common import IS_END, REPORTS, detect_events, load_1m  # noqa: E402

feat = pd.read_parquet(__file__.rsplit("/", 2)[0] + "/data/BTC_5m_feat.parquet")
K = {s: load_1m(s) for s in ["BTCUSDT", "ETHUSDT"]}

EVENT_PARAMS = [(3, 2), (4, 3), (6, 4)]
TPS = [0.002, 0.003, 0.005, 0.008, 0.012, 0.02, None]
SLS = [0.003, 0.005, 0.01, 0.02, 0.03, 0.05, None]
HOLDS = [30, 60, 240]
ENTRIES = [0.0, 0.003, 0.006, 0.01]  # 0 = 시장가, 그 외 = 지정가 오프셋

rows = []
for (rz, oz), sym, side, mode, off in itertools.product(
        EVENT_PARAMS, K, ["long_liq", "short_liq"], ["follow", "fade"], ENTRIES):
    ev = detect_events(feat, rz, oz)
    ev = ev[ev.side == side].reset_index(drop=True)
    entry_ts = ev["ts"] + pd.Timedelta(minutes=1)
    base = -1 if side == "long_liq" else 1          # follow 방향
    d = base if mode == "follow" else -base
    ps = PathSet(K[sym], entry_ts, np.full(len(ev), d), limit_off=off)
    for tp, sl, hold in itertools.product(TPS, SLS, HOLDS):
        tr = ps.run(tp, sl, hold)
        is_m = tr.fill_ts <= IS_END.tz_localize(None).to_datetime64()
        for split, g in (("IS", tr[is_m]), ("OOS", tr[~is_m])):
            st = stats(g["ret"])
            rows.append(dict(ev=f"{rz}/{oz}", sym=sym[:3], side=side, mode=mode, entry=off,
                             tp=tp, sl=sl, hold=hold, split=split, **st))
    print(f"done {rz}/{oz} {sym} {side} {mode} entry={off}", flush=True)

res = pd.DataFrame(rows)
res.to_parquet(f"{REPORTS}/grid_results.parquet")
print("total combos:", len(res) // 2)
