"""전략 3 찾기(12/28 사용자: 속슬이 안 빠지는 날에 신호가 나오는 것). 새로 고르는 숫자 없이 두 후보만.
A = 공포 점수(strategy2/panic.py) 자리 중 속스(SOXX)의 4시간봉 종가가 20봉 평균 위(반도체는 안 빠짐)인 것. 100억 달러↑, 점수 높은 것부터 3년 약 100번이 되는 경계.
B = 전략 1 규칙 그대로(RSI 30 이하 50%, 그 뒤 더 낮은 음봉에 50%, 40 이상+이익 매도, 1차 -20% 손절)를 속슬과 하루 수익 상관 0.5 미만이고 하루 거래대금 2,500만 달러 이상인 레버리지 상품에. 신호는 본주 4시간봉 RSI, 매매는 레버리지. 상품은 상관과 거래대금만 보고 고름(수익 안 봄).
합격(결과 보기 전, 모두): (1) 속슬 거래와 겹치지 않는 것이 60% 이상 (2) 2년 50번 이상, 한 번 +2% 이상 (3) 날짜를 통째로 민 가짜 신호와 비교한 우연 확률 2.5% 아래(후보 둘) (4) 2025·2026, 종목 절반 A·B 모두 플러스, 제일 좋은 주를 빼도 +1% 이상 (5) 통장(속슬 신호가 오면 갈아탐, 3종목) 무작위 중간값이 전략 1만(+618%)보다 100%p 이상 높고 낙폭이 3%p 넘게 깊지 않음. 평균 보유 5일 이하도 적음(사용자 바람).
결과: 둘 다 불합격. A = 100번 +0.21%, 우연 55%, 안 겹침 79%, 통장 +587%. 산 뒤에 속슬까지 빠진 21번이 -6.95%(나머지 79번 +2.12%지만 살 때는 모름). B = 436번 승 81%인데 평균 -0.09%, 안 겹침 49%, 통장 +287%/-44%. 상품별로도 23개 중 플러스 11개."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2", "/home/user/claude-code-project/research/screener"]; from panic2 import *; from like_soxl_rule import rsi
def frame4(z, d): z, _ = clean(z, d); return bars(z)
def rule1(u, x):
    """u 본주 4시간봉(RSI), x 매매 상품 4시간봉(같은 시간축)"""
    r = rsi(u.c); o, l, c = x.o.values, x.l.values, x.c.values; R = []; i = 60; arm = True; n = len(c); te = u.index + pd.Timedelta("4h")
    while i < n - 1:
        arm |= r[i] > 30
        if not (arm and r[i] <= 30 and np.isfinite(c[i])): i += 1; continue
        p = c[i]; p2 = 0; av = p; lim = p * .8; y, w = c[-1], "보유"; j = i
        for j in range(i + 1, n):
            if l[j] <= lim: y, w = min(o[j], lim), "손절"; break
            if r[j] >= 40 and c[j] / av - 1 - FEE > 0: y, w = c[j], "매도"; break
            if not p2 and c[j] < o[j] and r[j] < r[i] and c[j] < p: p2 = c[j]; av = 2 / (1 / p + 1 / p2)
        R.append((te[i], te[j], p, .5 * (y / p - 1 - FEE) + (.5 * (y / p2 - 1 - FEE) if p2 else 0), w, i)); arm = w == "매도"; i = j + 1
    return pd.DataFrame(R, columns="d e p r w i".split())
def judge(n, B, PX, T1, C, O_, base, g, names):
    B = B[B.d >= "2024-12-24"].reset_index(drop=True); W = [(min(u[3] for u in v), max(u[4] for u in v)) for v in T1.values()]; o = np.array([any(a <= e and b >= d for a, b in W) for d, e in zip(B.d, B.e)]); wk = B.d.dt.to_period("W"); w = B.groupby(wk).r.mean(); top = B.groupby(wk).r.sum().idxmax(); hd = (B.e - B.d).dt.total_seconds() / 86400; h = B.s.isin(set(names[::2]))
    print(f"\n## {n}: {f(B)} 손절 {(B.w == '손절').sum()} 보유 중간 {hd.median():.1f} 평균 {hd.mean():.1f}일 최대 {hd.max():.0f}\n(1) 안 겹침 {(~o).mean():.0%} {f(B[~o])} 겹침 {f(B[o])}\n(4) 25 {f(B[B.d < '2026'])} 26 {f(B[B.d >= '2026'])} | A {f(B[h])} B {f(B[~h])} | {len(w)}주 t {w.mean() / w.std() * len(w) ** .5:.1f} 제일 좋은 주 빼면 {f(B[wk != top])}")
    ff = {s: np.r_[c.values[15:] / c.values[:-15] - 1, np.full(15, np.nan)] for s, c in PX.items()}; by = {s: PX[s].index.get_indexer(q.d) for s, q in B.groupby("s")}; real = np.nanmean(np.concatenate([ff[s][k] for s, k in by.items()])); nul = []
    lo = {s: PX[s].index.searchsorted(pd.Timestamp("2024-12-24")) for s in by}
    for _ in range(2000): a = int(g.integers(40, 1900)); nul.append(np.nanmean(np.concatenate([ff[s][lo[s] + (k - lo[s] + a) % (len(ff[s]) - lo[s])] for s, k in by.items()])))
    print(f"(3) 15봉 뒤 {real:+.2%} 가짜 중간 {np.median(nul):+.2%} 95% {np.quantile(nul, .95):+.2%} 우연 {(np.array(nul) >= real).mean():.1%}"); y = B.sort_values("d").assign(st=2).reset_index(drop=True); R = []
    for _ in range(20): q, e = altk(T1, y.assign(z=g.random(len(y))), "z", C, O_, 3); v = mtm(q, C); k = q[q.st == 2]; R.append((e - 1, dd(v), len(k), k.r.mean()))
    m = np.median(np.array(R), 0); print(f"(5) 통장 {m[0]:+.0%} (전략 1만 {base - 1:+.0%}) 낙폭 {m[1]:.0%} 전략3 {m[2]:.0f}번 {m[3]:+.2%} 월 {(43 + m[2]) / 24:.1f}번"); return B
if __name__ == "__main__":
    D, Z, _ = full(); T1, _, X2, C0, O0 = pd.read_pickle(f"{SP}/bb/alt3.pkl"); C, O_ = {"SOXL": C0["SOXL"]}, {}; base = altk(T1, X2.iloc[:0].assign(st=2), "dv", C, O_)[1]; g = np.random.default_rng(11); PR = {}; DD = {}
    for fl in ("pairs", "pairs2"): p, o = pd.read_pickle(f"{SP}/bb/{fl}.pkl"); PR.update({k: v[0] for k, v in p.items()}); DD.update(o)
    b = frame4(DD[("SOXX", "h")], DD[("SOXX", "d")]); calm = pd.Series(b.c.values >= b.c.rolling(20).mean().values, b.index + pd.Timedelta("4h")); H = pd.read_pickle(f"{SP}/bb/panic.pkl"); H["calm"] = calm.reindex(H.d.values, method="ffill").fillna(False).values.astype(bool); A = H[H.calm]; print("하단 밖 봉 중 속스가 평균 위", f"{H.calm.mean():.0%}"); t = cut(A, 100); G = once(A[(A.점수 >= t) & (A.cap >= 1e10)]); L = once(A[(A.점수 < t) & (A.cap >= 1e10)]); S = once(A[(A.점수 >= t) & (A.cap < 1e10)]); PX = {}
    for s in G.s.unique(): z, _ = clean(Z[s], D[s]); C[s] = pd.Series(z.c.values, z.index + pd.Timedelta("1h")); O_[s] = z.o; q = bars(z); PX[s] = pd.Series(q.c.values, q.index + pd.Timedelta("4h"))
    print(f"A 경계 {t:.3f} 나머지 {f(L)} | 100억 미만 {f(S)}"); judge("A 반도체 멀쩡할 때 그 종목만 공포", G, PX, T1, C, O_, base, g, sorted(Z))
    s0 = DD[("SOXL", "d")].c["2024-12-24":].pct_change(); U = []; PX = {}
    for u, v in PR.items():
        if (v, "h") not in DD or (u, "h") not in DD: continue
        d = DD[(v, "d")]["2024-12-24":]
        if d.c.pct_change().corr(s0) >= .5 or (d.c * d.v).tail(250).median() < 25e6: continue
        x0 = frame4(DD[(u, "h")], DD[(u, "d")]); y, _ = clean(DD[(v, "h")], DD[(v, "d")]); C[v] = pd.Series(y.c.values, y.index + pd.Timedelta("1h")); O_[v] = y.o; y = bars(y).reindex(x0.index); cc = y.c.ffill(); y = pd.DataFrame({k: y[k].fillna(cc) for k in "ohlc"}); q = rule1(x0, y); q2 = rule1(y.dropna(), y.dropna()); U.append((u, v, q.assign(s=v, dv=0.), q2.assign(s=v))); PX[v] = pd.Series(y.c.values, y.index + pd.Timedelta("4h"))
    print("\nB 상품", [f"{u}>{v}" for u, v, *_ in U]); B = judge("B 따로 노는 레버리지에 전략 1 규칙(본주 RSI)", pd.concat([q for _, _, q, _ in U]), PX, T1, C, O_, base, g, [v for _, v, *_ in U]); print("상품별", {s: f"{len(q)}번 {q.mean():+.1%}" for s, q in B.groupby("s").r}); q = pd.concat([x for *_, x in U]); print("레버리지 자기 RSI로 보면", f(q[q.d >= "2024-12-24"]))
