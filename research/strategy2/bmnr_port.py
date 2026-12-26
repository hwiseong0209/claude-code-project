"""㉯ 규칙(1일, 2σ)을 6종목에 돈 1/6씩: 총수익, 낙폭(시간봉 평가), 비교 기준."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); from bmnr_eth import *; from trend6 import day
C = {k: pd.read_pickle(f"{SP}/coin/{k}USDT.pkl") for k in ("ETH", "BTC")}; PR = (("BMNR", "ETH", "2025-06-10"), ("SBET", "ETH", "2025-06-10"), ("MSTR", "BTC", "2025-01-02"), ("COIN", "BTC", "2025-01-02"), ("MARA", "BTC", "2025-01-02"), ("RIOT", "BTC", "2025-01-02"))
with X(6) as p: H = dict(p.map(h1, [s for s, _, _ in PR])); Q = dict(p.map(day, ["SOXX", "QQQ"]))
E = {}; N = {}; dd = lambda e: (e / e.cummax() - 1).min()
for s, k, a in PR:
    d = prep(H[s], C[k], a); t = run(d, "나"); e = pd.Series(1., d.index); v = 1.; ix = list(d.index)
    for r in t.itertuples(): i = ix.index(r.d); p = d.o.iloc[i]; j = min(i + r.n, len(d) - 1); e.iloc[i:j + 1] = v * (d.c.iloc[i:j + 1].values / p - FEE); v *= 1 + r.r; e.iloc[j:] = v
    E[s] = e; N[s] = len(t); print(s, len(t), f"총 {v - 1:+.0%} 낙폭 {dd(e):.0%} 그냥 보유 {d.c.iloc[-1] / d.c.iloc[0] - 1:+.0%}", "신호 달", dict(t.d.dt.strftime("%y-%m").value_counts().sort_index()) if s == "BMNR" else "")
for a, S in (("2025-01-02", list(E)[2:]), ("2025-06-10", list(E))):
    P = pd.DataFrame({s: E[s][a:].groupby(E[s][a:].index.floor("h")).last() for s in S}).ffill().fillna(1.); P = P / P.iloc[0]; z = P.mean(axis=1); m = (z.index[-1] - z.index[0]).days / 30.4; print(a, "부터", S, f"총 {z.iloc[-1] - 1:+.0%} 낙폭 {dd(z):.0%}")
    for n in ("SOXX", "QQQ"): c = Q[n].c; h = c[a:]; w = (1 + (3 * c.pct_change() - .0002) * (c > c.rolling(250).mean()).shift(1).astype(float)).cumprod()[a:]; print("   ", n, f"보유 {h.iloc[-1] / h.iloc[0] - 1:+.0%} 낙폭 {dd(h):.0%} | 250일선 3배 {w.iloc[-1] / w.iloc[0] - 1:+.0%} 낙폭 {dd(w):.0%}")
c = Q["SOXX"].c["2026-06-23":]; w = (1 + (3 * Q["SOXX"].c.pct_change() - .0002) * (Q["SOXX"].c > Q["SOXX"].c.rolling(250).mean()).shift(1).astype(float)).cumprod()["2026-06-23":]; print("KORU 시험 기간 SOXX 보유", f"{c.iloc[-1] / c.iloc[0] - 1:+.0%} 250일선 3배 {w.iloc[-1] / w.iloc[0] - 1:+.0%}")
