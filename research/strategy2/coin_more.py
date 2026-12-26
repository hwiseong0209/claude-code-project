"""한 달 10번 만들기(12/26). ㉯ 규칙(1일 값차이, 2σ, 손절 -20%)을 하나도 안 바꾸고 처음 보는 코인 관련주에 돌린다. 결과 보기 전 고정: 후보 13개, 최근 20일 거래대금 1억 달러 이상만.
합격(전부): (1) 새 종목 합친 한 번 평균 플러스 (2) 아무 때나보다 좋고 주로 묶은 t 2 이상 (3) 새 종목의 60% 이상이 플러스 (4) 앞(~2026-03)·뒤 둘 다 플러스."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); from bmnr_eth import *
C = {k: pd.read_pickle(f"{SP}/coin/{k}USDT.pkl") for k in ("ETH", "BTC")}; B = "2025-01-02"; OLD = [("BMNR", "ETH", "2025-06-10"), ("SBET", "ETH", "2025-06-10")] + [(s, "BTC", B) for s in ("MSTR", "COIN", "MARA", "RIOT")]; NEW = [("BTBT", "ETH", "2025-07-01"), ("CRCL", "BTC", "2025-06-10")] + [(s, "BTC", B) for s in "CLSK HUT CIFR WULF BTDR BITF HIVE CORZ IREN GLXY HOOD".split()]
def dv(s):
    try: j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&range=2mo", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]["indicators"]["quote"][0]; d = pd.DataFrame({"c": j["close"], "v": j["volume"]}).dropna(); return s, (d.c * d.v)[-20:].mean() / 1e6
    except Exception as e: return s, 0.
def hh(s):
    try: return h1(s)
    except Exception as e: return s, None
A = OLD + NEW
with X(8) as p: V = dict(p.map(dv, [s for s, _, _ in A])); H = dict(p.map(hh, [s for s, _, _ in A]))
print("거래대금(백만$)", {s: int(v) for s, v in V.items()}, "자료 없음", [s for s in H if H[s] is None]); use = [(s, k, a) for s, k, a in A if H[s] is not None and len(H[s][H[s].index >= a]) > 400 and (V[s] >= 100)]; D = {s: prep(H[s], C[k], a) for s, k, a in use}; T = {s: run(d, "나") for s, d in D.items()}; old = {s for s, _, _ in OLD}; rng = np.random.default_rng(0)
def rnd(s): o = D[s].o.values; h = np.maximum(T[s].n.values, 1); return np.mean([np.mean([o[min(k + q, len(o) - 1)] / o[k] - 1 - FEE for k, q in zip(rng.integers(150, len(o) - 2, len(h)), h)]) for _ in range(200)])
RN = {s: rnd(s) for s in T}; t_ = lambda v: v.mean() / v.std() * len(v) ** .5
for n, S in (("새 종목", [s for s in T if s not in old]), ("처음 6개 중", [s for s in T if s in old]), ("전부", list(T))):
    Z = pd.concat([T[s].assign(s=s, x=T[s].r - RN[s]) for s in S]); w = Z.x.groupby(Z.d.dt.strftime("%G-%V")).mean(); w0 = Z.r.groupby(Z.d.dt.strftime("%G-%V")).mean(); m = (Z.d.max() - Z.d.min()).days / 30.4
    print(f"\n== {n} {len(S)}개: {len(Z)}번 (한 달 {len(Z) / m:.1f}) 승 {(Z.r > 0).mean():.0%} 평균 {Z.r.mean():+.2%} 아무 때나 {np.average([RN[s] for s in S], weights=[len(T[s]) for s in S]):+.2%} | 주 묶음 t 0보다 {t_(w0):.1f} 아무 때보다 {t_(w):.1f} | 앞 {Z.r[Z.d < CUT].mean():+.2%} 뒤 {Z.r[Z.d >= CUT].mean():+.2%} | 이길 때 {Z.r[Z.r > 0].mean():+.1%} 질 때 {Z.r[Z.r <= 0].mean():+.1%} 손절 {(Z.why == '손절').sum()} | 플러스 종목 {sum(T[s].r.mean() > 0 for s in S)}/{len(S)}"); print("  ", {s: f"{len(T[s])}번 {T[s].r.mean():+.1%}" for s in S})
pd.to_pickle((D, T), f"{SP}/coin/runs.pkl")
