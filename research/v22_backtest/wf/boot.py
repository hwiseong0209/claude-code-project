"""③ 가상 역사: 일별 수익을 덩어리째(평균 L일, stationary bootstrap) 섞어 10년짜리 경로 수천 개"""
import pickle, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
exec(open("/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/wf/wf.py").read().split("for first in")[0])
v = EQ.loc["2000-01-03":, "v21"]; rv = v.pct_change().dropna().to_numpy()
e2, _ = walk(2005, "cagr", list(EQ.columns), None); rw = e2.pct_change().dropna().to_numpy()
X = pd.read_pickle("/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce/exec_grids_s20.pkl")["eq"]; rx = X.pct_change().dropna().to_numpy()
rng = np.random.default_rng(11)
def paths(r, L, n=5000, T=2520):
    out = np.empty((n, T)); N = len(r)
    for i in range(n):
        k = rng.integers(N); j = 0
        while j < T:
            ln = rng.geometric(1 / L); take = min(ln, T - j)
            ids = (k + np.arange(take)) % N; out[i, j:j + take] = r[ids]; j += take; k = rng.integers(N)
    return np.cumprod(1 + out, axis=1)
def rep(nm, r):
    print(f"\n== {nm} ==")
    for L in (20, 60, 250):
        P = paths(r, L); n = P.shape[0]
        y1, y3, y10 = P[:, 251] - 1, P[:, 755] ** (1 / 3) - 1, P[:, -1] ** (1 / 10) - 1
        mdd = (P / np.maximum.accumulate(P, axis=1) - 1).min(axis=1)
        q = lambda a: f"{np.quantile(a, .1) * 100:+.0f}/{np.median(a) * 100:+.0f}/{np.quantile(a, .9) * 100:+.0f}%"
        print(f"덩어리 {L:3d}일 | 1년 {q(y1)} 손실 {np.mean(y1 < 0) * 100:.0f}% | 3년 연 {q(y3)} 손실 {np.mean(y3 < 0) * 100:.0f}% | 10년 연 {q(y10)} | "
              f"10년 안 최대낙폭 중간 {np.median(mdd) * 100:.0f}%, −50%↓ {np.mean(mdd <= -.5) * 100:.0f}% −60%↓ {np.mean(mdd <= -.6) * 100:.0f}% −70%↓ {np.mean(mdd <= -.7) * 100:.0f}% −80%↓ {np.mean(mdd <= -.8) * 100:.0f}%")
rep("v21 연구 엔진 2000~2026 (닷컴 포함)", rv)
rep("v21 실행 백테스트 2010~2026", rx)
rep("워크포워드(그때 데이터로 고름) 2005~2026", rw)
