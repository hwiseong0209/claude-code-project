"""QLD(나스닥 2배) + 200일선 필터 검증, 2000.01 ~ 2026.11.
나스닥(QQQ) 종가 > 200일 평균 -> 다음날부터 QLD 보유 / 아래 -> 현금(단기국채 금리)
2006.06 이전은 합성 2배(QQQ x2 - 레버리지 이자 - 운용보수 0.95%), 이후는 실제 QLD. 전환 비용 0.05%.
"""
import os, sys
import numpy as np, pandas as pd
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS

ld = lambda t: pd.read_parquet(os.path.join(DATA, f"yahoo_{t}_1d.parquet"))["adj"]
qqq, qld, tqqq = ld("QQQ"), ld("QLD"), ld("TQQQ")
irx = pd.read_parquet(os.path.join(DATA, "yahoo_IRX_1d.parquet"))["close"]
idx = qqq.index
rq = qqq.pct_change()
cash = (irx.reindex(idx).ffill() / 100 / 252).fillna(0)
syn2 = 2 * rq - cash - 0.0095 / 252
syn3 = 3 * rq - 2 * cash - 0.0095 / 252
r2 = qld.reindex(idx).pct_change().where(idx > qld.index[0], syn2)
r3 = tqqq.reindex(idx).pct_change().where(idx > tqqq.index[0], syn3)
chk = pd.concat([syn2, qld.reindex(idx).pct_change()], axis=1).dropna()
print(f"합성 2배 검증(2006~): 상관 {chk.corr().iloc[0,1]:.4f}, 연환산 차이 {(chk.iloc[:,0].mean()-chk.iloc[:,1].mean())*252*100:+.2f}%p")
sma = qqq.rolling(200).mean()

def signal(kind):
    if kind == "200일선":
        return (qqq > sma).astype(float)
    if kind == "200일선 ±2% 띠":
        s, cur = [], 0.0
        for p, m in zip(qqq, sma):
            if np.isnan(m): s.append(0.0); continue
            if cur == 0 and p > m * 1.02: cur = 1.0
            elif cur == 1 and p < m * 0.98: cur = 0.0
            s.append(cur)
        return pd.Series(s, index=idx)
    if kind == "월말에만 확인":
        me = (qqq > sma).astype(float).resample("ME").last()
        return me.reindex(idx, method="ffill").shift(0).fillna(0)

def run(r_lev, sig):
    pos = sig.shift(1).fillna(0)
    sw = pos.diff().abs().fillna(0)
    return pos * r_lev + (1 - pos) * cash - sw * 0.0005, int(sw.sum())

START = "2000-01-03"
def stats(r, name, sw=None):
    r = r[r.index >= START].fillna(0)
    eq = (1 + r).cumprod(); yrs = len(r) / 252
    yr = (1 + r).groupby(r.index.year).prod() - 1
    seg = lambda a, b: ((1 + r[a:b]).prod() - 1) * 100
    return dict(전략=name, 연수익=round((eq.iloc[-1] ** (1 / yrs) - 1) * 100, 1), 최대낙폭=round((eq / eq.cummax() - 1).min() * 100),
                최악의해=round(yr.min() * 100), 손실연도=f"{(yr < 0).sum()}/{len(yr)}",
                **{"2000~02": round(seg("2000", "2002")), "2008": round(seg("2008", "2008")), "2020.2~3": round(seg("2020-02-19", "2020-03-23")),
                   "2022": round(seg("2022", "2022")), "2023~26": round(seg("2023", "2026"))},
                전환횟수=sw if sw is not None else "", 최종=f"x{eq.iloc[-1]:.1f}")

rows = [stats(rq, "QQQ 그냥 보유"), stats(r2, "QLD 그냥 보유"), stats(r3, "TQQQ 그냥 보유")]
for k in ["200일선", "200일선 ±2% 띠", "월말에만 확인"]:
    s = signal(k)
    r, sw = run(r2, s); rows.append(stats(r, f"QLD + {k}", sw // 1))
    r, sw = run(r3, s); rows.append(stats(r, f"TQQQ + {k}", sw))
res = pd.DataFrame(rows)
res.to_csv(os.path.join(REPORTS, "qld_trend.csv"), index=False)
pd.set_option("display.width", 250)
print(res.to_string(index=False))
