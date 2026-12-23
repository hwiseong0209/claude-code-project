"""서로 덜 닮은 전략 여러 개를 섞으면 '위험 대비 수익(샤프)'이 올라가는가 -> 그만큼 레버리지를 더 쓸 수 있다.
구성(일간 수익, 비용 포함):
 S1 나스닥 변동성맞춤 ETF (verify_final.sim_etf)
 S2 코너스 묶음 13개 ETF 1배 (다음날 시가 체결)
 S3 코인 터틀 메이저4 (BTC·ETH·XRP·SOL, 1회 위험 1%, 6개 기간 평균, 실제 펀딩비)
 S4 VIX 매도 콘탱고만 0.5배
 S5 코인 코너스 묶음 (BTC·ETH, 4개 기법 합집합, 1배)
섞는 법: 최근 60일 변동성의 역수로 비중(위험 균등) -> 전체를 목표 변동성에 맞춤(최대 4배). 기간 2019-10 ~ 2026-10
"""
import contextlib
import io
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import REPORTS  # noqa: E402


def to_naive(s):
    s = s.copy()
    s.index = pd.to_datetime(s.index)
    if s.index.tz is not None:
        s.index = s.index.tz_localize(None)
    s.index = s.index.normalize()
    return s.groupby(level=0).sum()


def streams():
    out = {}
    with contextlib.redirect_stdout(io.StringIO()):
        import verify_final as VF
        eq = VF.sim_etf()
    out["S1 나스닥변동성맞춤"] = to_naive(eq.pct_change().fillna(0))
    import connors_combo as CC
    import famous10 as F
    import pandas as _pd
    irx = _pd.read_parquet(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "data", "yahoo_IRX_1d.parquet"))["close"]
    irx.index = pd.to_datetime(irx.index).tz_localize(None) if getattr(irx.index, "tz", None) else pd.to_datetime(irx.index)
    P, R = CC.build(CC.U["지수+섹터13"], "시가")
    r2, _ = CC.portfolio(P, R, 1, "고정", 1.0, irx / 100 / 252)
    out["S2 코너스ETF13"] = to_naive(r2)
    import trend_checks as TC
    import trend_portfolio as T
    with contextlib.redirect_stdout(io.StringIO()):
        O, H, L, C, perp, Fd = TC.setup()
    maj = ["BTC", "ETH", "XRP", "SOL"]
    O, H, L, C, perp, Fd = (x[maj] for x in (O, H, L, C, perp, Fd))
    nets = [TC.run(T.turtle(H, L, C, O, N, 0.01), O, Fd, perp)[0] for N in [10, 15, 20, 30, 40, 55]]
    out["S3 코인터틀"] = to_naive(pd.concat(nets, axis=1).mean(axis=1))
    import vol_premium as VP
    vixy = VP.px("VIXY").pct_change()
    vix, v3 = VP.px("%5EVIX", "close").reindex(vixy.index).ffill(), VP.px("%5EVIX3M", "close").reindex(vixy.index).ffill()
    pos = (vix < v3).astype(float).shift(1).fillna(0) * 0.5
    cash = (irx.reindex(vixy.index).ffill() / 100 / 252).fillna(0)
    out["S4 VIX매도"] = to_naive(-pos * vixy - pos.diff().abs().fillna(0) * 0.001 - pos * 0.01 / 252 + (1 - pos) * cash)
    rs = []
    for sym in ("BTC", "ETH"):
        df = F.crypto(sym)
        S = F.strategies(df)
        p = np.zeros(len(df))
        for k in CC.KEYS:
            for a, pe, b, px in S[k]:
                p[a:b] = 1
        p = pd.Series(p, index=df.index)
        r = p * df.close.pct_change().shift(-1) - p.diff().abs().fillna(0) * F.COST
        r.index = r.index + pd.Timedelta(days=1)
        rs.append(r.fillna(0))
    out["S5 코인코너스"] = to_naive(pd.concat(rs, axis=1).mean(axis=1))
    return out


def combine(D, target_vol, cap=4.0, win=60):
    vol = D.rolling(win, min_periods=20).std() * np.sqrt(365)
    w = (1 / vol).div((1 / vol).sum(axis=1), axis=0).shift(1)
    base = (w * D).sum(axis=1)
    pv = base.rolling(win, min_periods=20).std().shift(1) * np.sqrt(365)
    lev = (target_vol / pv).clip(upper=cap).fillna(0) if target_vol else pd.Series(1.0, index=D.index)
    return lev * base - (lev - 1).clip(lower=0) * 0.05 / 365, lev


def stats(r, name):
    eq = (1 + r).cumprod()
    yrs = (r.index[-1] - r.index[0]).days / 365.25
    m = (1 + r).resample("ME").prod() - 1
    return dict(전략=name, 연복리=(eq.iloc[-1] ** (1 / yrs) - 1) * 100 if eq.iloc[-1] > 0 else -100, 낙폭=(eq / eq.cummax() - 1).min() * 100,
                샤프=r.mean() / r.std() * np.sqrt(365), 월평균=m.mean() * 100, 월승률=(m > 0).mean() * 100, 최악월=m.min() * 100,
                월5퍼이상=(m >= 0.05).mean() * 100)


if __name__ == "__main__":
    S = streams()
    idx = pd.date_range("2019-10-01", "2026-10-31", freq="D")
    D = pd.DataFrame({k: v.reindex(idx).fillna(0) for k, v in S.items()})
    pd.set_option("display.width", 250)
    print("[상관계수]")
    print(D.resample("W").sum().corr().round(2).to_string())
    rows = [stats(D[c], c) for c in D.columns]
    rows.append(stats(D.mean(axis=1), "섞기: 단순 균등"))
    for tv in (None, 0.10, 0.15, 0.20, 0.25, 0.30):
        r, lev = combine(D, tv)
        rows.append(stats(r[r.index >= "2020-01-01"], f"섞기: 위험균등" + (f" 목표변동성{int(tv*100)}%(평균 {lev[lev.index>='2020'].mean():.1f}배)" if tv else " 1배")))
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "multi_strat.csv"), index=False)
    print(res.round(2).to_string(index=False))
    yr = {}
    for c in list(D.columns):
        yr[c] = ((1 + D[c]).resample("YE").prod() - 1) * 100
    r, _ = combine(D, 0.20)
    yr["섞기 목표20%"] = ((1 + r).resample("YE").prod() - 1) * 100
    print(pd.DataFrame(yr).round(1).to_string())
