"""속슬 이전·안 본 기간 시험 (12/25, 결과 보기 전에 정함). 분봉이 없어 일봉(시가·종가를 이어 붙인 값)으로 240분 RSI를 흉내 냄.
흉내 방법(n)은 '수익'이 아니라 2024~26 속슬의 진짜 240분 RSI와 가장 가까운 것(RMSE)으로 고름. 매수·매도·추매·손절 숫자는 그대로(30/26/40/-20, B는 -5% 2차).
체결: 신호는 그날 종가. 다음 날부터 시가→저가 순서로 2차·손절 확인(같은 날이면 2차 먼저 사고 손절 = 불리한 쪽). 매도는 종가 RSI>=40+수익.
통과 기준: 안 본 기간 전체 평균이 플러스이고, 아무 날에나 산 것(같은 매도·손절)보다 나을 것. B가 A보다 과반 종목에서 나을 것."""
import sys, os, json, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from both import bars, rsi, FEE
def y(t):
    for k in range(3):
        try: r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=700000000&period2=1798761600&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]; break
        except Exception as e: r = None; err = e
    if r is None: print(t, repr(err)[:80]); return t, None
    q = r["indicators"]["quote"][0]; d = pd.DataFrame({k: q[v] for k, v in zip("ohlc", ("open", "high", "low", "close"))}, pd.to_datetime(r["timestamp"], unit="s").normalize()); a = r["indicators"].get("adjclose", [{}])[0].get("adjclose"); f = (pd.Series(a, d.index) / d.c) if a else 1.; d = d.mul(f, axis=0).dropna(); d = d[(d > 0).all(axis=1)]; d["h"] = d.max(axis=1); d["l"] = d.min(axis=1); return t, d[~d.index.duplicated()]
def lev(d, k=3, cost=.00012):
    pc = d.c.shift(1); x = {a: 1 + k * (d[a] / pc - 1) - cost for a in "ohlc"}; C = x["c"].fillna(1).clip(lower=.01).cumprod(); P = C.shift(1).fillna(1); o = pd.DataFrame({a: P * x[a].clip(lower=.01) for a in "ohl"}); o["c"] = C; return o.iloc[1:]
def prox(d, n): v = np.column_stack([d.o.values, d.c.values]).ravel(); return rsi(v, n)[0][1::2]
def run(d, r, early, at=None):
    O, H, L, C = (d[k].values for k in "ohlc"); n = len(C); T = []; i = 30; armed = True; I = at if at is not None else None; idx = 0
    while i < n - 1:
        if I is not None:
            if idx >= len(I): break
            i = I[idx]; idx += 1
        else:
            if r[i] > 30: armed = True
            if not (armed and r[i] <= 30): i += 1; continue
        p0 = C[i]; P = [p0]; x = C[-1]; why = "보유"; j = i; st, ad = p0 * .8, p0 * .95
        while j + 1 < n:
            j += 1
            if early and len(P) == 1 and L[j] <= ad: P.append(min(O[j], ad)) if O[j] > st else None
            if O[j] <= st: x = O[j]; why = "손절"; break
            if L[j] <= st: x = st; why = "손절"; break
            if r[j] >= 40 and C[j] / (len(P) / sum(1 / q for q in P)) - 1 - FEE > 0: x = C[j]; why = "매도"; break
            if j == i + 1 and len(P) == 1 and C[j] < O[j] and r[j] <= 26 and r[j] < r[i] and C[j] < p0: P.append(C[j])
        T.append((d.index[i], d.index[j], sum(.5 * (x / q - 1 - FEE) for q in P), len(P), why)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d e r n why".split())
f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%} 질때 {v[v <= 0].mean() if (v <= 0).any() else 0:+.1%} 전액 {np.prod(1 + v) - 1:+,.0%}" if len(v) else "0번"
if __name__ == "__main__":
    with ThreadPoolExecutor(6) as e: D = dict(e.map(y, ["SOXL", "FAS", "TNA", "ERX", "SPXL", "TECL", "EDC", "TQQQ", "FAZ", "TZA", "^SOX".replace("^", "%5E"), "%5EIXIC", "%5ENDX"]))
    pd.to_pickle(D, f"{SP}/x/daily3x.pkl"); S = D["SOXL"]; b = bars(pd.read_pickle(f"{SP}/x/J.pkl"), 4); b["r"] = rsi(b.c.values)[0]; q = b[(b.index.hour == 12) & b.trd].iloc[10:]; q.index = q.index.normalize(); best = None
    for n in range(3, 16): p = pd.Series(prox(S, n), S.index).reindex(q.index); e = ((p - q.r) ** 2).mean() ** .5; best = min(best or (9e9, 0), (e, n)); print(n, f"오차 {e:.1f} 상관 {p.corr(q.r):.2f} 30이하 진짜 {(q.r <= 30).sum()} 흉내 {(p <= 30).sum()} 겹침 {((q.r <= 30) & (p <= 30)).sum()}", end=" | ")
    N = best[1]; print("\n고른 n", N); pd.to_pickle(N, f"{SP}/x/n.pkl"); X = {k.replace("%5E", "^"): v for k, v in D.items() if v is not None and k[0] != "%"}; X["반도체지수 3배(가상)"] = lev(D["%5ESOX"]); X["나스닥100 3배(가상)"] = lev(D["%5ENDX"])
    rng = np.random.default_rng(5); print({k: str(v.index[0].date()) for k, v in X.items()})
    def show(nm, d, a, z):
        r = prox(d, N); m = (d.index >= a) & (d.index < z); A, B = (run(d, r, e) for e in (False, True)); A, B = A[(A.d >= a) & (A.d < z)], B[(B.d >= a) & (B.d < z)]; w = np.where(m)[0]; w = w[(w > 30) & (w < len(d) - 40)]
        if len(w) < 50: return
        g = run(d, r, False, sorted(rng.choice(w, min(400, len(w)), replace=False))); h = d.c[m]; print(f"[{nm}] {a[:7]}~{z[:7]} 보유 {h.iloc[-1] / h.iloc[0] - 1:+,.0%} 낙폭 {(h / h.cummax() - 1).min():.0%} 하루 {h.pct_change().abs().median():.1%}\n    A {f(A.r)} | B {f(B.r)} | 아무 날 {g.r.mean():+.2%} 승 {(g.r > 0).mean():.0%}"); return A, B
    print("== 흉내가 맞나: 속슬 최근 2년(진짜 A +4.1%, B +5.8%)"); show("SOXL", S, "2024-12-24", "2026-12-25")
    print("== 속슬 나오기 전 진짜 3배"); [show(k, X[k], "2008-11-01", "2010-03-11") for k in ("FAS", "TNA", "ERX", "SPXL", "TECL", "EDC", "FAZ", "TZA")]
    print("== 속슬 안 본 기간"); [show("SOXL", S, a, z) for a, z in (("2010-03-11", "2024-01-30"), ("2010-03-11", "2015-01-01"), ("2015-01-01", "2020-01-01"), ("2020-01-01", "2024-01-30"))]
    print("== 가상 3배, 속슬 전"); [show(k, X[k], a, z) for k in ("반도체지수 3배(가상)", "나스닥100 3배(가상)") for a, z in (("1994-05-01", "2010-03-11"), ("2000-01-01", "2003-01-01"))]
