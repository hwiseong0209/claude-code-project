"""전략 3 찾기, 메이저 코인(12/28). calm.py의 A·B가 떨어진 뒤의 세 번째 시도임을 적어 둠(후보 C·D, 합쳐 네 개).
코인 10개는 2022년부터 선물이 있던 큰 것으로 고정: BTC ETH SOL XRP BNB DOGE ADA AVAX LINK LTC(성적 안 보고 고름, 단 지금까지 살아남은 것들임). 4시간봉, 3배로 봄(속슬이 3배이므로). 비용: 왕복 0.08% x3 + 자금 이자 하루 0.03% x3. 손절은 3배로 -20%(코인 -6.67%).
C = 전략 1 규칙 그대로: 4시간봉 RSI 30 이하 50%, 매도 전 더 낮은 음봉에 50%, RSI 40 이상+이익이면 매도, 1차 기준 손절.
D = 공포 점수(깊이·내리는 시간 거래량 5일·20일 평균선 5일 기울기·5일 낙폭의 순위 평균, 그때까지의 과거와만 비교), 2표준편차 하단 밖 봉 중 위 11%(미국 주식에서 쓴 비율 그대로). 가운데 선·5일·-20% 매도.
합격(결과 보기 전, 모두, 2024-12-24~2026-11): (1) 속슬 거래와 안 겹침 60% 이상 (2) 50번 이상, 한 번 +2% 이상 (3) 날짜를 민 가짜 신호 우연 확률 1.25% 아래(후보 넷) (4) 2025·2026, 코인 절반 A·B 모두 플러스, 제일 좋은 주를 빼도 +1% 이상. 2022~2024-12는 참고로만 적음. 코인은 토스 통장이 아니라 거래소라 속슬과 바로 갈아탈 수 없으므로 통장은 돈을 따로 두는 것으로만 봄.
결과: 둘 다 불합격. C = 458번 -1.59%(손절 157), D = 251번 -1.04%(손절 119, 2025 +3.8% 2026 -5.5%). 신호 뒤 코인 자체는 오름(D 2.5일 뒤 +2.18%, 우연 0.6%) -> 3배 손절이 좁은 탓인지 coinmaj2.py에서 안 본 코인으로 판정."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2", "/home/user/claude-code-project/research/screener"]; from panic import score, F4, once, f, np, pd, SP; from like_soxl_rule import rsi
LV, CO, FU = 3, .0024, .0009; net = lambda x, p, days: LV * (x / p - 1) - CO - FU * days
def b4(d): return d.resample("4h").agg(dict(o="first", h="max", l="min", c="last", v="sum")).dropna()
def C1(b, sg=1):
    r = rsi(b.c); o, l, c = b.o.values, b.l.values, b.c.values; te = b.index + pd.Timedelta("4h"); i = 60; arm = True; R = []; n = len(c)
    while i < n - 1:
        arm |= r[i] > 30
        if not (arm and r[i] <= 30): i += 1; continue
        p = c[i]; p2 = 0; k2 = 0; lim = p * (1 - .2 / LV); y, w = c[-1], "보유"
        for j in range(i + 1, n):
            pnl = lambda x: .5 * net(x, p, (j - i) / 6) + (.5 * net(x, p2, (j - k2) / 6) if p2 else 0)
            if l[j] <= lim: y, w = min(o[j], lim), "손절"; break
            if r[j] >= 40 and pnl(c[j]) > 0: y, w = c[j], "매도"; break
            if not p2 and c[j] < o[j] and r[j] < r[i] and c[j] < p: p2 = c[j]; k2 = j
        R.append((te[i], te[j], pnl(y), w, i)); arm = w == "매도"; i = j + 1
    return pd.DataFrame(R, columns="d e r w i".split())
def D1(d, b):
    c, o, l = b.c.values, b.o.values, b.l.values; m = b.c.rolling(20).mean().values; s = b.c.rolling(20).std(ddof=0).values; te = b.index + pd.Timedelta("4h"); dy = d.c.resample("1D").last(); ma = dy.rolling(20).mean(); sl = (ma / ma.shift(5) - 1).shift(1).reindex(b.index.normalize()).values; mv = dy.pct_change().abs().rolling(60).mean().shift(1).reindex(b.index.normalize()).values; dn = (d.v.where(d.c < d.o, 0).rolling(120).sum() / d.v.rolling(120).sum()).reindex(te - pd.Timedelta("1h")).values; R = []
    for i in range(400, len(c) - 1):
        if not c[i] < m[i] - 2 * s[i]: continue
        lim = c[i] * (1 - .2 / LV); y, w = c[-1], "보유"
        for j in range(i + 1, min(i + 31, len(c))):
            if l[j] <= lim: y, w = min(o[j], lim), "손절"; break
            if c[j] >= m[j]: y, w = c[j], "매도"; break
            y, w = c[j], "5일"
        R.append((i, te[i], te[j], net(y, c[i], (j - i) / 6), w, (m[i] - c[i]) / s[i], dn[i], -sl[i], -(c[i] / c[i - 30] - 1) / mv[i]))
    return pd.DataFrame(R, columns=["i", "d", "e", "r", "w"] + F4)
def judge(n, X, PX, W, g, names):
    old = X[X.d < "2024-12-24"]; B = X[X.d >= "2024-12-24"].reset_index(drop=True); o = np.array([any(a <= e and b >= d for a, b in W) for d, e in zip(B.d, B.e)]); wk = B.d.dt.to_period("W"); w = B.groupby(wk).r.mean(); top = B.groupby(wk).r.sum().idxmax(); hd = (B.e - B.d).dt.total_seconds() / 86400; h = B.s.isin(set(names[::2])); ff = {s: np.r_[c.values[15:] / c.values[:-15] - 1, np.full(15, np.nan)] for s, c in PX.items()}; lo = {s: PX[s].index.searchsorted(pd.Timestamp("2024-12-24")) for s in PX}; by = {s: PX[s].index.get_indexer(q.d) for s, q in B.groupby("s")}; real = np.nanmean(np.concatenate([ff[s][k] for s, k in by.items()])); nul = []
    for _ in range(3000): a = int(g.integers(40, 4100)); nul.append(np.nanmean(np.concatenate([ff[s][lo[s] + (k - lo[s] + a) % (len(ff[s]) - lo[s])] for s, k in by.items()])))
    print(f"\n## {n}: {f(B)} 손절 {(B.w == '손절').sum()} 보유 평균 {hd.mean():.1f}일 월 {len(B) / 23.2:.1f}번 | 2022~24 {f(old)}\n(1) 안 겹침 {(~o).mean():.0%} {f(B[~o])}\n(3) 15봉 뒤 {real:+.2%} 가짜 중간 {np.median(nul):+.2%} 우연 {(np.array(nul) >= real).mean():.1%}\n(4) 25 {f(B[B.d < '2026'])} 26 {f(B[B.d >= '2026'])} | A {f(B[h])} B {f(B[~h])} | {len(w)}주 t {w.mean() / w.std() * len(w) ** .5:.1f} 제일 좋은 주 빼면 {f(B[wk != top])}\n코인별 {({s[:-4]: f'{len(q)}번 {q.mean():+.1%}' for s, q in B.groupby('s').r})}")
if __name__ == "__main__":
    O = pd.read_pickle(f"{SP}/coin/maj.pkl"); T1 = pd.read_pickle(f"{SP}/bb/alt3.pkl")[0]; W = [(min(u[3] for u in v), max(u[4] for u in v)) for v in T1.values()]; tz = T1[next(iter(T1))][0][3]; print("속슬 시각 예", tz); g = np.random.default_rng(5); names = sorted(O)
    ny = lambda t: t.dt.tz_localize("UTC").dt.tz_convert("America/New_York").dt.tz_localize(None); PX, c1, d1 = {}, [], []
    for s in names:
        b = b4(O[s]); PX[s] = pd.Series(b.c.values, b.index + pd.Timedelta("4h")); c1.append(C1(b).assign(s=s)); d1.append(D1(O[s], b).assign(s=s))
    WU = [(pd.Timestamp(a, tz="America/New_York").tz_convert("UTC").tz_localize(None), pd.Timestamp(b, tz="America/New_York").tz_convert("UTC").tz_localize(None)) for a, b in W]
    judge("C 전략 1 규칙", pd.concat(c1), PX, WU, g, names); X = score(pd.concat(d1).dropna(subset=F4)); t = X.점수.quantile(.89); print("\n점수 경계", round(t, 3), "나머지", f(once(X[(X.점수 < t) & (X.d >= "2024-12-24")]))); judge("D 공포 점수", once(X[X.점수 >= t]), PX, WU, g, names)
