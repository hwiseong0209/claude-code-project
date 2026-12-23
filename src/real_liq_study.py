"""실제 청산 데이터(Tardis 무료 샘플: 매달 1일, 바이낸스+바이비트)로 검증.

1) 실제 청산 vs 내가 썼던 OI 추정치가 얼마나 맞았나
2) 실제 '줄청산' 직후 BTC 가격: 따라가기 vs 반대로
side: sell = 롱 청산(강제 매도), buy = 숏 청산(강제 매수)
"""
import glob
import os
import re
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402

RAW = os.path.join(DATA, "raw", "tardis")
COST = 0.0014


def load_liqs(coin="BTCUSDT"):
    files = {}
    for f in glob.glob(os.path.join(RAW, "*.csv.gz")):
        ex, sym, d = re.match(r".*/(.+?)_(.+?)_(\d{4}-\d{2}-\d{2})", f).groups()
        if sym in (coin, "PERPETUALS"):
            # 같은 거래소/날짜에 개별 파일과 PERPETUALS 둘 다 있으면 개별 파일 사용
            if (ex, d) not in files or sym == coin:
                files[(ex, d)] = f
    dfs = []
    for (ex, d), f in files.items():
        x = pd.read_csv(f, usecols=["exchange", "symbol", "timestamp", "side", "price", "amount"])
        x = x[x.symbol == coin]
        x["usd"] = x.price * x.amount
        dfs.append(x)
    df = pd.concat(dfs)
    df["ts"] = pd.to_datetime(df.timestamp, unit="us", utc=True)
    cov = pd.DataFrame(list(files.keys()), columns=["exchange", "day"])
    return df, cov


def main():
    liq, cov = load_liqs()
    days = sorted(cov.day.unique())
    print(f"BTC 실제 청산 데이터: {len(days)}일, 청산 {len(liq):,}건, 총 ${liq.usd.sum()/1e9:.2f}B")
    by_day = liq.groupby([liq.ts.dt.strftime('%Y-%m-%d'), "side"]).usd.sum().unstack(fill_value=0) / 1e6
    print("하루 청산액(백만$) 중앙값: 롱", round(by_day.get("sell", pd.Series([0])).median(), 1),
          "/ 숏", round(by_day.get("buy", pd.Series([0])).median(), 1),
          "| 최대일:", by_day.sum(axis=1).idxmax(), round(by_day.sum(axis=1).max(), 1))

    # 1분 단위 롱/숏 청산액
    liq["min"] = liq.ts.dt.floor("1min")
    m = liq.pivot_table(index="min", columns="side", values="usd", aggfunc="sum", fill_value=0)
    m = m.rename(columns={"sell": "long_liq", "buy": "short_liq"})
    k = pd.read_parquet(os.path.join(DATA, "BTCUSDT_1m.parquet"))
    grid = pd.DatetimeIndex([t for d in days for t in pd.date_range(d, periods=1440, freq="1min", tz="UTC")])
    m = m.reindex(grid, fill_value=0)
    for c in ["long_liq", "short_liq"]:
        if c not in m:
            m[c] = 0.0
    m5 = m.rolling(5).sum()  # 1분봉 t-4..t 합 (t분 시작 봉 포함)
    # 5분 피처(T 시각 = T-5분~T 구간)와 맞추려면 T-1분 시작 봉까지의 합을 써야 함
    m5_feat = m5.copy()
    m5_feat.index = m5_feat.index + pd.Timedelta(minutes=1)

    # ---------- 1) OI 추정치와 비교 ----------
    f = pd.read_parquet(os.path.join(DATA, "BTC_5m_feat.parquet"))
    f = f[f.index.strftime('%Y-%m-%d').isin(days)]
    j = f.join(m5_feat.rename(columns={"long_liq": "L5", "short_liq": "S5"}), how="inner")
    est_long = (j.ret5_z <= -4) & (j.doi5_z <= -3)
    est_short = (j.ret5_z >= 4) & (j.doi5_z <= -3)
    big_L = j.L5 >= j.L5.quantile(0.99)
    big_S = j.S5 >= j.S5.quantile(0.99)
    print("\n=== 1) OI 추정 vs 실제 청산 (5분 구간, 해당 날짜들만) ===")
    print(f"롱 줄청산 추정 {est_long.sum()}회 중 실제 상위1% 롱청산 구간과 일치: {(est_long & big_L).sum()}회"
          f" | 실제 상위1% 롱청산 {big_L.sum()}회 중 추정이 잡은 것: {(est_long & big_L).sum()}회")
    print(f"숏 줄청산 추정 {est_short.sum()}회 중 일치: {(est_short & big_S).sum()}회"
          f" | 실제 상위1% 숏청산 {big_S.sum()}회 중 추정이 잡은 것: {(est_short & big_S).sum()}회")
    print("5분 롱청산액과 'OI감소x가격하락' 상관:",
          round(np.corrcoef(j.L5.fillna(0), (-j.ret5.clip(upper=0) * -j.doi5.clip(upper=0)).fillna(0))[0, 1], 2))

    # ---------- 2) 실제 줄청산 이벤트 스터디 ----------
    o, c = k["open"], k["close"]
    rows = []
    for side in ["long_liq", "short_liq"]:
        for thr in [250_000, 1_000_000, 3_000_000]:
            hit = m5[side] >= thr
            last = None
            for t in m5.index[hit.values]:
                if last is not None and t - last < pd.Timedelta(minutes=30):
                    continue
                last = t
                entry = t + pd.Timedelta(minutes=1)
                if entry not in o.index:
                    continue
                i = o.index.get_loc(entry)
                p0 = o.iat[i]
                r = {h: c.iat[i + h - 1] / p0 - 1 for h in [5, 15, 30, 60, 240] if i + h - 1 < len(c)}
                rows.append(dict(side=side, thr=thr, ts=t, usd5=m5.at[t, side], **{f"r{h}": v for h, v in r.items()}))
    ev = pd.DataFrame(rows)
    ev.to_csv(os.path.join(REPORTS, "real_liq_events.csv"), index=False)
    print("\n=== 2) 실제 줄청산(직전 5분 청산액 기준) 직후 BTC ===")
    print("따라가기 = 롱청산→숏, 숏청산→롱 / 수수료 0.14% 차감 / 승률%, 평균%")
    for (side, thr), g in ev.groupby(["side", "thr"]):
        sign = -1 if side == "long_liq" else 1
        parts = []
        for h in [5, 15, 60, 240]:
            fol = sign * g[f"r{h}"] - COST
            fad = -sign * g[f"r{h}"] - COST
            parts.append(f"{h}분 따라 {(fol>0).mean()*100:4.0f}% {fol.mean()*100:+.2f} / 반대 {(fad>0).mean()*100:4.0f}% {fad.mean()*100:+.2f}")
        name = "롱청산" if side == "long_liq" else "숏청산"
        print(f"{name} ≥${thr/1e6:.2f}M  n={len(g):3d} | " + " | ".join(parts))


if __name__ == "__main__":
    main()
