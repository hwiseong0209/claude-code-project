"""단순 250일선: 지수 종가가 250일 평균 위면 다음 날 보유, 아래면 현금. 1배와 3배(지수 하루 수익×3 - 비용 연 0.95% - 빌린 돈 2배×단기금리). 갈아탈 때 0.1%. 나스닥으로 고른 적 없는 다른 나라 지수까지. 신호는 종가, 매매는 다음 날 종가(하루 늦게)로 보수적."""
import json, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X
def day(s):
    for k in range(3):
        try: j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&period1=0&period2=1798300000", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; break
        except Exception as e: err = e
    else: return s, None
    a = j["indicators"].get("adjclose", [{}])[0].get("adjclose") or j["indicators"]["quote"][0]["close"]; d = pd.Series(a, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna(); return s, d[~d.index.duplicated(keep="last")]
N = {"QQQ": "나스닥100(QQQ)", "SPY": "S&P500(SPY)", "SOXX": "반도체(SOXX)", "^GDAXI": "독일", "^FTSE": "영국", "^FCHI": "프랑스", "^N225": "일본", "^HSI": "홍콩", "^KS11": "한국", "^TWII": "대만", "^BSESN": "인도", "^AXJO": "호주", "^GSPTSE": "캐나다", "^BVSP": "브라질", "000001.SS": "중국", "^STOXX50E": "유럽", "^SSMI": "스위스", "TQQQ": "TQQQ", "^IRX": "금리"}
with X(8) as p: D = dict(p.map(day, N))
ir = D["^IRX"] / 100
def run(s, lev, ma=250, a=None, b=None, trend=True):
    r = s.pct_change().fillna(0); rf = ir.reindex(s.index).ffill().fillna(.02); q = r * lev - ((.0095 + (lev - 1) * rf) / 252 if lev > 1 else 0); on = (s > s.rolling(ma).mean()).shift(2).fillna(False).astype(bool) if trend else pd.Series(True, s.index); e = q * on + (~on) * rf / 252 - on.astype(int).diff().abs().fillna(0) * .001; e = e[a:b]; c = (1 + e).cumprod(); y = (c.index[-1] - c.index[0]).days / 365.25; return c.iloc[-1] - 1, c.iloc[-1] ** (1 / y) - 1, (c / c.cummax() - 1).min(), int(on[a:b].astype(int).diff().abs().sum() / 2)
f = lambda x: f"{x[0]:+,.0%} 연 {x[1]:+.1%} 낙폭 {x[2]:.0%} 매매 {x[3]}번"
for a, b in (("2000-03-10", None), ("2010-03-01", None), ("2016-12-25", None), ("2021-12-25", None), ("2024-02-01", None)): print(a[:7], "~\n   보유 1배", f(run(D["QQQ"], 1, a=a, trend=False)), "\n   250일선 1배", f(run(D["QQQ"], 1, a=a)), "\n   250일선 3배", f(run(D["QQQ"], 3, a=a)), "\n   보유 3배", f(run(D["QQQ"], 3, a=a, trend=False)))
print("선 길이별 연수익(3배, 2000~)", {m: f"{(x := run(D['QQQ'], 3, m, '2000-03-10'))[1]:+.1%}/{x[2]:.0%}" for m in (100, 150, 200, 225, 250, 275, 300)}); g = 0; h = 0; n = 0
for k, nm in N.items():
    if k in ("QQQ", "TQQQ", "^IRX") or D[k] is None: continue
    a = max(D[k].index[260], pd.Timestamp("2000-01-01")); x, y, z = run(D[k], 1, a=a, trend=False), run(D[k], 1, a=a), run(D[k], 3, a=a); n += 1; g += y[2] > x[2]; h += y[1] / -y[2] > x[1] / -x[2]; print(f"  {nm:12s} {str(a)[:4]}~ 보유 연 {x[1]:+.1%} 낙폭 {x[2]:.0%} | 250일선 1배 연 {y[1]:+.1%} 낙폭 {y[2]:.0%} | 3배 연 {z[1]:+.1%} 낙폭 {z[2]:.0%}")
print("안 본 시장", n, "낙폭 줄어든 곳", g, "낙폭 대비 수익 나은 곳", h); q = D["QQQ"]; print("지금", q.index[-1].date(), round(q.iloc[-1], 2), "250일선", round(q.rolling(250).mean().iloc[-1], 2), f"{q.iloc[-1] / q.rolling(250).mean().iloc[-1] - 1:+.1%}")
