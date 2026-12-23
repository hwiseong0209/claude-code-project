"""규칙 자동 탐색: 앞 기간에서만 고르고 최근 5년은 한 번만 채점. 인자: 저장 폴더"""
import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); D = sys.argv[1]; sys.path.insert(0, "/home/user/claude-code-project/research/timezone"); import tz; from tz import get, X, N, feat, sig, f
from multiprocessing import Pool
u = X["SOXX"]; d = u.index; C = u.close; g = lambda t: get(t, N).close.reindex(d).ffill(); q, v, y = g("QQQ"), g("^VIX"), g("^TNX"); r = C.pct_change()
def rsi(c, n): x = c.diff(); a = x.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); b = (-x.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean(); return 100 - 100 / (1 + a / b)
Q = sig(feat("SOXX", ["005930.KS", "000660.KS"]), ["a", "ur"]); TW = feat("SOXX", ["2330.TW"])
F = pd.DataFrame({"RSI2": rsi(C, 2), "RSI14": rsi(C, 14), "5일선 거리": C / C.rolling(5).mean(), "20일선 거리": C / C.rolling(20).mean(), "50일선 거리": C / C.rolling(50).mean(), "250일선 거리": C / C.rolling(250).mean(), "1년 고점 대비": C / C.rolling(250).max(), "오늘 갭": u.open / C.shift(1) - 1, "오늘 장중": C / u.open - 1, "종가 위치": (C - u.low) / (u.high - u.low), "변동성 5/60": r.rolling(5).std() / r.rolling(60).std(), "VIX 5일 변화": v / v.shift(5), "VIX/50일": v / v.rolling(50).mean(), "금리 20일 변화": y - y.shift(20), "QQQ 대비 20일": C / C.shift(20) - q / q.shift(20), "한국 낮": Q.a, "대만 낮": TW.a, "시차 차이": Q.z}, index=d)
l3, s3 = 3 * r - .0002 - .00004, -3 * r - .00004
for t, z in (("SOXL", l3), ("SOXS", s3)): a = X[t].close.pct_change().reindex(d); z.update(a.dropna())
V = {1: (1 + l3.fillna(0)).cumprod().values, -1: (1 + s3.fillna(0)).cumprod().values}; c = C.values; m5 = C.rolling(5).mean().values; r2 = F.RSI2.values; lo3, hi3 = C.shift(1).rolling(3).min().values, C.shift(1).rolling(3).max().values; n = len(c)
EX = ["5일선 회복", "RSI2 70", "+5/-5%", "+10/-10%", "3일 최저 이탈"]
def ex(side):
    w = V[side]; O = []
    for k in range(5):
        J = np.full(n, n - 1)
        if k in (0, 1, 4):
            h = {0: c > m5 if side > 0 else c < m5, 1: r2 > 70 if side > 0 else r2 < 30, 4: c < lo3 if side > 0 else c > hi3}[k]; nx = n - 1
            for i in range(n - 1, -1, -1): J[i] = nx; nx = i if h[i] else nx
        else:
            b = .05 if k == 2 else .10
            for i in range(n - 1):
                j = i + 1
                while j < n - 1 and -b < w[j] / w[i] - 1 < b: j += 1
                J[i] = j
        O.append((J, w[J] / w - 1 - .002))
    return O
XR = {s: ex(s) for s in (1, -1)}; cut = int(np.searchsorted(d, d[-1] - pd.DateOffset(years=5))); st = int(np.searchsorted(d, Q.index[0]))
B = F.values; tr = slice(st, cut); names = []; M = []
for k, nm in enumerate(F.columns): a, b = np.nanquantile(B[tr, k], [.2, .8]); M += [B[:, k] <= a, B[:, k] >= b]; names += [(k, nm + " 하위20%"), (k, nm + " 상위20%")]
M = np.array(M); R_ = [(i,) for i in range(len(M))] + [(i, j) for i in range(len(M)) for j in range(i + 1, len(M)) if names[i][0] != names[j][0]]
def run(h, J, x, a, b):
    o = []; p = -1
    for i in np.flatnonzero(h[a:b]) + a:
        if i >= p and J[i] < b: o.append(x[i]); p = J[i]
    return o
def best(shift):
    G = np.roll(M[:, st:cut], shift, axis=1) if shift else M[:, st:cut]; H = np.zeros_like(M); H[:, st:cut] = G; O = []
    for u_ in R_:
        h = H[u_[0]] if len(u_) == 1 else H[u_[0]] & H[u_[1]]
        if h.sum() < 100: continue
        for s in (1, -1):
            for k, (J, x) in enumerate(XR[s]):
                o = run(h, J, x, st, cut)
                if len(o) >= 100: o = np.array(o); O.append((o.mean() / o.std() * len(o) ** .5, u_, s, k))
    O.sort(key=lambda z: -z[0]); return O if not shift else O[0][0]
if __name__ == "__main__":
    rg = np.random.default_rng(7); sh = [0] + list(rng_ for rng_ in rg.integers(250, cut - st - 250, 40))
    with Pool() as p: A = p.map(best, [int(z) for z in sh], chunksize=1)
    O, null = A[0], np.array(A[1:]); print("찾은 기간", d[st].date(), "~", d[cut - 1].date(), "| 잠근 기간", d[cut].date(), "~", d[-1].date(), "| 시험한 규칙", len(O)); print("1등 t", round(O[0][0], 2), "| 가짜 자료 1등 t 중간", round(np.median(null), 2), "상위5%", round(np.quantile(null, .95), 2), "| 가짜가 더 좋은 비율", f"{(null >= O[0][0]).mean():.0%}")
    def ho(z): _, u_, s, k = z; h = M[u_[0]] if len(u_) == 1 else M[u_[0]] & M[u_[1]]; J, x = XR[s][k]; return run(h, J, x, st, cut), run(h, J, x, cut, n), J, x, s
    for z in O[:5]:
        a, b, J, x, s = ho(z); print("\n", " + ".join(names[i][1] for i in z[1]), "→", "SOXL" if s > 0 else "SOXS", "매도", EX[z[3]]); print("   찾은 기간", f(a)); print("   잠근 5년 ", f(b) if len(b) > 3 else b); print("   아무 날(잠근 5년)", f(run(np.ones(n, bool), J, x, cut, n)))
    H = []
    for z in O[:300]: a, b, *_ = ho(z); H.append((np.mean(a), np.mean(b) if len(b) >= 8 else np.nan))
    H = np.array(H); W = np.array([np.mean(ho(z)[1]) for z in O[::7] if len(ho(z)[1]) >= 8]); print("\n찾은 기간 상위 300개: 찾을 때 평균", f"{H[:, 0].mean():+.2%}", "→ 잠근 5년 평균", f"{np.nanmean(H[:, 1]):+.2%}", "플러스", f"{np.nanmean(H[:, 1] > 0):.0%}", "| 전체 규칙 잠근 5년 평균", f"{W.mean():+.2%}", "플러스", f"{(W > 0).mean():.0%}")
