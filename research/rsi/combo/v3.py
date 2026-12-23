import sys; SP = sys.argv[1]; exec(open(f"{SP}/combo/lacore.py").read()); exec(open(f"{SP}/v2/core2.py").read()); B0 = la(None, "rsi")
def det(tf=TF, **kw): return fills(pd.concat([q for q in (setups2(rs(J, m), m, **kw) for m in tf) if len(q)]).sort_values(["t", "m"]).reset_index(drop=True))
def one(a): l, tf, kw = a; t = la(det(tf, **kw), "zone rsi"); return f"{l:10s} {s(t)} 추매 {(t.n == 2).sum()} {dm(t)}"
def rnd(seed):
    rng = np.random.default_rng(seed); out = []
    for _ in range(100): f = sorted(q[e] for q, e in zip(W, rng.geometric(mm, len(W)) - 1) if e < len(q)); t = la(pd.DataFrame(dict(t=pd.DatetimeIndex(ZT[f]), px=ZO[f] + 0., st=0., tp=1e9, e=0, lowr=0, m=60, f=f)), "zone rsi"); out.append((t.r.mean(), np.prod(1 + t.r) - 1, (t.n == 2).sum()))
    return out
X = det(); X.to_pickle(f"{SP}/v2/X.pkl"); g = la(X, "zone rsi"); g1 = la(X, "zone"); print("지금      ", s(B0), dm(B0)); print("새 정의    ", s(g), dm(g), "추매", (g.n == 2).sum(), "추매한 거래 이김", (g.r[g.n == 2] > 0).sum()); print("진 거래", g[g.r <= 0][["d", "r", "n"]].round(3).values.tolist())
W = []
for d in B0.d:
    i = b.index.get_loc(d); k = i + 1
    while k < len(b) and not (hd[k] and r[k] >= 40): k += 1
    lo, hi = np.searchsorted(ZT, en[i]), np.searchsorted(ZT, en[min(k, len(b) - 1)]); W.append(lo + np.where(ZO[lo:hi] < c[i])[0])
n1 = (g1.n == 2).sum(); L = np.array([len(q) for q in W]); lo, hi = 1e-7, 1.
for _ in range(60): mm = (lo * hi) ** .5; lo, hi = (mm, hi) if (1 - (1 - mm) ** L).sum() < n1 else (lo, mm)
with Pool(3) as p:
    R = np.array(sum(p.map(rnd, range(6), chunksize=1), [])); print(f"우연(추매 {R[:, 2].mean():.0f}번) 평균 {R[:, 0].mean():+.2%} 계좌 중앙 {np.median(R[:, 1]):+.0%} | 우연이 더 좋을 확률 평균 {(R[:, 0] >= g.r.mean()).mean():.1%} 계좌 {(R[:, 1] >= np.prod(1 + g.r) - 1).mean():.1%}", flush=True)
    print("\n".join(p.map(one, [("큰캔들 1.2", TF, dict(big=1.2)), ("큰캔들 1.8", TF, dict(big=1.8)), ("큰캔들 2.0", TF, dict(big=2.)), ("왼몸통 .2", TF, dict(body=.2)), ("왼몸통 .5", TF, dict(body=.5)), ("5분 빼고", (10, 15, 30, 60), {}), ("5·10·15분", (5, 10, 15), {}), ("15분 이상", (15, 30, 60), {})], chunksize=1)))
