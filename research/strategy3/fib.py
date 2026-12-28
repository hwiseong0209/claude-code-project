"""섹터 대장주 피보나치 되돌림(12/28 사용자: "rsi말고 다른전략 섹터 대장급 주식중 되돌림이나 이런거 파보나치"). RSI 안 씀. 일봉, 비용 0.2%, 2024-01~2026-12-24.
[종목] 섹터(US-Stock-Symbols의 sector, 나스닥 분류)마다 분기 첫날 기준 시가총액 1·2위. 그때 시가총액 = 지금 시가총액 x 그때 종가 / 지금 종가(주식 수 변화는 무시). 자료 fib_dl.py. 그 분기에 난 신호만.
[자리] 오늘까지 60거래일 안의 최고가 H, 그보다 앞선 최저가 L, H/L-1 ≥ 20%(큰 상승). 61.8% 되돌림 가격 F = H - 0.618(H-L). 오늘 종가가 F 위이고 H 뒤로 78.6% 선(S)을 안 깼으면 내일 F에 지정가 매수(시가가 F 아래면 시가). 한 번 오른 파동(L, H)마다 한 번만.
[매도] 목표 38.2% 선 T(지정가, 시가가 위면 시가), 손절 78.6% 선 S(시가가 아래면 시가), 같은 날 둘 다 닿으면 손절로 봄, 산 날은 손절만 봄. 5거래일째 종가에 매도(사용자: 5일 안 넘게).
[합격, 결과 보기 전, 모두] (1) 50번 이상, 한 번 +1.0% 이상, 거래 t 2.5 이상 (2) 2024·2025·2026 모두 플러스 (3) 같은 종목 아무 날에 같은 목표·손절 %로 산 가짜 300번보다 나을 확률 97.5% 이상 (4) 이웃 5개(기간 40·90일, 되돌림 50%, 상승 15·25%) 중 4개 이상 플러스 (5) 속슬 전략 1과 겹침 50% 이하(2년 구간). 보유 하루당 수익도 적음(사용자 기준 1%).
KORU: 전략 1 규칙(자기 4시간봉 RSI)을 KORU에 쓸 때 속슬과 겹치는 정도도 같이 셈(사용자: "코루로 가야되나").
결과: 피보나치 불합격. 71번 승 51% 평균 -0.00%, 하루당 0%, 가짜 300번과 같음(좋은 비율 52%). 이웃은 +0.5~+0.7%지만 t 1.4 이하, 상승 15%는 -0.18%. 나스닥 섹터 분류라 V가 소비재, TM이 산업재, CCZ(컴캐스트 채권)가 통신으로 들어감. KORU는 koru.py로."""
import sys, json, urllib.request as U; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy2", "/home/user/claude-code-project/research/rsi/validate"]; from panic import *; from major_cap import at
def sectors():
    R = []
    for x in ("nasdaq", "nyse", "amex"): R += [(q["symbol"].strip().replace("/", "-"), q.get("sector") or "", float(q["marketCap"] or 0)) for q in json.load(U.urlopen(f"https://raw.githubusercontent.com/rreichel3/US-Stock-Symbols/main/{x}/{x}_full_tickers.json", timeout=25))]
    return pd.DataFrame(R, columns="s sec cap".split()).drop_duplicates("s")
def fib(d, N=60, lv=.618, up=.2, start="2024-01-01", ok=None):
    o, h, l, c = (d[k].values for k in "ohlc"); ix = d.index; R = []; used = set()
    for t in range(N, len(c) - 1):
        if ix[t] < pd.Timestamp(start) or (ok is not None and not ok(ix[t])): continue
        w = slice(t - N + 1, t + 1); hi = t - N + 1 + int(np.argmax(h[w])); H = h[hi]
        if hi <= t - N + 1: continue
        li = t - N + 1 + int(np.argmin(l[t - N + 1:hi])); L = l[li]
        if H / L - 1 < up or (li, hi) in used: continue
        F, S, T = H - lv * (H - L), H - .786 * (H - L), H - .382 * (H - L)
        if not (c[t] > F and l[hi:t + 1].min() > S): continue
        e = t + 1
        if l[e] > F: continue
        used.add((li, hi)); p = min(o[e], F); x, w_, k = None, "5일", e
        if l[e] <= S: x, w_ = min(o[e], S) if o[e] > S else o[e], "손절"
        for k in range(e + 1, min(e + 5, len(c))):
            if x is not None: break
            if l[k] <= S: x, w_ = min(o[k], S), "손절"; break
            if h[k] >= T: x, w_ = max(o[k], T), "목표"; break
        if x is None: k = min(e + 4, len(c) - 1); x = c[k]
        R.append((ix[e], ix[k], p, x / p - 1 - FEE, w_, T / p - 1, S / p - 1))
    return pd.DataFrame(R, columns="d e p r w tp sl".split())
def fake(d, X, g, n=300):
    o, h, l, c = (d[k].values for k in "ohlc"); ix = d.index; lo = ix.searchsorted(pd.Timestamp("2024-01-01")); out = np.zeros((n, len(X)))
    for a, x in enumerate(X.itertuples()):
        for b, e in enumerate(g.integers(lo, len(c) - 5, n)):
            p = o[e]; T, S = p * (1 + x.tp), p * (1 + x.sl); y = None
            for k in range(e, e + 5):
                if l[k] <= S: y = min(o[k], S); break
                if k > e and h[k] >= T: y = max(o[k], T); break
            out[b, a] = (y if y is not None else c[e + 4]) / p - 1 - FEE
    return out
if __name__ == "__main__":
    SC, D = pd.read_pickle(f"{SP}/fib/d.pkl"); SC = SC[SC.s.isin(D)]; D = {k: v.rename(columns={"v": "vol"}) for k, v in D.items()}; Q = pd.date_range("2024-01-01", "2026-10-01", freq="QS"); sec = dict(zip(SC.s, SC.sec)); now = dict(zip(SC.s, SC.cap)); LD = {}
    for q in Q:
        x = pd.DataFrame([(s, sec[s], now[s] * D[s].c[:q - pd.Timedelta("1D")].iloc[-1] / D[s].c.iloc[-1]) for s in SC.s if len(D[s].c[:q - pd.Timedelta("1D")])], columns="s sec cap".split()); top = x.sort_values("cap", ascending=False).groupby("sec").head(2); LD[q] = set(top.s)
        if q in (Q[0], Q[-1]): print(f"{q:%Y-%m} 대장주", {k: list(v.s) for k, v in top.groupby("sec")})
    qof = lambda t: Q[Q.searchsorted(t, side="right") - 1]; names = sorted(set().union(*LD.values())); print("한 번이라도 대장주", len(names), names)
    T1 = pd.read_pickle(f"{SP}/bb/alt3.pkl")[0]; W = [(min(u[3] for u in v), max(u[4] for u in v)) for v in T1.values()]; t16 = pd.Timedelta("16h")
    def runall(**kw): X = pd.concat([fib(D[s]["2023-06":], ok=lambda t, s=s: s in LD[qof(t)], **kw).assign(s=s) for s in names], ignore_index=True); X["d"] = pd.to_datetime(X.d); X["e"] = pd.to_datetime(X.e); return X
    def show(n, X):
        hd = ((X.e - X.d).dt.days + 1).mean(); m = X.d >= "2024-12-24"; o = np.array([any(a <= e + t16 and b >= d + pd.Timedelta("9h30min") for a, b in W) for d, e in zip(X.d[m], X.e[m])]); r = X.r
        print(f"{n}: {len(X)}번 승 {(r > 0).mean():.0%} 평균 {r.mean():+.2%} t {r.mean() / r.std() * len(r) ** .5:.1f} 보유 {hd:.1f}일 하루당 {r.mean() / hd:+.2%} | " + " ".join(f"{k} {v.mean():+.1%}({len(v)})" for k, v in r.groupby(X.d.dt.year)) + f" | 목표 {(X.w == '목표').mean():.0%} 손절 {(X.w == '손절').mean():.0%} | 속슬과 겹침 {o.mean():.0%}({m.sum()}번 중)")
    X = runall(); show("## 기본(60일, 61.8%, 상승 20%)", X); print("   종목별", X.groupby("s").r.agg(["size", "mean"]).sort_values("size", ascending=False).head(12).round(3).T.to_dict())
    g = np.random.default_rng(4); FK = np.concatenate([fake(D[s]["2023-06":], X[X.s == s], g) for s in X.s.unique()], axis=1) if len(X) else np.zeros((1, 1)); fm = FK.mean(1); print(f"   가짜 300번 평균 중간 {np.median(fm):+.2%} 97.5% {np.quantile(fm, .975):+.2%} 신호보다 좋은 비율 {(fm >= X.r.mean()).mean():.1%}")
    for n, kw in (("기간 40일", dict(N=40)), ("기간 90일", dict(N=90)), ("되돌림 50%", dict(lv=.5)), ("상승 15%", dict(up=.15)), ("상승 25%", dict(up=.25))): show(f"   이웃 {n}", runall(**kw))
    import tqqq as TQ; k = DD = None; p_, o_ = pd.read_pickle(f"{SP}/bb/pairs.pkl"); z = o_[("KORU", "h")]; pk = TQ.P(z); K = TQ.trades(pk, pk.r, pk.c, pk.o); ov = np.array([any(a <= e and b >= d for a, b in W) for d, e in zip(K.d, K.e)])
    print(f"\nKORU 전략 1 규칙(자기 RSI, {z.index[0]:%y-%m}~): {len(K)}번 승 {(K.r > 0).mean():.0%} 평균 {K.r.mean():+.2%} 보유 {((K.e - K.d).dt.total_seconds() / 86400).mean():.1f}일 | 속슬과 겹침 {ov.mean():.0%} ({ov.sum()}번)")
