"""전략 2 끼워맞추기 검사 A(12/26). 결과 보기 전 기준: (1) 이웃 숫자 6가지 중 5가지 이상이 12종목 합계 플러스이고 아무 때나보다 좋음 (2) 거래대금 때문에 뺐던 종목들도 합계 플러스이고 아무 때나보다 좋음."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); from bmnr_eth import *
C = {k: pd.read_pickle(f"{SP}/coin/{k}USDT.pkl") for k in ("ETH", "BTC")}; D, _ = pd.read_pickle(f"{SP}/coin/runs.pkl"); t_ = lambda v: v.mean() / v.std() * len(v) ** .5; rng = np.random.default_rng(0)
OUT = [("SBET", "ETH", "2025-06-10"), ("BTBT", "ETH", "2025-07-01")] + [(s, "BTC", "2025-01-02") for s in ("CLSK", "BTDR", "HIVE", "GLXY")]
def hh(s):
    try: return h1(s)
    except Exception: return s, None
with X(6) as p: H = dict(p.map(hh, [s for s, _, _ in OUT]))
DO = {s: prep(H[s], C[k], a) for s, k, a in OUT if H[s] is not None}; DO = {s: d for s, d in DO.items() if len(d) > 400}
def go(d, W, th, bw): q = d.copy(); x, y = q.Le.diff(), q.Lb.diff(); b = (x.rolling(bw).cov(y) / x.rolling(bw).var()).shift(1); g = b * (q.Le - q.Le.shift(W)) - (q.Lb - q.Lb.shift(W)); q["beta"] = b; q["z1"] = g / g.rolling(140).std().shift(1) * 2 / th; return run(q, "나")
def rep(n, DD, W=7, th=2., bw=140):
    T = {s: go(d, W, th, bw) for s, d in DD.items()}; Z = []
    for s, t in T.items():
        if not len(t): continue
        o = DD[s].o.values; h = np.maximum(t.n.values, 1); rn = np.mean([np.mean([o[min(k + q, len(o) - 1)] / o[k] - 1 - FEE for k, q in zip(rng.integers(150, len(o) - 2, len(h)), h)]) for _ in range(60)]); Z.append(t.assign(s=s, x=t.r - rn))
    Z = pd.concat(Z); w = Z.d.dt.strftime("%G-%V"); print(f"{n:22s} {len(Z)}번 (한 달 {len(Z) / 23:.1f}) 승 {(Z.r > 0).mean():.0%} 평균 {Z.r.mean():+.2%} 아무 때보다 {Z.x.mean():+.2%} | 주 묶음 t {t_(Z.r.groupby(w).mean()):.1f} / {t_(Z.x.groupby(w).mean()):.1f} | 플러스 종목 {(Z.groupby('s').r.mean() > 0).sum()}/{Z.s.nunique()} | 앞 {Z.r[Z.d < CUT].mean():+.2%} 뒤 {Z.r[Z.d >= CUT].mean():+.2%}", flush=True); return Z
rep("지금 규칙", D); rep("1.5배", D, th=1.5); rep("2.5배", D, th=2.5); rep("반나절", D, W=4); rep("이틀", D, W=14); rep("배수 10일", D, bw=70); rep("배수 40일", D, bw=280); z = rep("뺐던 종목", DO); print(z.groupby("s").r.agg(["size", "mean"]).round(4).to_dict("index"))
Z = rep("지금 규칙", D); print("제일 번 5번 빼면", f"{Z.r.sort_values()[:-5].mean():+.2%}", "제일 좋은 종목 2개(WULF·RIOT) 빼면", f"{Z.r[~Z.s.isin(['WULF', 'RIOT'])].mean():+.2%}")
