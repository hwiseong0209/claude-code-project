"""paper_bot 재생 테스트: 과거 데이터를 하루씩 넣어 봇을 돌리고, 같은 기간 백테스트 계산과 비교."""
import datetime as dt
import glob
import os
import sys
import tempfile

import numpy as np
import pandas as pd

ROOT = "/home/user/quant"
sys.path.insert(0, os.path.join(ROOT, "paperbot"))
sys.path.insert(0, os.path.join(ROOT, "src"))
import paper_bot as PB  # noqa: E402
import trend_long as TL  # noqa: E402

spot = TL.load()
SP = {s: g.set_index(g.ts.dt.date)[["open", "high", "low", "close"]] for s, g in spot.groupby("sym")}
FUND = {}
for s in PB.UNIVERSE:
    fs = sorted(glob.glob(f"{ROOT}/data/raw/funding_all/{s}USDT-fundingRate-*.zip"))
    if fs:
        d = pd.concat(TL.read_zip(f, ["calc_time", "funding_interval_hours", "last_funding_rate"]) for f in fs)
        d["ts"] = pd.to_datetime(d.calc_time.astype("int64"), unit="ms", utc=True)
        FUND[s] = d.groupby(d.ts.dt.date).last_funding_rate.sum()


class ArchiveSource:
    """현물 일봉을 선물 가격 대용으로, 실제 펀딩비 사용. 펀딩비 기록이 있는 날 = 선물 거래 가능."""
    def __init__(self):
        self.day = None

    def tradable(self):
        return [s for s in PB.UNIVERSE if s in SP and s in FUND and self.day in FUND[s].index]

    def fut_daily(self, sym, upto):
        self.day = upto
        d = SP[sym]
        return d[(d.index <= upto)].iloc[-400:]

    def spot_open(self, sym, day):
        return float(SP[sym].open.get(day, np.nan))

    def funding_sum(self, sym, d0, d1):
        f = FUND.get(sym)
        return float(f.get(d0, 0.0)) if f is not None else 0.0


tmp = tempfile.mkdtemp()
PB.STATE, PB.LOG = os.path.join(tmp, "state.json"), os.path.join(tmp, "log.csv")
src = ArchiveSource()
start, end = dt.date(2025, 1, 1), dt.date(2025, 6, 30)
src.day = start
PB.run(src, today=start, quiet=True)
d = start
while d < end:
    d += dt.timedelta(days=1)
    src.day = d
    st, rec = PB.run(src, today=d, quiet=True)
log = pd.read_csv(PB.LOG)
print("재생 일수:", len(log), "| 마지막 기록:", log.iloc[-1][["date", "A", "B", "C", "gross"]].to_dict())
print(PB.report(st, rec))

# ---- 같은 기간 기준 계산 (백테스트 방식으로 직접)
syms = [s for s in PB.UNIVERSE if s in SP]
idx = pd.Index(sorted(set().union(*[SP[s].index for s in syms])))
H = pd.DataFrame({s: SP[s].high for s in syms}).reindex(idx)
L = pd.DataFrame({s: SP[s].low for s in syms}).reindex(idx)
C = pd.DataFrame({s: SP[s].close for s in syms}).reindex(idx)
O = pd.DataFrame({s: SP[s].open for s in syms}).reindex(idx)
perp = pd.DataFrame({s: pd.Series(True, index=FUND[s].index) for s in syms if s in FUND}).reindex(idx).fillna(False).reindex(columns=syms, fill_value=False)
F = pd.DataFrame({s: FUND[s] for s in syms if s in FUND}).reindex(idx).reindex(columns=syms).fillna(0)
ws = []
for N in PB.LOOKBACKS:
    W, _ = PB.turtle_paths(H, L, C, N, PB.RISK)
    ws.append(W)
Wb = sum(ws) / len(ws)
capv = pd.Series({s: (10 if s in PB.CAP10 else 5) for s in syms})
Wb = Wb.clip(-capv, capv, axis=1).where(perp.shift(-1, fill_value=False), 0)
g = Wb.abs().sum(axis=1)
Wb = Wb.mul(np.minimum(1, PB.GROSS / g.replace(0, np.nan)).fillna(1), axis=0)
r = O.shift(-2) / O.shift(-1) - 1
fund = F.shift(-1)
ret = (Wb * (r - fund)).sum(axis=1) - Wb.diff().abs().sum(axis=1) * PB.COST
ret = ret.shift(2)
seg = ret[(ret.index > start) & (ret.index <= end)]
ref = (1 + seg).prod() - 1
bot = log.B.iloc[-1] / PB.START_KRW - 1
print(f"\n터틀 혼합 누적수익 2025-01-01~06-30 | 봇: {bot*100:+.2f}% | 백테스트식 계산: {ref*100:+.2f}% | 차이 {abs(bot-ref)*100:.2f}%p")
