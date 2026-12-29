"""12/29 사용자 규칙: "악재에도 시장이 예전만큼 반응하지 않으면 바닥" -> 뉴스 대신 공포지수(VIX)로. 사용자 "ㄱㄱ"(2번 공포지수판).
규칙(결과 보기 전에 정함):
  공포일 t = VIX 하루 변화가 그 전 250거래일 VIX 하루 변화의 90% 위.
  매수(그날 종가) = 공포일이고, 그 전 20거래일 안에 공포일이 한 번 이상 있었고(악재가 이어짐),
                   상품의 그날 수익이 그 전 공포일들 수익의 평균보다 좋고(예전만큼 안 빠짐), 상품 종가가 20일 평균 아래(빠지는 중).
  매도 = 3거래일 뒤 종가. 그 사이 종가가 산 값 -20% 이하면 그 종가에 손절. 같은 상품을 들고 있으면 새 신호 무시. 수수료 왕복 0.2%.
  상품 = SOXL, KORU, UPRO(지금 통장 상품). 기간 = 2024-01-01 ~ 2026-12-24(최근 3년).
합격 기준(모두 결과 전에 적음):
  1 보유 하루당 +1% 이상(한 번 평균 / 평균 보유 달력 일수, 세 상품 합침).
  2 거래 20번 이상(아니면 '확실하지 않음').
  3 '덜 빠짐' 조건이 값어치 있음: 신호 평균 > 그 조건만 뺀 공포일 평균, 그리고 > 아무 날 같은 수만큼 1000번의 95%.
  4 2025, 2026 각각 평균 플러스(2024는 참고).
  5 이웃 7개(VIX 85%/95%, 창 10/30일, 보유 2/5일, 20일 평균 조건 뺌) 중 6개 이상 평균 플러스.
  6 안 본 3배 18개(U20에서 KORU·UPRO 뺌): 평균 플러스, 절반 이상 플러스.
  7 (1~6 통과 때만) 지금 6개 신호 통장의 맨 뒤 순서로 넣었을 때 통장이 좋아짐.
"""
import sys, os, json, time, urllib.request as U, numpy as np, pandas as pd
SP = sys.argv[1] if len(sys.argv) > 1 else "/tmp/claude-0/s/753778486685/scratchpad"; os.makedirs(f"{SP}/fear", exist_ok=True)
MAIN = ["SOXL", "KORU", "UPRO"]; U18 = "TQQQ TECL FAS TNA LABU YINN CURE DFEN DPST EDC ERX GUSH MIDU NAIL NUGT UDOW UTSL WANT".split(); FEE = .002
A0, A1 = pd.Timestamp("2024-01-01"), pd.Timestamp("2026-12-24")
def daily(s):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&range=5y"
    for k in range(3):
        try:
            with U.urlopen(U.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=25) as f: j = json.load(f)["chart"]["result"][0]
            q = j["indicators"]["quote"][0]; adj = j["indicators"].get("adjclose", [{}])[0].get("adjclose")
            return pd.Series(adj or q["close"], pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna()
        except Exception:
            time.sleep(2)
    return None
def load():
    f = f"{SP}/fear/daily.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    D = {s: daily(s) for s in ["^VIX"] + MAIN + U18}; miss = [s for s, v in D.items() if v is None]; print("못 받은 것", len(miss), miss)
    pd.to_pickle(D, f); return D
def fear_days(v, q=.9):
    dv = v.pct_change(); th = dv.shift(1).rolling(250).quantile(q); return (dv >= th) & th.notna()
def trades(c, F, W=20, H=3, sma=True, calm=True):
    c = c.dropna(); F = F.reindex(c.index).fillna(False).values; r = c.pct_change().values; m = c.rolling(20).mean().values; x = c.values; idx = c.index; T = []; busy = -1
    fi = np.flatnonzero(F)
    for t in fi:
        if t <= busy or t + 1 >= len(x) or not (A0 <= idx[t] <= A1): continue
        prev = fi[(fi < t) & (fi >= t - W)]
        if not len(prev): continue
        if calm and not (r[t] > np.nanmean(r[prev])): continue
        if sma and not (x[t] < m[t]): continue
        j = min(t + H, len(x) - 1); k = next((i for i in range(t + 1, j + 1) if x[i] <= x[t] * .8), j)
        T.append((idx[t], idx[k], x[k] / x[t] - 1 - FEE)); busy = k
    return pd.DataFrame(T, columns=["d", "e", "r"])
def stat(X):
    if not len(X): return "0번"
    days = ((X.e - X.d).dt.days).mean(); y = {yy: f"{g.r.mean():+.1%}({len(g)})" for yy, g in X.groupby(X.d.dt.year)}
    return f"{len(X)}번 승 {(X.r > 0).mean():.0%} 한 번 {X.r.mean():+.2%} 보유 {days:.1f}일 하루당 {X.r.mean() / days:+.2%} 해마다 {y}"
if __name__ == "__main__":
    D = load(); v = D["^VIX"]; F = fear_days(v)
    print("공포일(3년)", int(F[A0:A1].sum()), "번")
    P = lambda L, **k: pd.concat([trades(D[s], fear_days(v, k.pop("q", .9)) if "q" in k else F, **k).assign(s=s) for s in L], ignore_index=True)
    X = pd.concat([trades(D[s], F).assign(s=s) for s in MAIN], ignore_index=True)
    print("신호(세 상품):", stat(X)); [print(f"   {s}:", stat(X[X.s == s])) for s in MAIN]
    Y = pd.concat([trades(D[s], F, calm=False).assign(s=s) for s in MAIN], ignore_index=True); print("'덜 빠짐' 뺀 공포일:", stat(Y))
    g = np.random.default_rng(7); M = []
    for _ in range(1000):
        rr = []
        for s in MAIN:
            c = D[s].dropna(); ok = np.flatnonzero((c.index >= A0) & (c.index <= A1))[:-4]; n = (X.s == s).sum()
            if n: t = g.choice(ok, n, replace=False); rr += list(c.values[t + 3] / c.values[t] - 1 - FEE)
        M.append(np.mean(rr))
    print(f"아무 날 같은 수: 중간 {np.median(M):+.2%} 95% {np.quantile(M, .95):+.2%} | 신호가 위인 비율 {(np.array(M) < X.r.mean()).mean():.1%}")
    nb = {"VIX 85%": dict(q=.85), "VIX 95%": dict(q=.95), "창 10일": dict(W=10), "창 30일": dict(W=30), "보유 2일": dict(H=2), "보유 5일": dict(H=5), "20일 평균 조건 뺌": dict(sma=False)}
    pos = 0
    for n, k in nb.items():
        q = k.pop("q", .9); Z = pd.concat([trades(D[s], fear_days(v, q), **k).assign(s=s) for s in MAIN], ignore_index=True); pos += Z.r.mean() > 0 if len(Z) else 0; print(f"   이웃 {n}: {stat(Z)}")
    print("이웃 플러스", pos, "/ 7")
    R = {s: trades(D[s], F) for s in U18 if D.get(s) is not None}; mu = {s: x.r.mean() for s, x in R.items() if len(x)}
    allu = pd.concat([x.assign(s=s) for s, x in R.items()], ignore_index=True)
    print("안 본 18개:", stat(allu), "| 플러스", sum(m > 0 for m in mu.values()), "/", len(mu), {s: f"{m:+.1%}" for s, m in sorted(mu.items(), key=lambda a: -a[1])})
