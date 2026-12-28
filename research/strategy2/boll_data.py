"""볼린저 평균회귀 시험용 자료(12/28). 미국 상장 종목 전체 목록(GitHub rreichel3/US-Stock-Symbols)의 일봉을 야후에서 받아, 어느 날이든 '그날까지 20일 평균 거래대금 3억 달러 이상'이었던 적이 있는 것만 남김. 상장폐지된 종목은 야후에 없음(한계, 24개 날짜로 확인하니 규칙에 걸릴 만한 것은 거의 없음. 12/28 다시 확인: 2025~26년에 사라진 거래대금 큰 종목 94개 중 많이 움직인 17개의 일봉을 받아 보니 조건(거래대금 3억·움직임 4%·5달러)에 걸린 날이 있는 것은 BITF 5일뿐이고, 그때 4시간봉 이탈 깊이는 최대 0.9로 2.5에 못 미쳐 빠진 신호 0번. 2024년은 확인 못 함). 이름 거르기 'Unit'이 Unity·United까지 뺀 잘못이 있어 boll_fill.py에서 채움."""
import sys, os, json, time, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X; SP = sys.argv[1]; k, n = int(sys.argv[2]), int(sys.argv[3]); H = {"User-Agent": "Mozilla/5.0"}
def syms():
    L = []
    for e in ("nasdaq", "nyse", "amex"):
        p = f"{SP}/bb/sym/{e}.json"
        if not os.path.exists(p): open(p, "wb").write(U.urlopen(U.Request(f"https://raw.githubusercontent.com/rreichel3/US-Stock-Symbols/main/{e}/{e}_full_tickers.json", headers=H), timeout=30).read())
        L += [(x["symbol"].strip().replace("/", "-"), float(x.get("marketCap") or 0), x.get("name", "")) for x in json.load(open(p))]
    bad = ("Warrant", "Unit", "Right", "Preferred", "Depositary Shares each", "Notes", "Acquisition Corp"); return sorted({s for s, m, nm in L if m >= 3e7 and "^" not in s and not any(b in nm for b in bad)})
def day(s):
    for i in range(3):
        try:
            j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&period1=1262304000&period2={int(time.time())}&events=split", headers=H), timeout=20))["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({a[0]: q[a] for a in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna(); d = d[~d.index.duplicated(keep="last")]
            return s, d if len(d) > 60 and ((d.c * d.v).rolling(20).mean() >= 3e8).any() else None
        except U.HTTPError as e:
            if e.code == 404: return s, None
            time.sleep(3 * (i + 1))
        except Exception: time.sleep(1 + i)
    return s, "실패"
if __name__ == "__main__":
    L = syms(); M = L[k::n]; t = time.time(); print("전체", len(L), "이번", len(M), flush=True)
    with X(6) as p: R = list(p.map(day, M))
    D = {s: d for s, d in R if isinstance(d, pd.DataFrame)}; pd.to_pickle(D, f"{SP}/bb/d/{k}.pkl"); print(k, "남김", len(D), "실패", sum(isinstance(d, str) for _, d in R), round(time.time() - t), "초")
