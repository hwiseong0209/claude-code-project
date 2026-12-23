"""수익 기준 단타 추세 전략 라이브러리.

공통 규칙
- 신호는 봉 '종가'에 확정 -> 다음 봉 '시가'에 체결 (미래정보 없음)
- 비용: 포지션이 바뀔 때마다 |변화량| x 0.07% (테이커 0.05% + 슬리피지 0.02%)
- 펀딩비: 방향과 무관하게 보유 중이면 8시간당 0.01% 차감 (보수적)
- 포지션 크기: 코인별 1배(계좌 대비) 기준. 포트폴리오는 코인별 동일 비중 평균.
"""
import os

import numpy as np
import pandas as pd

from common import DATA

COST_SIDE = 0.0007
FUNDING_PER_H = 0.0001 / 8
IS_END = pd.Timestamp("2025-01-01", tz="UTC")   # 인샘플 2022-01 ~ 2024-12, 검증 2025-01 ~ 2026-11


_cache = {}


def bars(sym, tf):
    """1분봉 -> tf 봉 (예: '15min', '1h')."""
    key = (sym, tf)
    if key in _cache:
        return _cache[key]
    k = pd.read_parquet(os.path.join(DATA, f"{sym}_1m.parquet"))
    b = k.resample(tf, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last", "quote_volume": "sum"}).dropna()
    _cache[key] = b
    return b


def pnl_from_position(b, pos, tf_hours):
    """pos[t] = t봉 종가에 정한 목표 포지션(-1~1). t+1 시가 ~ t+2 시가 수익을 먹음."""
    o = b["open"]
    fwd = o.shift(-2) / o.shift(-1) - 1           # t+1 시가 -> t+2 시가
    pos = pos.fillna(0).clip(-1, 1)
    gross = pos * fwd
    turn = pos.diff().abs().fillna(pos.abs())
    cost = turn * COST_SIDE + pos.abs() * FUNDING_PER_H * tf_hours
    net = (gross - cost).fillna(0)
    # 수익은 실제로 실현되는 t+2 시가 시각에 기록
    net.index = b.index
    return net.shift(2).fillna(0), pos


def trades_from_position(b, pos, net):
    """포지션 구간을 '거래' 단위로 묶어서 승률/손익비 계산용."""
    p = pos.fillna(0).to_numpy()
    r = net.to_numpy()
    out, cur, acc, start = [], 0.0, 0.0, None
    for i in range(len(p)):
        # i봉에서 정한 포지션의 손익은 i+2 시점에 기록됨
        if i >= 2:
            acc += r[i] if cur != 0 or p[i - 2] != 0 else 0.0
        if p[i] != cur:
            if cur != 0:
                out.append((start, b.index[i], cur, acc))
            cur, acc, start = p[i], 0.0, b.index[i]
    return pd.DataFrame(out, columns=["start", "end", "side", "ret"])


# ---------------- 전략 1: 돈치안 돌파 ----------------
def donchian(b, n_entry, n_exit):
    """N봉 최고가 돌파 -> 롱, N봉 최저가 이탈 -> 숏. 반대쪽 n_exit봉 채널 이탈 시 청산."""
    h, l, c = b["high"], b["low"], b["close"]
    up = h.rolling(n_entry).max().shift(1)
    dn = l.rolling(n_entry).min().shift(1)
    ex_lo = l.rolling(n_exit).min().shift(1)
    ex_hi = h.rolling(n_exit).max().shift(1)
    cn, upn, dnn, exl, exh = (x.to_numpy() for x in (c, up, dn, ex_lo, ex_hi))
    pos = np.zeros(len(b))
    cur = 0
    for i in range(len(b)):
        if np.isnan(upn[i]):
            continue
        if cur == 1 and cn[i] < exl[i]:
            cur = 0
        elif cur == -1 and cn[i] > exh[i]:
            cur = 0
        if cur <= 0 and cn[i] > upn[i]:
            cur = 1
        elif cur >= 0 and cn[i] < dnn[i]:
            cur = -1
        pos[i] = cur
    return pd.Series(pos, index=b.index)


# ---------------- 전략 2: 이동평균 추세 ----------------
def ema_trend(b, fast, slow):
    c = b["close"]
    f, s = c.ewm(span=fast, adjust=False).mean(), c.ewm(span=slow, adjust=False).mean()
    pos = np.sign(f - s)
    pos.iloc[:slow] = 0
    return pos


# ---------------- 전략 3: 변동성 돌파 (롱/숏) ----------------
def vol_breakout(sym, k_mult, stop_at_open=False, day_start_hour=0):
    """일 시가 + k*전일 변동폭 돌파 -> 롱, 일 시가 - k*전일 변동폭 이탈 -> 숏. 그날 마감에 청산.
    1분봉으로 실제 돌파 시점/가격을 찾는다. 하루 1회(먼저 터진 쪽)만 진입."""
    k = pd.read_parquet(os.path.join(DATA, f"{sym}_1m.parquet"))
    off = pd.Timedelta(hours=day_start_hour)
    day = (k.index - off).floor("1D")
    o, h, l, c = (k[x].to_numpy() for x in ["open", "high", "low", "close"])
    d = pd.DataFrame({"day": day, "i": np.arange(len(k))}).groupby("day")["i"].agg(["first", "last"])
    d["open"] = o[d["first"].to_numpy()]
    d["close"] = c[d["last"].to_numpy()]
    hi = pd.Series(h).groupby(day.to_numpy()).max().reindex(d.index).to_numpy()
    lo = pd.Series(l).groupby(day.to_numpy()).min().reindex(d.index).to_numpy()
    d["prev_range"] = pd.Series(hi - lo, index=d.index).shift(1)
    rows = []
    for dt, r in d.iterrows():
        if np.isnan(r["prev_range"]) or r["prev_range"] <= 0:
            continue
        a, z = int(r["first"]), int(r["last"])
        up_lv = r["open"] + k_mult * r["prev_range"]
        dn_lv = r["open"] - k_mult * r["prev_range"]
        hh, ll = h[a:z + 1], l[a:z + 1]
        iu = np.argmax(hh >= up_lv) if (hh >= up_lv).any() else None
        idn = np.argmax(ll <= dn_lv) if (ll <= dn_lv).any() else None
        if iu is None and idn is None:
            continue
        if idn is None or (iu is not None and iu < idn):
            side, j, lv = 1, a + iu, up_lv
            px = max(lv, o[j])
        elif iu is None or idn < iu:
            side, j, lv = -1, a + idn, dn_lv
            px = min(lv, o[j])
        else:  # 같은 1분봉에서 양쪽 다 -> 판단 불가, 건너뜀
            continue
        exit_px, exit_j = c[z], z
        if stop_at_open:
            seg = l[j + 1:z + 1] if side == 1 else h[j + 1:z + 1]
            hit = (seg <= r["open"]) if side == 1 else (seg >= r["open"])
            if hit.any():
                exit_j = j + 1 + int(np.argmax(hit))
                exit_px = r["open"]
        held_h = (exit_j - j) / 60
        ret = side * (exit_px / px - 1) - 2 * COST_SIDE - FUNDING_PER_H * held_h
        rows.append((k.index[j], k.index[exit_j], side, ret))
    return pd.DataFrame(rows, columns=["start", "end", "side", "ret"])


def daily_series_from_trades(tr, idx_days):
    s = tr.groupby(tr["end"].dt.floor("1D"))["ret"].sum()
    return s.reindex(idx_days, fill_value=0.0)


def perf(daily, label=""):
    """일별 수익률 시리즈 -> 성과 지표 (단리 합산 기준 + 복리 CAGR)."""
    d = daily.fillna(0)
    if len(d) < 2:
        return {}
    yrs = len(d) / 365
    eq = (1 + d).cumprod()
    mdd = (eq / eq.cummax() - 1).min()
    cagr = eq.iloc[-1] ** (1 / yrs) - 1 if eq.iloc[-1] > 0 else -1
    sharpe = d.mean() / d.std() * np.sqrt(365) if d.std() > 0 else np.nan
    return dict(cagr=cagr, sharpe=sharpe, mdd=mdd, total=eq.iloc[-1] - 1, days=len(d))


def trade_stats(tr):
    r = tr["ret"].to_numpy()
    if len(r) == 0:
        return dict(n=0)
    w, ls = r[r > 0], r[r <= 0]
    return dict(n=len(r), win=len(w) / len(r), avg=r.mean(),
                payoff=(w.mean() / -ls.mean()) if len(w) and len(ls) and ls.mean() < 0 else np.nan,
                pf=w.sum() / -ls.sum() if ls.sum() < 0 else np.inf)
