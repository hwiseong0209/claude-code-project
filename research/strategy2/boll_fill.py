"""볼린저 시험에서 빠졌던 종목 채우기(12/28). 빠진 까닭 둘: (1) 야후가 상장 3년 안 된 종목에 range=730d 60분봉을 안 줌(NBIS·ALAB·RDDT·TEM 등) -> 기간을 직접 적어 받음. (2) 이름 거르기 'Unit'이 Unity·United까지 뺌 -> 일봉부터 다시 받음.
결과 보기 전 정함: 규칙(2.5표준편차, 움직임 4%, 3억 달러, 손절 -20%, 5일)은 그대로. 새로 채운 종목은 규칙을 고를 때 안 본 것이므로 따로 봄. 합격 = 새 종목 한 번 평균이 +1% 이상이고, 모두 합친 평균도 +1.5% 이상.
결과: 합격. 41종목 채움, 새 종목 32번 +2.04%(원래 532번 +2.14%), 합쳐서 564번 +2.13%, 보유 4.0일. 다만 석 달마다 보면 2026 3분기 -0.2%."""
from boll_acct import *; import json, time, urllib.request as U; from concurrent.futures import ThreadPoolExecutor as TX
H = {"User-Agent": "Mozilla/5.0"}
def dl2(a):
    s, first = a; now = int(time.time()); p1 = max(int(pd.Timestamp(first).timestamp()), now - 728 * 86400); err = ""
    for i in range(3):
        try:
            r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?period1={p1}&period2={now}&interval=60m&includePrePost=true", headers=H), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
            d = pd.DataFrame({x[0]: q[x] for x in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)).dropna(); d = d[~d.index.duplicated()].sort_index()
            m = d.c.rolling(5, center=True, min_periods=3).median(); d = d[(d.c / m - 1).abs() < .15]; d["l"] = np.maximum(d.l, np.minimum(d.o, d.c) * .95); d["h"] = np.minimum(d.h, np.maximum(d.o, d.c) * 1.05); return s, d, ""
        except Exception as e: err = repr(e)[:80]; time.sleep(1.5 * (i + 1))
    return s, None, err
def day(s):
    for i in range(3):
        try:
            j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&period1=1262304000&period2={int(time.time())}&events=split", headers=H), timeout=20))["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({a[0]: q[a] for a in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna(); return s, d[~d.index.duplicated()]
        except Exception: time.sleep(1.5 * (i + 1))
    return s, None
def fits(d): I = ind(d); return int(((I["dv"] >= 3e8) & (I["mv"] >= .04) & (d.index >= "2024-01-25")).sum()) if len(d) > 250 else 0
if __name__ == "__main__":
    D = load(); Z = pd.read_pickle(f"{SP}/bb/h1.pkl"); N = {x["symbol"].strip().replace("/", "-"): x.get("name", "") for e in ("nasdaq", "nyse", "amex") for x in json.load(open(f"{SP}/bb/sym/{e}.json"))}
    W = [s for s, n in N.items() if s not in D and "^" not in s and any(b in n for b in ("Unit", "Right", "Notes")) and any(b in n for b in ("United", "Unity", "Unitil", "Uniti", "Unitree", "Rights"))]; t = time.time()
    with TX(6) as p: D2 = {s: d for s, d in p.map(day, W) if d is not None and len(d) > 60}
    D2 = {s: d for s, d in D2.items() if fits(d)}; print("이름 때문에 빠졌던 것", len(W), "그중 조건에 든 적 있음", {s: fits(d) for s, d in D2.items()}); M = {**{s: d for s, d in D.items() if s not in Z and fits(d)}, **D2}
    with TX(6) as p: R = list(p.map(dl2, [(s, d.index[0]) for s, d in M.items()]))
    F = {s: z for s, z, e in R if z is not None and len(z) > 300}; print("채울 종목", len(M), "받음", len(F), "못 받음", [(s, e, None if z is None else len(z)) for s, z, e in R if s not in F], round(time.time() - t), "초"); pd.to_pickle((F, D2), f"{SP}/bb/fill.pkl")
