"""상승추세 눌림목 매수(평균회귀) 전략 - 사전에 정한 소수 변형만 테스트.

기간: 2017-08 ~ 2026-10 (바이낸스 현물 1시간봉; 실제 매매는 선물 가정)
인샘플(IS): 2017-08 ~ 2022-12 / 아웃오브샘플(OOS): 2023-01 ~ 2026-10
비용: 진입/청산 각 0.07%(테이커+슬리피지) + 펀딩비 8시간당 0.01% (롱이 지불한다고 가정)
신호는 봉 종가 기준으로 확정, 체결은 다음 봉 시가.
"""
import glob
import io
import os
import sys
import zipfile

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from backtest import stats  # noqa: E402
from common import DATA, REPORTS  # noqa: E402

COST_SIDE = 0.0007
FUNDING_PER_H = 0.0001 / 8
OOS_START = pd.Timestamp("2023-01-01", tz="UTC")


def load_spot_1h(sym):
    cache = os.path.join(DATA, f"{sym}_spot_1h.parquet")
    if os.path.exists(cache):
        return pd.read_parquet(cache)
    dfs = []
    for f in sorted(glob.glob(os.path.join(DATA, "raw", "spot1h", f"{sym}-1h-*.zip"))):
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0])
        d = pd.read_csv(io.BytesIO(raw), header=None, usecols=range(6),
                        names=["t", "open", "high", "low", "close", "volume"])
        if not str(d.iloc[0, 0]).isdigit():
            d = d.iloc[1:]
        t = d["t"].astype("int64")
        t = np.where(t > 1e14, t // 1000, t)  # 2025년부터 마이크로초 단위
        d["ts"] = pd.to_datetime(t, unit="ms", utc=True)
        dfs.append(d.drop(columns="t"))
    df = pd.concat(dfs).drop_duplicates("ts").set_index("ts").sort_index().astype("float64")
    df.to_parquet(cache)
    return df


def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def daily_trend(h, sma_days):
    """전일까지 완성된 일봉 종가 > 일봉 SMA 여부를 1시간봉에 매핑(미래정보 없음)."""
    d = h["close"].resample("1D").last()
    ok = (d > d.rolling(sma_days).mean())
    ok.index = ok.index + pd.Timedelta(days=1)   # 다음날부터 사용 가능
    return ok.reindex(h.index, method="ffill").fillna(False)


def simulate(df, entry_sig, exit_sig, max_hold, stop=None):
    """entry_sig/exit_sig: 봉 종가 기준 bool 시리즈. 체결은 다음 봉 시가."""
    o, l, c = df["open"].to_numpy(), df["low"].to_numpy(), df["close"].to_numpy()
    en, ex = entry_sig.to_numpy(), exit_sig.to_numpy()
    idx = df.index
    trades = []
    i, n = 0, len(df)
    while i < n - 2:
        if not en[i]:
            i += 1
            continue
        j0 = i + 1
        px = o[j0]
        out_px, out_j, why = None, None, None
        for j in range(j0, min(n - 1, j0 + max_hold)):
            if stop is not None and l[j] <= px * (1 - stop):
                out_px, out_j, why = min(o[j], px * (1 - stop)), j, "STOP"
                break
            if ex[j]:
                out_px, out_j, why = o[j + 1], j + 1, "EXIT"
                break
        if out_px is None:
            out_j = min(n - 1, j0 + max_hold)
            out_px, why = o[out_j], "TIME"
        held_h = (idx[out_j] - idx[j0]).total_seconds() / 3600
        r = out_px / px - 1 - 2 * COST_SIDE - FUNDING_PER_H * held_h
        trades.append((idx[j0], idx[out_j], px, out_px, r, held_h, why))
        i = out_j
    return pd.DataFrame(trades, columns=["entry_ts", "exit_ts", "entry", "exit", "ret", "hours", "why"])


def variants(h):
    c = h["close"]
    r2 = rsi(c, 2)
    sma5 = c.rolling(5).mean()
    up100 = daily_trend(h, 100)
    up200 = daily_trend(h, 200)
    bb_mid = c.rolling(20).mean()
    bb_lo = bb_mid - 2.5 * c.rolling(20).std()
    return {
        # 1시간봉 RSI(2) 과매도 + 일봉 상승추세 -> 5시간 이평 위로 올라오면 청산
        "H1: RSI2<5 & 일봉>SMA100, 청산 close>SMA5, 최대48h": ((r2 < 5) & up100, c > sma5, 48, None),
        "H2: H1 + 손절 -5%": ((r2 < 5) & up100, c > sma5, 48, 0.05),
        "H3: RSI2<5 & 일봉>SMA200": ((r2 < 5) & up200, c > sma5, 48, None),
        # 볼린저 하단(2.5σ) 이탈 + 상승추세 -> 중심선 복귀시 청산
        "H4: BB(20,2.5)하단 & 일봉>SMA100, 청산 중심선": ((c < bb_lo) & up100, c > bb_mid, 72, None),
        "H5: H4 + 손절 -5%": ((c < bb_lo) & up100, c > bb_mid, 72, 0.05),
        # 추세필터 없는 버전(비교용)
        "H6: RSI2<5 (추세필터 없음)": ((r2 < 5), c > sma5, 48, None),
    }


def main():
    rows, all_trades = [], {}
    for sym in ["BTCUSDT", "ETHUSDT"]:
        h = load_spot_1h(sym)
        for name, (en, ex, mh, stp) in variants(h).items():
            tr = simulate(h, en.fillna(False), ex.fillna(False), mh, stp)
            all_trades[(sym, name)] = tr
            for split, g in (("IS", tr[tr.entry_ts < OOS_START]), ("OOS", tr[tr.entry_ts >= OOS_START])):
                st = stats(g["ret"])
                yrs = ((g.entry_ts.max() - g.entry_ts.min()).days / 365) if len(g) > 1 else np.nan
                rows.append(dict(sym=sym[:3], strategy=name, split=split, **st,
                                 worst=g["ret"].min() if len(g) else np.nan, per_year=len(g) / yrs if yrs else np.nan))
    res = pd.DataFrame(rows)
    pd.to_pickle(all_trades, os.path.join(REPORTS, "dip_trades.pkl"))
    res.to_csv(os.path.join(REPORTS, "dip_results.csv"), index=False)
    show = res.copy()
    for col in ["win"]:
        show[col] = (show[col] * 100).round(1)
    for col in ["avg", "avg_win", "avg_loss", "total", "mdd", "worst"]:
        show[col] = (show[col] * 100).round(2)
    show["pf"] = show["pf"].round(2)
    show["per_year"] = show["per_year"].round(0)
    pd.set_option("display.width", 250)
    print(show[["sym", "strategy", "split", "n", "per_year", "win", "avg", "avg_win", "avg_loss", "pf", "total", "mdd", "worst"]].to_string(index=False))


if __name__ == "__main__":
    main()
