"""펀딩비 차익거래 (현물 롱 + 무기한선물 숏, 같은 수량) 백테스트.

손익 = 현물 수익 - 선물 수익 + 받은 펀딩비 - 진입/청산 비용
- 가격 방향과 무관 (델타 중립). 남는 위험: 펀딩비가 음수가 되는 것, 현물-선물 가격차(베이시스) 변동.
- 비용(진입 or 청산 1회, 두 다리 합): 현물 0.10% + 선물 0.05% + 슬리피지 0.02% = 0.17%
- 자본: 현물 1 + 선물 증거금 0.5(2배) = 1.5 -> 계좌 수익률 = 명목 수익 / 1.5
기간: 인샘플 2022-01 ~ 2024-12 / 검증 2025-01 ~ 2026-10
"""
import glob
import io
import os
import sys
import zipfile

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402
from dip_strategy import load_spot_1h  # noqa: E402

COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "UNIUSDT"]
PAIR_COST = 0.0017
CAPITAL_PER_NOTIONAL = 1.5
IS_END = pd.Timestamp("2025-01-01", tz="UTC")


def load_funding(sym):
    rows = []
    for f in sorted(glob.glob(os.path.join(DATA, "raw", "funding", f"{sym}-fundingRate-*.zip"))):
        with zipfile.ZipFile(f) as z:
            d = pd.read_csv(io.BytesIO(z.read(z.namelist()[0])))
        rows.append(d)
    d = pd.concat(rows)
    d["ts"] = pd.to_datetime(d["calc_time"].astype("int64"), unit="ms", utc=True).dt.floor("1min")
    return d.drop_duplicates("ts").set_index("ts")["last_funding_rate"].astype(float).sort_index()


def period_table(sym):
    """펀딩 시각마다: 현물가, 선물가, 펀딩비."""
    fr = load_funding(sym)
    fut = pd.read_parquet(os.path.join(DATA, f"{sym}_1m.parquet"))["open"]
    spot = load_spot_1h(sym)["open"]
    t = pd.DataFrame({"fr": fr})
    t["fut"] = fut.reindex(t.index)
    t["spot"] = spot.reindex(t.index.floor("1h"))  .to_numpy()
    t = t.dropna()
    t = t[t.index < pd.Timestamp("2026-11-01", tz="UTC")]
    # 직전 펀딩 시각 -> 이번 펀딩 시각 동안 보유했을 때의 손익(명목 1 기준)
    t["hedge_ret"] = t["spot"].pct_change() - t["fut"].pct_change()
    t["carry"] = t["fr"]  # 숏이 받는 펀딩비(음수면 지불)
    t["basis"] = t["fut"] / t["spot"] - 1
    return t.dropna()


def simulate(t, mode="always", lookback=9, enter_ann=0.10, exit_ann=0.0):
    """mode='always': 처음부터 끝까지 보유.
    mode='switch' : 직전 lookback회 평균 펀딩비(연율) > enter_ann 이면 진입, < exit_ann 이면 청산.
    신호는 직전까지 알려진 펀딩비만 사용."""
    per_year = 365 * 24 / (t.index.to_series().diff().dt.total_seconds().median() / 3600)
    ann = t["fr"].rolling(lookback).mean() * per_year
    inpos = np.zeros(len(t), dtype=bool)
    if mode == "always":
        inpos[1:] = True
    else:
        cur = False
        a = ann.to_numpy()
        for i in range(1, len(t)):
            inpos[i] = cur          # i번째 구간 보유 여부 = 직전 시점에 정한 상태
            if not np.isnan(a[i]):
                if not cur and a[i] > enter_ann:
                    cur = True
                elif cur and a[i] < exit_ann:
                    cur = False
    pos = pd.Series(inpos, index=t.index)
    pnl = (t["hedge_ret"] + t["carry"]).where(pos, 0.0)
    trades = pos.astype(int).diff().abs().fillna(0)
    if mode == "always":
        trades.iloc[1] = 1
    pnl = pnl - trades * PAIR_COST
    return pnl / CAPITAL_PER_NOTIONAL, pos


def perf(daily):
    d = daily.fillna(0)
    yrs = len(d) / 365
    eq = (1 + d).cumprod()
    return dict(ann=eq.iloc[-1] ** (1 / yrs) - 1, mdd=(eq / eq.cummax() - 1).min(),
                sharpe=d.mean() / d.std() * np.sqrt(365) if d.std() > 0 else np.nan,
                pos_days=(d[d != 0] > 0).mean() if (d != 0).any() else np.nan)


def main():
    tabs = {s: period_table(s) for s in COINS}
    print("=== 연도별 평균 펀딩비 (연율 환산, 숏 입장에서 받는 쪽 +) ===")
    yr = pd.DataFrame({s[:-4]: t["fr"].groupby(t.index.year).mean() * 3 * 365 * 100 for s, t in tabs.items()})
    print(yr.round(1).to_string())
    print("\n음수 펀딩 비율(%):", {s[:-4]: round((t["fr"] < 0).mean() * 100, 1) for s, t in tabs.items()})

    days = pd.date_range("2022-01-01", "2026-10-31", freq="1D", tz="UTC")
    configs = [("항상 보유", dict(mode="always"))]
    for lb in [3, 9, 21]:
        for e in [0.05, 0.10, 0.20]:
            configs.append((f"조건부 lb={lb} 진입>{int(e*100)}%", dict(mode="switch", lookback=lb, enter_ann=e, exit_ann=0.0)))
    rows, keep = [], {}
    for name, cfg in configs:
        dd, inmkt = [], []
        for s, t in tabs.items():
            pnl, pos = simulate(t, **cfg)
            dd.append(pnl.groupby(pnl.index.floor("1D")).sum().reindex(days, fill_value=0))
            inmkt.append(pos.mean())
            for split, m in (("IS", pnl.index < IS_END), ("OOS", pnl.index >= IS_END)):
                d = pnl[m].groupby(pnl[m].index.floor("1D")).sum()
                rows.append(dict(config=name, coin=s[:-4], split=split, **perf(d), in_mkt=pos[m].mean(),
                                 switches=int(pos[m].astype(int).diff().abs().sum())))
        port = pd.concat(dd, axis=1).mean(axis=1)
        keep[name] = port
        for split, m in (("IS", port.index < IS_END), ("OOS", port.index >= IS_END)):
            rows.append(dict(config=name, coin="4개 균등", split=split, **perf(port[m]), in_mkt=np.mean(inmkt), switches=np.nan))
    res = pd.DataFrame(rows)
    res.to_csv(f"{REPORTS}/funding_results.csv", index=False)
    pd.to_pickle(keep, f"{REPORTS}/funding_ports.pkl")
    show = res.copy()
    for c in ["ann", "mdd", "pos_days", "in_mkt"]:
        show[c] = (show[c] * 100).round(1)
    show["sharpe"] = show["sharpe"].round(2)
    pd.set_option("display.width", 250)
    w = show.pivot_table(index=["config", "coin"], columns="split", values=["ann", "mdd", "sharpe", "pos_days", "in_mkt"])
    w.columns = [f"{a}_{b}" for a, b in w.columns]
    cols = ["ann_IS", "sharpe_IS", "mdd_IS", "pos_days_IS", "in_mkt_IS", "ann_OOS", "sharpe_OOS", "mdd_OOS", "pos_days_OOS", "in_mkt_OOS"]
    print("\n(ann=연수익률% 계좌기준, pos_days=보유일 중 플러스인 날 비율%, in_mkt=보유 시간 비율%)")
    print(w[cols].to_string())


if __name__ == "__main__":
    main()
