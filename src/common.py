"""공통: 데이터 로드, 청산 이벤트 탐지(OI 프록시), 비용 설정."""
import os

import numpy as np
import pandas as pd

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
DATA = os.path.join(ROOT, "data")
REPORTS = os.path.join(ROOT, "reports")

# 바이낸스 USDT-M 기본 테이커 수수료 0.05% x 2 + 슬리피지 0.02% x 2
ROUND_TRIP_COST = 0.0014

IS_END = pd.Timestamp("2024-12-31 23:59", tz="UTC")   # 인샘플: 2022-01 ~ 2024-12
OOS_START = pd.Timestamp("2025-01-01", tz="UTC")      # 아웃오브샘플: 2025-01 ~ 2026-10


def load_1m(sym):
    return pd.read_parquet(os.path.join(DATA, f"{sym}_1m.parquet"))


def load_oi(sym):
    return pd.read_parquet(os.path.join(DATA, f"{sym}_oi5m.parquet"))


def five_min_features(sym="BTCUSDT"):
    """5분 단위 가격 변화율 + OI 변화율.

    시각 T의 행 = (T-5분 ~ T) 구간. OI는 T 시점 스냅샷.
    가격은 T 직전 1분봉 종가(= T 시점 가격).
    """
    k = load_1m(sym)
    oi = load_oi(sym)
    # T 시점 가격 = open_time이 T-1분인 봉의 close
    px = k["close"].copy()
    px.index = px.index + pd.Timedelta(minutes=1)
    grid = pd.date_range(oi.index.min(), oi.index.max(), freq="5min", tz="UTC")
    f = pd.DataFrame(index=grid)
    f["px"] = px.reindex(grid)
    f["oi"] = oi["oi"].reindex(grid).where(lambda s: s > 0)  # 0으로 찍힌 오류값 제거
    f["oi_usd"] = oi["oi_usd"].reindex(grid).where(lambda s: s > 0)
    f["ret5"] = f["px"].pct_change(fill_method=None)
    f["doi5"] = f["oi"].pct_change(fill_method=None)
    # 직전 구간 15분(3개 5분봉) 누적도 같이 계산
    f["ret15"] = f["px"].pct_change(3, fill_method=None)
    f["doi15"] = f["oi"].pct_change(3, fill_method=None)
    # 변동성 정규화(z-score): 직전 7일 표준편차 기준 (현재 봉은 제외 -> 미래정보 없음)
    for c in ["ret5", "doi5", "ret15", "doi15"]:
        sd = f[c].rolling(7 * 288, min_periods=288).std().shift(1)
        f[c + "_z"] = f[c] / sd
    # 5분 거래대금 (USDT)
    qv = k["quote_volume"].copy()
    qv.index = qv.index + pd.Timedelta(minutes=1)
    f["qv5"] = qv.rolling("5min").sum().reindex(grid)
    return f


def detect_events(f, ret_thr, oi_thr, cooldown_min=60, window="5", z=True):
    """청산 이벤트 탐지 (OI 프록시).

    롱 줄청산  : 가격 급락(ret <= -ret_thr) + OI 급감(doi <= -oi_thr)
    숏 줄청산  : 가격 급등(ret >= +ret_thr) + OI 급감(doi <= -oi_thr)
    z=True 이면 임계값을 '평소 변동성의 몇 배'(z-score)로 해석한다.
    같은 방향 이벤트는 cooldown_min 안에서는 한 번만 센다(첫 신호만).
    """
    sfx = "_z" if z else ""
    r, d = f[f"ret{window}{sfx}"], f[f"doi{window}{sfx}"]
    out = []
    for side, mask in (("long_liq", (r <= -ret_thr) & (d <= -oi_thr)),
                       ("short_liq", (r >= ret_thr) & (d <= -oi_thr))):
        ts = f.index[mask.fillna(False).values]
        last = None
        for t in ts:
            if last is None or (t - last) >= pd.Timedelta(minutes=cooldown_min):
                out.append((t, side, r.loc[t], d.loc[t]))
                last = t
    ev = pd.DataFrame(out, columns=["ts", "side", "ret", "doi"]).sort_values("ts")
    return ev.reset_index(drop=True)


def split_label(ts):
    return np.where(ts <= IS_END, "IS", "OOS")
