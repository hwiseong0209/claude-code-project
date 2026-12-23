"""QLD/TQQQ 트레이딩 방식 비교 (2000.01~2026.11, 2006/2010 이전은 합성 레버리지). 매매 비용 0.1%/회."""
import os, sys, io, contextlib
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import qld_trend as Q
from common import REPORTS
FEE = 0.001
qqq, rq, cash, r2, r3, sma200 = Q.qqq, Q.rq, Q.cash, Q.r2, Q.r3, Q.sma
idx = qqq.index

def rsi(c, n=2):
    d = c.diff(); up = d.clip(lower=0).ewm(alpha=1/n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1/n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)

def apply(pos, r_lev):
    pos = pos.shift(1).fillna(0)                      # 오늘 종가로 정한 포지션 -> 내일부터
    sw = pos.diff().abs().fillna(pos.abs())
    return pos * r_lev + (1 - pos.clip(upper=1)) * cash - sw * FEE, pos

def vol_target(target, cap=3.0, use_filter=False):
    vol = rq.rolling(20).std() * np.sqrt(252)
    L = (target / vol).clip(upper=cap).fillna(0)
    if use_filter:
        L = L * (qqq > sma200).astype(float)
    L = L.round(1)                                    # 0.1배 단위로만 조정(잦은 미세 매매 방지)
    pos = L.shift(1).fillna(0)
    r = pos * rq - (pos - 1).clip(lower=0) * cash - pos * 0.0095 / 252 + (1 - pos).clip(lower=0) * cash
    sw = pos.diff().abs().fillna(0)
    return r - sw * FEE, pos

def dip_buy(r_lev, k=10):
    r2_ = rsi(qqq, 2); ma5 = qqq.rolling(5).mean()
    s, cur = [], 0.0
    for p, m200, rr, m5 in zip(qqq, sma200, r2_, ma5):
        if np.isnan(m200): s.append(0.0); continue
        if cur == 0 and p > m200 and rr < k: cur = 1.0
        elif cur == 1 and p > m5: cur = 0.0
        s.append(cur)
    pos = pd.Series(s, index=idx)
    r, p_ = apply(pos, r_lev)
    # 거래별 승률
    trades, inpos, acc = [], False, 0.0
    for rr_, pp in zip(r, p_):
        if pp > 0: acc = (1 + acc) * (1 + rr_) - 1; inpos = True
        elif inpos: trades.append(acc); acc, inpos = 0.0, False
    return r, pos, np.array(trades)

def stat(r, name, start, trades=None, pos=None):
    r = r[r.index >= start].fillna(0); eq = (1 + r).cumprod(); yrs = len(r) / 252
    yr = (1 + r).groupby(r.index.year).prod() - 1
    out = dict(시작=start[:4], 전략=name, 연수익=round((eq.iloc[-1] ** (1/yrs) - 1) * 100, 1),
               최대낙폭=round((eq / eq.cummax() - 1).min() * 100), 최악의해=round(yr.min() * 100), 손실연도=f"{(yr<0).sum()}/{len(yr)}")
    if trades is not None and len(trades):
        out.update(거래수=len(trades), 승률=f"{(trades>0).mean()*100:.0f}%", 시장참여=f"{(pos[pos.index>=start]>0).mean()*100:.0f}%")
    return out

rows = []
filt = Q.signal("월말에만 확인")
for start in ["2000-01-03", "2010-01-04"]:
    rows.append(stat(r2, "QLD 그냥 보유", start)); rows.append(stat(r3, "TQQQ 그냥 보유", start))
    rows.append(stat(Q.run(r2, filt)[0], "QLD + 200일선(월말)", start))
    for tv in (0.25, 0.35):
        r, p = vol_target(tv); rows.append(stat(r, f"변동성맞춤 {int(tv*100)}% (최대3배)", start))
        r, p = vol_target(tv, use_filter=True); rows.append(stat(r, f"변동성맞춤 {int(tv*100)}% + 200일선", start))
    r, pos, tr = dip_buy(r3); rows.append(stat(r, "눌림목 TQQQ (RSI2<10)", start, tr[-len(tr):] if start=="2000-01-03" else tr, pos))
    r, pos, tr = dip_buy(r2); rows.append(stat(r, "눌림목 QLD (RSI2<10)", start, tr, pos))
res = pd.DataFrame(rows).fillna("")
res.to_csv(os.path.join(REPORTS, "qld_trading.csv"), index=False)
pd.set_option("display.width", 250)
print(res.to_string(index=False))
