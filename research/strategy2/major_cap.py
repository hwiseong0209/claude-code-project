"""시가총액 자료(그때 값): 야후 분기·연간 보통주 수(신호 전날까지 나온 마지막 값, 그 뒤 액면분할은 곱해서 맞춤) x 전날 종가(분할 반영된 값). 첫 자료보다 앞선 날은 첫 주식 수를 씀(주식 수는 천천히 바뀜). ADR(TSM·BABA 등)은 보통주 수라 실제보다 크게 나오지만 어차피 큰 회사. 결과(수익)는 안 보고 자료와 신호 수만 확인하는 파일."""
import sys, json, time, urllib.request as U; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); from boll_vol2 import *; from concurrent.futures import ThreadPoolExecutor as TP
def js(u):
    for k in range(4):
        try: return json.load(U.urlopen(U.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=15))
        except Exception as e: time.sleep(1 + k)
def cap(s):
    n = int(time.time()); j = js(f"https://query1.finance.yahoo.com/ws/fundamentals-timeseries/v1/finance/timeseries/{s}?symbol={s}&type=quarterlyOrdinarySharesNumber,annualOrdinarySharesNumber&period1=1600000000&period2={n}"); c = js(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&period1=1600000000&period2={n}&events=split")
    if not j or not c: return s, None
    o = {pd.Timestamp(x["asOfDate"]): x["reportedValue"]["raw"] for r in j["timeseries"]["result"] for k, v in r.items() if k.endswith("SharesNumber") and isinstance(v, list) for x in v if x}; o = pd.Series(o, dtype=float).sort_index(); sp = [(pd.Timestamp(v["date"], unit="s").normalize(), v["numerator"] / v["denominator"]) for v in c["chart"]["result"][0].get("events", {}).get("splits", {}).values()]
    return s, (o, sp)
def shares(o, sp):
    """분할 전 숫자면 분할 비율을 곱함. 야후가 이미 고쳐 둔 경우가 있어, 곱했을 때 다음 값과 더 가까워지는 쪽을 씀(맨 끝 값부터 거꾸로)"""
    v = o.copy(); nx = None
    for t in v.index[::-1]:
        m = np.prod([q for d, q in sp if d > t]) if sp else 1.; x = v[t] * m if nx is None or abs(np.log(v[t] * m / nx)) <= abs(np.log(v[t] / nx)) else v[t]; v[t] = nx = x
    return v
def at(s, t, P, D):
    if P.get(s) is None or not len(P[s][0]): return np.nan
    v = shares(*P[s]); e = t.normalize(); q = v[v.index < e]; a = D[s].c[:e - pd.Timedelta("1D")]; return (q.iloc[-1] if len(q) else v.iloc[0]) * a.iloc[-1] if len(a) else np.nan
if __name__ == "__main__":
    D, Z, _ = full(); T = {}
    with Pool(4) as p:
        for m in (.03, .04): Y = table(Z, D, p, cap=5, m=m).drop(columns="path"); T[m] = Y.merge(pd.concat(p.map(ds, [(s, Z[s], list(q.d)) for s, q in Y.groupby("s")], chunksize=8)), on=["s", "d"])
    L = sorted({*T[.03].s, *T[.04].s}); P = dict(TP(12).map(cap, L)); bad = [s for s, v in P.items() if v is None or not len(v[0])]; print("종목", len(L), "시총 없음", len(bad), bad[:20]); print({s: f"{shares(*P[s]).iloc[-1] * D[s].c.iloc[-1] / 1e9:,.0f}B(첫 {shares(*P[s]).iloc[0] / 1e6:,.0f}M→{shares(*P[s]).iloc[-1] / 1e6:,.0f}M)" for s in ("NVDA", "TWST", "SOFI", "BE", "TSM", "AVGO", "SMCI", "PLTR", "TSLA", "MSTR", "LRCX") if s in P and s not in bad})
    for m in T: T[m]["cap"] = [at(s, t, P, D) for s, t in zip(T[m].s, T[m].d)]
    pd.to_pickle((T, P), f"{SP}/bb/cap.pkl")
    for m in T:
        x = T[m]; print(f"움직임 {m:.0%}: 신호 {len(x)} 시총 모름 {int(x.cap.isna().sum())} |", " ".join(f"{b}B↑ {int((x.cap >= b * 1e9).sum())}(추린 {int(((x.cap >= b * 1e9) & (x.v5 >= .59)).sum())})" for b in (10, 20, 50, 100, 200)))
    x = T[.04]; print("500억 달러 이상 종목", sorted(x[x.cap >= 5e10].s.unique()))
