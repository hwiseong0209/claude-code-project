"""존 카터 TTM 스퀴즈 (LazyBear 공개 수식) 검증 — 나스닥(QQQ 일봉) + 코인(BTC·ETH·XRP·SOL 일봉/4시간봉).

지표: BB(20, 2.0, 모표준편차) / KC(20, 1.5 x SMA(TR,20)) / 모멘텀 = linreg(close - avg(avg(HH20,LL20), SMA20), 20)
진입: 스퀴즈 ON이 min_bars봉 이상 이어진 뒤 OFF(발사)된 봉 종가에서 결정 -> 다음 봉 시가 체결
      모멘텀 > 0 롱 / < 0 숏 (롱만 버전은 숏 신호 무시)
      프로(강한 스퀴즈): 그 스퀴즈 기간 중 BB가 KC(1.0배) 안에 들어간 적이 있어야 함
청산: '2봉 약화' = 모멘텀이 2봉 연속 0 쪽으로 줄어듦 / '0 교차' = 모멘텀 부호가 바뀜
손익: 시가 -> 다음 시가, 포지션 변경 시 비용, 레버리지 L배 (차입 이자 = 단기금리, 코인은 펀딩비)
"""
import glob
import io
import json
import os
import sys
import zipfile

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
    for i in range(n - 1, len(yv)):
        seg = yv[i - n + 1:i + 1]
        if np.isnan(seg).any():
            continue
        slope = (w * seg).sum()
        out[i] = seg.mean() + slope * (n - 1 - xm)
    return pd.Series(out, index=y.index)


def squeeze_signals(df, n=20, bb=2.0, kc=1.5, kc_pro=1.0):
    c, h, l = df.close, df.high, df.low
    basis = c.rolling(n).mean()
    dev = bb * c.rolling(n).std(ddof=0)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    rma = tr.rolling(n).mean()
    on = (basis - dev > basis - rma * kc) & (basis + dev < basis + rma * kc)
    on_pro = (basis - dev > basis - rma * kc_pro) & (basis + dev < basis + rma * kc_pro)
    mid = ((h.rolling(n).max() + l.rolling(n).min()) / 2 + basis) / 2
    mom = linreg_last(c - mid, n)
    return on, on_pro, mom


def positions(df, min_bars=5, exit_mode="2봉약화", long_only=False, pro=False):
    on, on_pro, mom = squeeze_signals(df)
    onv, prov, m = on.to_numpy(), on_pro.to_numpy(), mom.to_numpy()
    pos = np.zeros(len(df))
    cur, run, had_pro = 0, 0, False
    for i in range(len(df)):
        if np.isnan(m[i]):
            continue
        # 청산
        if cur != 0 and i >= 2:
            if exit_mode == "2봉약화":
                weak = (abs(m[i]) < abs(m[i - 1]) < abs(m[i - 2])) or np.sign(m[i]) != cur
            else:
                weak = np.sign(m[i]) != cur
            if weak:
                cur = 0
        # 스퀴즈 추적
        if onv[i]:
            run += 1
            had_pro = had_pro or prov[i]
        else:
            fired = run >= min_bars and (had_pro or not pro)
            if fired and cur == 0:
                d = 1 if m[i] > 0 else -1
                if not (long_only and d < 0):
                    cur = d
            run, had_pro = 0, False
        pos[i] = cur
    return pd.Series(pos, index=df.index)


def backtest(df, pos, lev, cost, carry):
    """carry: 봉별 보유 비용(롱 기준 양수, 숏은 음수 부호로 받음 — 코인 펀딩비) 또는 차입 이자."""
    R = df.open.shift(-1) / df.open - 1
    P = pos.shift(1).fillna(0) * lev
    sw = P.diff().abs().fillna(P.abs())
    ret = P * R - sw * cost - P * carry
    ret = ret.fillna(0)
    # 거래 단위 손익
    trades, acc, cur = [], 0.0, 0
    for p, r in zip(P.to_numpy(), ret.to_numpy()):
        s = int(np.sign(p))
        if s != cur:
            if cur != 0:
                trades.append(acc)
            cur, acc = s, 0.0
        if s != 0:
            acc = (1 + acc) * (1 + r) - 1
    return ret, np.array(trades), (P != 0).mean()


def summarize(ret, trades, inmkt, split, bars_per_year, name, **meta):
    out = dict(meta, 전략=name, 거래수=len(trades), 승률=round((trades > 0).mean() * 100) if len(trades) else np.nan,
               손익비=round(trades[trades > 0].mean() / -trades[trades <= 0].mean(), 2) if (trades > 0).any() and (trades <= 0).any() else np.nan,
               시장참여=f"{inmkt * 100:.0f}%")
    for p, m in (("앞", ret.index < split), ("뒤", ret.index >= split)):
        r = ret[m]
        eq = (1 + r).cumprod()
        yrs = len(r) / bars_per_year
        out[f"{p}_연수익"] = round((eq.iloc[-1] ** (1 / yrs) - 1) * 100, 1) if len(r) and eq.iloc[-1] > 0 else -100
        out[f"{p}_낙폭"] = round((eq / eq.cummax() - 1).min() * 100) if len(r) else np.nan
    return out


# ---------------- 데이터 ----------------
def qqq_daily():
    d = json.load(open(os.path.join(DATA, "raw", "yahoo", "QQQ.json")))
    r = d["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    adj = r["indicators"]["adjclose"][0]["adjclose"]
    df = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")} | {"adj": adj},
                      index=pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)).dropna()
    f = df.adj / df.close
    for k in ("open", "high", "low", "close"):
        df[k] = df[k] * f
    irx = pd.read_parquet(os.path.join(DATA, "yahoo_IRX_1d.parquet"))["close"].reindex(df.index).ffill()
    return df[["open", "high", "low", "close"]], (irx / 100 / 252).fillna(0)


def crypto_daily(sym):
    sp = pd.read_parquet(os.path.join(DATA, "spot1d_32.parquet"))
    df = sp[sp.sym == sym].set_index("ts")[["open", "high", "low", "close"]].sort_index()
    fund = np.full(len(df), 0.0003)
    fs = sorted(glob.glob(os.path.join(DATA, "raw", "funding_all", f"{sym}USDT-fundingRate-*.zip")))
    if fs:
        parts = []
        for f in fs:
            with zipfile.ZipFile(f) as z:
                raw = z.read(z.namelist()[0])
            x = pd.read_csv(io.BytesIO(raw))
            if not str(x.columns[0]).startswith("calc"):
                x = pd.read_csv(io.BytesIO(raw), header=None, names=["calc_time", "funding_interval_hours", "last_funding_rate"])
            parts.append(x)
        x = pd.concat(parts)
        x["ts"] = pd.to_datetime(x.calc_time.astype("int64"), unit="ms", utc=True).dt.floor("1D")
        daily = x.groupby("ts").last_funding_rate.sum()
        fund = daily.reindex(df.index).fillna(0.0003).to_numpy()
    return df, pd.Series(fund, index=df.index)


def crypto_4h(sym):
    import trend_portfolio as T  # noqa: F401
    frames = []
    for f in sorted(glob.glob(os.path.join(DATA, "raw", "h1", f"{sym}USDT-1h-*.zip"))):
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0])
        d = pd.read_csv(io.BytesIO(raw), header=0 if not raw[:1].isdigit() else None, usecols=range(5))
        d.columns = ["t", "open", "high", "low", "close"]
        frames.append(d)
    d = pd.concat(frames)
    d["ts"] = pd.to_datetime(d.t.astype("int64"), unit="ms", utc=True)
    d = d.drop_duplicates("ts").set_index("ts").sort_index()[["open", "high", "low", "close"]].astype(float)
    b = d.resample("4h").agg({"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    return b, pd.Series(0.0001, index=b.index)       # 4시간당 펀딩 약 0.01% (보수적)


if __name__ == "__main__":
    rows = []
    variants = [(ex, pro, lo) for ex in ("2봉약화", "0교차") for pro in (False, True) for lo in (True, False)]
    # A) 나스닥
    q, cash = qqq_daily()
    split = pd.Timestamp("2013-01-01")
    for ex, pro, lo in variants:
        pos = positions(q, exit_mode=ex, long_only=lo, pro=pro)
        for L in (1, 3):
            carry = pos.shift(1).fillna(0).abs() * 0 + (L - 1) / L * cash   # 레버리지 차입 이자(포지션 크기 대비)
            ret, tr, im = backtest(q, pos, L, 0.001, carry)
            ret = ret[ret.index >= "2000-01-03"]
            rows.append(summarize(ret, tr, im, split, 252, f"{'프로' if pro else '기본'}·{ex}·{'롱만' if lo else '롱숏'}·{L}배", 시장="QQQ 일봉"))
    bh = q.open.shift(-1) / q.open - 1
    rows.append(summarize(bh[bh.index >= "2000-01-03"].fillna(0), np.array([]), 1.0, split, 252, "(비교) QQQ 보유", 시장="QQQ 일봉"))
    print("nasdaq done", flush=True)
    # B) 코인 일봉 (2018~), 4시간봉 (2022~)
    for tf in ("일봉", "4시간봉"):
        for sym in ("BTC", "ETH", "XRP", "SOL"):
            df, fund = crypto_daily(sym) if tf == "일봉" else crypto_4h(sym)
            split = pd.Timestamp("2023-01-01", tz="UTC") if tf == "일봉" else pd.Timestamp("2024-07-01", tz="UTC")
            bpy = 365 if tf == "일봉" else 365 * 6
            for ex, pro, lo in variants:
                pos = positions(df, exit_mode=ex, long_only=lo, pro=pro)
                for L in (1, 3):
                    carry = fund * np.sign(pos.shift(1).fillna(0))
                    ret, tr, im = backtest(df, pos, L, 0.0007, carry)
                    rows.append(summarize(ret, tr, im, split, bpy, f"{'프로' if pro else '기본'}·{ex}·{'롱만' if lo else '롱숏'}·{L}배", 시장=f"{sym} {tf}"))
            bh = df.open.shift(-1) / df.open - 1
            rows.append(summarize(bh.fillna(0), np.array([]), 1.0, split, bpy, "(비교) 그냥 보유", 시장=f"{sym} {tf}"))
            print("done", sym, tf, flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "squeeze.csv"), index=False)
    pd.set_option("display.width", 250)
    pd.set_option("display.max_rows", 500)
    print(res.to_string(index=False))
