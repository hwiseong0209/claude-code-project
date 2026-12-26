"""상태·태그 스크리너(미국 대형주, 일봉). 사진에 없는 숫자는 결과 보기 전에 정함:
역배열 = 최근 60거래일 안에 20일선 < 60일선 < 120일선인 날이 있음. 단기 정배열 = 종가 > 5일선 > 10일선 > 20일선. 거래량 급등 = 오른 날이고 거래량이 앞 20일 평균의 2배 이상.
신규 발견 = 위 셋이 처음 같이 맞은 날(앞 60거래일 안에 없었음). 발견 뒤 60거래일 추적. 급등 고점 = 발견일부터 어제까지 최고가. 태그는 고점 돌파 > 20일선 이탈 > 눌림(0~3.5%) > 추세 유지 순서로 하나."""
import sys, json, time, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X; SP = sys.argv[1]; H = {"User-Agent": "Mozilla/5.0"}
def get(u):
    for k in range(3):
        try: return json.load(U.urlopen(U.Request(u, headers=H), timeout=20))
        except Exception as e: err = e; time.sleep(1 + k)
    raise err
def universe():
    S = {}
    for s in ("most_actives", "day_gainers", "day_losers", "undervalued_large_caps", "growth_technology_stocks", "undervalued_growth_stocks", "portfolio_anchors", "most_shorted_stocks"):
        for a in (0, 250, 500):
            try: q = get(f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={s}&count=250&start={a}")["finance"]["result"][0]["quotes"]
            except Exception as e: print(s, a, repr(e)[:80]); break
            for x in q:
                if x.get("quoteType") == "EQUITY" and (x.get("marketCap") or 0) >= 1e10 and x.get("currency") == "USD": S[x["symbol"]] = (x.get("shortName", ""), x["marketCap"])
            if len(q) < 250: break
    return S
def day(s):
    try:
        j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&range=6y")["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna(); return s, d[~d.index.duplicated(keep="last")]
    except Exception: return s, None
def tag(d):
    c, h, v = d.c, d.h, d.v; m = {n: c.rolling(n).mean() for n in (5, 10, 20, 60, 120)}; rev = ((m[20] < m[60]) & (m[60] < m[120])).rolling(60).max().shift(1) == 1; ok = rev & (c > m[5]) & (m[5] > m[10]) & (m[10] > m[20]) & (c > c.shift(1)) & (v >= 2 * v.rolling(20).mean().shift(1)); C, Hh, M, O = c.values, h.values, m[20].values, ok.values; T = np.array([""] * len(d), dtype=object); P = np.full(len(d), np.nan); F = np.full(len(d), -1); f = -999; pk = 0
    for i in range(len(d)):
        if i - f > 60 and O[i]: f = i; pk = Hh[i]; T[i] = "신규 발견"
        elif 0 < i - f <= 60: g = C[i] / M[i] - 1; T[i] = "고점 돌파" if Hh[i] > pk and C[i] >= pk else "20일선 이탈" if g < 0 else "20일선 눌림" if g <= .035 else "추세 유지"
        else: continue
        P[i] = pk; F[i] = f; pk = max(pk, Hh[i])
    return d.assign(tag=T, pk=P, f=F, g=C / M - 1)
if __name__ == "__main__":
    t = time.time(); S = universe(); L = list(S); print("종목", len(L), round(time.time() - t), "초")
    with X(12) as p: D = {s: d for s, d in p.map(day, L + ["QQQ", "SPY"]) if d is not None and len(d) > 200}
    pd.to_pickle((S, D), f"{SP}/scr/us.pkl"); print("받음", len(D), round(time.time() - t), "초", D["SPY"].index[-1].date())
