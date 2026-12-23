"""BTC/ETH/SOL/UNI 공통 파라미터로 인샘플(2022~2024) 탐색 -> 검증(2025~2026.11).

코인마다 다른 파라미터를 쓰지 않는다(과최적화 방지). 포트폴리오 = 코인별 동일 비중.
"""
import itertools
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from common import REPORTS  # noqa: E402
from trend_lib import (IS_END, bars, daily_series_from_trades, donchian, ema_trend, perf,  # noqa: E402
                       pnl_from_position, trade_stats, trades_from_position, vol_breakout)

COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "UNIUSDT"]
TF_H = {"15min": 0.25, "1h": 1.0}


def to_daily(net):
    return net.groupby(net.index.floor("1D")).sum()


def evaluate(name, params, per_coin_daily, per_coin_trades):
    port = pd.concat(per_coin_daily, axis=1).fillna(0).mean(axis=1)
    trs = pd.concat(per_coin_trades)
    rows = []
    for split, m_d, m_t in (("IS", port.index < IS_END, trs["start"] < IS_END),
                            ("OOS", port.index >= IS_END, trs["start"] >= IS_END)):
        p = perf(port[m_d])
        t = trade_stats(trs[m_t])
        rows.append(dict(strategy=name, params=params, split=split, **p, **t))
    return rows, port


def main():
    rows, ports = [], {}
    # 1) 돈치안
    for tf, n in itertools.product(["15min", "1h"], [24, 48, 96, 192, 384]):
        dd, tt = [], []
        for s in COINS:
            b = bars(s, tf)
            pos = donchian(b, n, max(n // 2, 2))
            net, pos = pnl_from_position(b, pos, TF_H[tf])
            dd.append(to_daily(net))
            tt.append(trades_from_position(b, pos, net))
        r, port = evaluate("돈치안", f"{tf} N={n}", dd, tt)
        rows += r
        ports[("돈치안", f"{tf} N={n}")] = port
        print("donchian", tf, n, flush=True)
    # 2) EMA 추세
    for tf, (f, sl) in itertools.product(["15min", "1h"], [(12, 48), (24, 96), (48, 192), (96, 384), (192, 768)]):
        dd, tt = [], []
        for s in COINS:
            b = bars(s, tf)
            pos = ema_trend(b, f, sl)
            net, pos = pnl_from_position(b, pos, TF_H[tf])
            dd.append(to_daily(net))
            tt.append(trades_from_position(b, pos, net))
        r, port = evaluate("EMA추세", f"{tf} {f}/{sl}", dd, tt)
        rows += r
        ports[("EMA추세", f"{tf} {f}/{sl}")] = port
        print("ema", tf, f, sl, flush=True)
    # 3) 변동성 돌파
    days = pd.date_range("2022-01-01", "2026-11-22", freq="1D", tz="UTC")
    for kk, stop in itertools.product([0.3, 0.5, 0.7, 1.0], [False, True]):
        dd, tt = [], []
        for s in COINS:
            tr = vol_breakout(s, kk, stop_at_open=stop)
            dd.append(daily_series_from_trades(tr, days))
            tt.append(tr)
        pname = f"k={kk}{' 시가손절' if stop else ''}"
        r, port = evaluate("변동성돌파", pname, dd, tt)
        rows += r
        ports[("변동성돌파", pname)] = port
        print("vb", kk, stop, flush=True)

    res = pd.DataFrame(rows)
    res.to_csv(f"{REPORTS}/trend_results.csv", index=False)
    pd.to_pickle(ports, f"{REPORTS}/trend_ports.pkl")
    w = res.pivot_table(index=["strategy", "params"], columns="split",
                        values=["cagr", "sharpe", "mdd", "win", "payoff", "n"]).reset_index()
    w.columns = [a if not b else f"{a}_{b}" for a, b in w.columns]
    for c in [c for c in w.columns if c.startswith(("cagr", "mdd", "win"))]:
        w[c] = (w[c] * 100).round(1)
    for c in [c for c in w.columns if c.startswith(("sharpe", "payoff"))]:
        w[c] = w[c].round(2)
    pd.set_option("display.width", 250)
    cols = ["strategy", "params", "cagr_IS", "sharpe_IS", "mdd_IS", "win_IS", "payoff_IS", "n_IS",
            "cagr_OOS", "sharpe_OOS", "mdd_OOS", "win_OOS", "payoff_OOS", "n_OOS"]
    print(w.sort_values("sharpe_IS", ascending=False)[cols].to_string(index=False))


if __name__ == "__main__":
    main()
