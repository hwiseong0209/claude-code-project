"""추세·모멘텀 9년 검증 (2018~2026.10, 현물 일봉 32개 코인, 상장폐지 코인 포함, 실제 펀딩비).

데이터 처리
- LUNA: 2022-05-13 이후 제거 (옛 LUNA 폭락 후 새 LUNA가 같은 이름으로 재상장됨)
- FTT: 2022-11 거래 중단 이후 제거 (311일 뒤 재상장)
펀딩비: 바이낸스 실제 펀딩비(있는 기간) / 선물이 없던 기간은 하루 0.03% (롱이 지불, 숏이 수령)
그 외 규칙은 trend_portfolio.py 와 동일 (교과서 값 고정)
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
import trend_portfolio as T  # noqa: E402

CUT = {"LUNA": "2022-05-13", "FTT": "2022-11-12"}


def read_zip(f, names):
    with zipfile.ZipFile(f) as z:
        raw = z.read(z.namelist()[0])
    hdr = not raw[:1].isdigit()
    d = pd.read_csv(io.BytesIO(raw), header=0 if hdr else None)
    if not hdr:
        d = d.iloc[:, :len(names)]
        d.columns = names
    return d


def load():
    cache = os.path.join(DATA, "spot1d_32.parquet")
    if os.path.exists(cache):
        return pd.read_parquet(cache)
    rows = []
    for f in sorted(glob.glob(os.path.join(DATA, "raw", "spot1d", "*.zip"))):
        s = os.path.basename(f).split("USDT")[0]
        d = read_zip(f, ["t", "open", "high", "low", "close", "volume"]).iloc[:, :6]
        d.columns = ["t", "open", "high", "low", "close", "volume"]
        t = d["t"].astype("int64")
        d["ts"] = pd.to_datetime(np.where(t > 1e14, t // 1000, t), unit="ms", utc=True)
        d["sym"] = s
        rows.append(d)
    df = pd.concat(rows).drop_duplicates(["sym", "ts"])
    for s, c in CUT.items():
        df = df[~((df.sym == s) & (df.ts >= pd.Timestamp(c, tz="UTC")))]
    df = df[["ts", "sym", "open", "high", "low", "close", "volume"]]
    df[["open", "high", "low", "close", "volume"]] = df[["open", "high", "low", "close", "volume"]].astype(float)
    df.to_parquet(cache)
    return df


def funding_panel(index, cols):
    F = pd.DataFrame(np.nan, index=index, columns=cols)
    for s in cols:
        fs = sorted(glob.glob(os.path.join(DATA, "raw", "funding_all", f"{s}USDT-fundingRate-*.zip")))
        if not fs:
            continue
        d = pd.concat(read_zip(f, ["calc_time", "funding_interval_hours", "last_funding_rate"]) for f in fs)
        d["ts"] = pd.to_datetime(d["calc_time"].astype("int64"), unit="ms", utc=True)
        daily = d.groupby(d.ts.dt.floor("1D"))["last_funding_rate"].sum()
        F[s] = daily.reindex(index)
    return F.fillna(0.0003)


def run_portfolio(W, O, F, G):
    W = W.clip(lower=-T.caps(W.columns), upper=T.caps(W.columns), axis=1).fillna(0)
    gross = W.abs().sum(axis=1)
    W = W.mul(np.minimum(1, G / gross.replace(0, np.nan)).fillna(1), axis=0)
    W = W.where(O.shift(-2).notna() & O.shift(-1).notna(), 0)
    r = O.shift(-2) / O.shift(-1) - 1
    pnl = (W * r).sum(axis=1)
    turn = W.diff().abs().sum(axis=1).fillna(W.abs().sum(axis=1))
    fund = (W * F.shift(-1)).sum(axis=1)          # 보유 중 펀딩비 (롱 +면 지불)
    net = (pnl - turn * T.COST - fund).shift(2).fillna(0)
    return net, W


def yearly(net):
    return ((1 + net).groupby(net.index.year).prod() - 1) * 100


if __name__ == "__main__":
    df = load()
    O, H, L, C = (df.pivot(index="ts", columns="sym", values=c).sort_index() for c in ["open", "high", "low", "close"])
    F = funding_panel(C.index, C.columns)
    print("코인", len(C.columns), "개 | 기간", C.index.min().date(), "~", C.index.max().date())
    strategies = {
        "터틀20 위험0.5%": T.turtle(H, L, C, O, 20, 0.005),
        "터틀55 위험0.5%": T.turtle(H, L, C, O, 55, 0.005),
        "터틀20 위험1%": T.turtle(H, L, C, O, 20, 0.01),
        "TSMOM30 변동성20%": T.tsmom(C, 30, 0.2),
        "TSMOM90 변동성20%": T.tsmom(C, 90, 0.2),
    }
    table, summ = {}, []
    for name, W in strategies.items():
        net, Wf = run_portfolio(W, O, F, 3)
        net = net[net.index >= "2018-03-01"]
        table[name] = yearly(net).round(1)
        eq = (1 + net).cumprod()
        yrs = len(net) / 365
        summ.append(dict(전략=name, 연수익=f"{(eq.iloc[-1] ** (1 / yrs) - 1) * 100:.1f}%",
                         최대낙폭=f"{(eq / eq.cummax() - 1).min() * 100:.0f}%",
                         샤프=round(net.mean() / net.std() * np.sqrt(365), 2),
                         플러스연도=f"{(yearly(net) > 0).sum()}/{len(yearly(net))}"))
    b = C["BTC"].pct_change(fill_method=None).fillna(0)
    b = b[b.index >= "2018-03-01"]
    table["(비교) BTC 보유"] = yearly(b).round(1)
    eq = (1 + b).cumprod()
    summ.append(dict(전략="(비교) BTC 보유", 연수익=f"{(eq.iloc[-1] ** (365 / len(b)) - 1) * 100:.1f}%",
                     최대낙폭=f"{(eq / eq.cummax() - 1).min() * 100:.0f}%", 샤프=round(b.mean() / b.std() * np.sqrt(365), 2),
                     플러스연도=f"{(yearly(b) > 0).sum()}/{len(yearly(b))}"))
    pd.set_option("display.width", 250)
    print("\n[연도별 수익률 %] (2026은 10월까지)")
    print(pd.DataFrame(table).T.to_string())
    print("\n[9년 전체]")
    print(pd.DataFrame(summ).to_string(index=False))
    pd.DataFrame(table).to_csv(os.path.join(REPORTS, "trend_long_yearly.csv"))
