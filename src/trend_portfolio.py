"""보유기간을 늘린 추세·모멘텀 포트폴리오 (일봉, 21개 코인, 상장폐지 코인 포함).

공통
- 일봉 종가(UTC 00:00)로 신호 확정 -> 다음 날 시가(=다음 1시간봉 시가)에 체결
- 비용: 포지션 변경분 x 0.07% (테이커+슬리피지), 보유 중 펀딩비 하루 0.03% (방향 무관, 보수적)
- 레버리지 한도: 코인별 BTC·ETH 10배, 나머지 5배 / 계좌 전체 노출 한도 G배
- 데이터가 끝난 코인(상장폐지)은 마지막 가격에 강제 정리

전략 (교과서 값 고정)
1) 터틀 돌파: N일 최고가 돌파 롱 / N일 최저가 이탈 숏, N/2일 반대 채널 이탈 시 청산, 2xATR(20) 손절.
   크기 = '손절까지 가면 계좌 r% 손실' (r = 0.5% / 1%)
2) 시계열 모멘텀(TSMOM): 30일/90일 수익률 부호로 롱/숏, 코인별 연 변동성 목표로 크기 조절.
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

RAW = os.path.join(DATA, "raw", "h1")
COST = 0.0007
FUND_DAY = 0.0003
IS_END = pd.Timestamp("2025-01-01", tz="UTC")
CAP10 = {"BTC", "ETH"}


def load_daily():
    cache = os.path.join(DATA, "daily_21.parquet")
    if os.path.exists(cache):
        return pd.read_parquet(cache)
    frames = {}
    cols = ["t", "open", "high", "low", "close", "volume"]
    for f in sorted(glob.glob(os.path.join(RAW, "*.zip"))):
        sym = os.path.basename(f).split("USDT")[0]
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0])
        hdr = not raw[:1].isdigit()
        d = pd.read_csv(io.BytesIO(raw), header=0 if hdr else None, usecols=range(6))
        d.columns = cols
        frames.setdefault(sym, []).append(d)
    out = []
    for sym, fs in frames.items():
        d = pd.concat(fs)
        d["ts"] = pd.to_datetime(d["t"].astype("int64"), unit="ms", utc=True)
        d = d.drop_duplicates("ts").set_index("ts").sort_index()[["open", "high", "low", "close", "volume"]].astype(float)
        day = d.resample("1D").agg({"open": "first", "high": "max", "low": "min", "close": "last", "volume": "sum"}).dropna()
        day["sym"] = sym
        out.append(day)
    df = pd.concat(out).reset_index().rename(columns={"index": "ts"})
    df.to_parquet(cache)
    return df


def panel(df, col):
    return df.pivot(index="ts", columns="sym", values=col).sort_index()


def atr(H, L, C, n=20):
    pc = C.shift(1)
    tr = pd.concat([H - L, (H - pc).abs(), (L - pc).abs()]).groupby(level=0).max()
    return tr.rolling(n).mean()


def caps(cols):
    return pd.Series({c: (10 if c in CAP10 else 5) for c in cols})


def run_portfolio(W, O, C, G):
    """W: 목표 비중(계좌 대비 명목, 부호=방향), t일 종가에 결정 -> t+1 시가 체결.
    수익: t+1 시가 -> t+2 시가."""
    W = W.clip(lower=-caps(W.columns), upper=caps(W.columns), axis=1).fillna(0)
    gross = W.abs().sum(axis=1)
    W = W.mul(np.minimum(1, G / gross.replace(0, np.nan)).fillna(1), axis=0)
    W = W.where(O.shift(-2).notna() & O.shift(-1).notna(), 0)   # 데이터 끝(상장폐지)이면 정리
    r = O.shift(-2) / O.shift(-1) - 1
    pnl = (W * r).sum(axis=1)
    turn = W.diff().abs().sum(axis=1).fillna(W.abs().sum(axis=1))
    cost = turn * COST + W.abs().sum(axis=1) * FUND_DAY
    net = (pnl - cost).shift(2).fillna(0)   # 실현 시점(t+2 시가)에 기록
    return net, W


def turtle(H, L, C, O, N, risk):
    up = H.rolling(N).max().shift(1)
    dn = L.rolling(N).min().shift(1)
    xu = H.rolling(N // 2).max().shift(1)
    xd = L.rolling(N // 2).min().shift(1)
    a = atr(H, L, C)
    pos = pd.DataFrame(0.0, index=C.index, columns=C.columns)
    for s in C.columns:
        c, u, d_, eu, ed, at = (x[s].to_numpy() for x in (C, up, dn, xu, xd, a))
        p = np.zeros(len(c))
        cur, stop, w = 0, np.nan, 0.0
        for i in range(len(c)):
            if np.isnan(c[i]) or np.isnan(u[i]) or np.isnan(at[i]):
                cur, w = 0, 0.0
                p[i] = 0
                continue
            if cur == 1 and (c[i] < ed[i] or c[i] < stop):
                cur, w = 0, 0.0
            elif cur == -1 and (c[i] > eu[i] or c[i] > stop):
                cur, w = 0, 0.0
            if cur == 0:
                if c[i] > u[i]:
                    cur, stop = 1, c[i] - 2 * at[i]
                elif c[i] < d_[i]:
                    cur, stop = -1, c[i] + 2 * at[i]
                if cur != 0:
                    w = risk / (2 * at[i] / c[i])      # 손절(2ATR)까지 가면 계좌 risk 손실
            p[i] = cur * w
        pos[s] = p
    return pos


def tsmom(C, look, target_vol=0.20, n_assets_scale=True):
    ret = C.pct_change(fill_method=None)
    vol = ret.rolling(60).std() * np.sqrt(365)
    sig = np.sign(C / C.shift(look) - 1)
    live = C.notna().sum(axis=1).clip(lower=1)
    w = sig * (target_vol / vol)
    if n_assets_scale:
        w = w.div(live, axis=0) * np.sqrt(live).values[:, None]  # 포트폴리오 전체 변동성 대략 목표 근처
    return w


def trades_from_weights(W, O):
    """포지션 구간별 손익(1배 기준, 비용 제외) -> 승률/손익비 참고용."""
    res = []
    r = O.shift(-2) / O.shift(-1) - 1
    for s in W.columns:
        w = np.sign(W[s].fillna(0).to_numpy())
        rr = r[s].fillna(0).to_numpy()
        cur, acc = 0, 0.0
        for i in range(len(w)):
            if w[i] != cur:
                if cur != 0:
                    res.append(acc - 2 * COST)
                cur, acc = w[i], 0.0
            if cur != 0:
                acc = (1 + acc) * (1 + cur * rr[i]) - 1
    return np.array(res)


def stats(net, label):
    out = []
    for p, m in (("2022~24", net.index < IS_END), ("2025~26", net.index >= IS_END)):
        d = net[m]
        eq = (1 + d).cumprod()
        yrs = len(d) / 365
        mdd = (eq / eq.cummax() - 1).min()
        monthly = (1 + d).resample("ME").prod() - 1
        out.append(dict(전략=label, 기간=p, 연수익=f"{(eq.iloc[-1] ** (1 / yrs) - 1) * 100:.1f}%",
                        최대낙폭=f"{mdd * 100:.0f}%", 샤프=round(d.mean() / d.std() * np.sqrt(365), 2) if d.std() > 0 else np.nan,
                        최악의달=f"{monthly.min() * 100:.0f}%", 플러스달비율=f"{(monthly > 0).mean() * 100:.0f}%"))
    return out


if __name__ == "__main__":
    df = load_daily()
    O, H, L, C = (panel(df, c) for c in ["open", "high", "low", "close"])
    print("코인:", list(C.columns), "| 기간:", C.index.min().date(), "~", C.index.max().date())
    rows, extra = [], []
    for N in [20, 55]:
        for risk in [0.005, 0.01]:
            for G in [2, 3]:
                W = turtle(H, L, C, O, N, risk)
                net, Wf = run_portfolio(W, O, C, G)
                lab = f"터틀 {N}일, 1회위험 {risk*100:.1f}%, 총노출≤{G}배"
                rows += stats(net, lab)
                tr = trades_from_weights(Wf, O)
                lv = Wf.abs().sum(axis=1)
                extra.append(dict(전략=lab, 거래수=len(tr), 승률=f"{(tr > 0).mean() * 100:.0f}%",
                                  손익비=round(tr[tr > 0].mean() / -tr[tr <= 0].mean(), 2),
                                  평균총노출=f"{lv[lv > 0].mean():.2f}배"))
    for look in [30, 90]:
        for tv in [0.2, 0.4]:
            W = tsmom(C, look, tv)
            net, Wf = run_portfolio(W, O, C, 3)
            lab = f"TSMOM {look}일, 목표변동성 {int(tv*100)}%"
            rows += stats(net, lab)
            lv = Wf.abs().sum(axis=1)
            tr = trades_from_weights(Wf, O)
            extra.append(dict(전략=lab, 거래수=len(tr), 승률=f"{(tr > 0).mean() * 100:.0f}%",
                              손익비=round(tr[tr > 0].mean() / -tr[tr <= 0].mean(), 2), 평균총노출=f"{lv[lv > 0].mean():.2f}배"))
    # 비교 기준: BTC 단순 보유
    b = C["BTC"].pct_change(fill_method=None).fillna(0)
    rows += stats(b, "비교: BTC 그냥 보유")
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "trend_portfolio.csv"), index=False)
    pd.set_option("display.width", 250)
    print(res.pivot_table(index="전략", columns="기간", values=["연수익", "최대낙폭", "샤프", "최악의달", "플러스달비율"], aggfunc="first").to_string())
    print(pd.DataFrame(extra).to_string(index=False))
