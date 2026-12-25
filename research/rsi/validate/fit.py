import sys, os, itertools, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from core import *
J = pd.read_pickle(f"{SP}/x/J.pkl"); D = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); S24 = D["SOXL"][D["SOXL"].index < pd.Timestamp("2024-12-24", tz="America/New_York")]
def f1(a): H, off, n = a; p = P(J, H, off, n); v = R(go(p)); k = np.where(p.h)[0]; k = k[(k > 30) & (k < p.n - 40)][::4]; q = P(S24, H, off, n) if off == int(off) else None; w = R(go(q)) if q else np.array([]); return a, v, R(go(p, ent=k)).mean(), w
def f2(a):
    nm, z = a; p = P(z); T = go(p); k = np.where(p.h)[0]; k = k[(k > 30) & (k < p.n - 5)]; V = dict(zip(k, R(go(p, ent=k)))); g = np.random.default_rng(1); E = [x[0] for x in T if x[0] in V]; C = [np.array([V[y] for y in k if y in V and abs((p.t[y] - p.t[i]).total_seconds()) <= 15 * 86400 and p.r[y] > 30]) for i in E]; return nm, np.array([V[i] for i in E]), [c for c in C]
GR = list(itertools.product((24, 26, 28, 30, 32, 34, 36), (0, 24, 26, 28), (36, 38, 40, 42, 45, 50), (.1, .15, .2, .25, .3)))
def f3(a):
    s, z = a; p = P(z); o = []
    for g in GR[s::4]: T = go(p, *g); o.append((g, [(p.t[x[0]], x[7]) for x in T]))
    return o
if __name__ == "__main__":
    M = sys.argv[2]
    with Pool(4) as q:
        if M == "f1":
            A = [(4, o, 14) for o in (0, 1, 2, 3)] + [(H, 0, 14) for H in (2, 3, 5, 6, 8)] + [(4, 0, n) for n in (8, 10, 12, 16, 18, 20)]; X = q.map(f1, A, chunksize=1); base = X[0][1].mean(); ok = 0
            for a, v, rn, w in X: ok += v.mean() > 0 and v.mean() > rn; print(f"봉 {a[0]}시간 시작+{a[1]} RSI{a[2]}:", st(v), f"| 아무 때 {rn:+.2%} | 2024", st(w))
            z = np.array([x[1].mean() for x in X[1:]]); print("F1 지금", f"{base:+.2%}", "변형 플러스+아무때보다 나음", ok - 1, "/", len(X) - 1, "중간값", f"{np.median(z):+.2%}", "2024 플러스", sum(x[3].mean() > 0 for x in X if len(x[3])), "/", len(X))
        if M == "f2":
            sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "../both")); from others import dl; KO = dl("KORU")[1]
            X = q.map(f2, [("속슬 2년(본 것)", J), ("속슬 2024", S24), ("KORU", KO), ("TECL", D["TECL"]), ("TQQQ", D["TQQQ"])], chunksize=1); g = np.random.default_rng(2)
            for nm, G in [(x[0], [x]) for x in X] + [("안 본 것 합", X[1:])]:
                v = np.concatenate([x[1] for x in G]); C = [c for x in G for c in x[2]]; ok = [i for i, c in enumerate(C) if len(c) >= 10]; v = v[ok]; C = [C[i] for i in ok]; s = np.zeros(20000)
                for c in C: s += g.choice(c, 20000)
                s /= len(C); print("F2", nm, len(v), "규칙", f"{v.mean():+.2%}", "같은 시기 무작위", f"{s.mean():+.2%}", "무작위가 더 좋을 확률", f"{(s >= v.mean()).mean():.1%}")
        if M == "f3":
            for nm, z in (("속슬 2년 1분봉", J), ("속슬 2.9년 시간봉", D["SOXL"])):
                O = dict(x for y in q.map(f3, [(s, z) for s in range(4)]) for x in y); G = list(O); t0, t1 = z.index[0].tz_localize(None), z.index[-1].tz_localize(None); ed = pd.date_range(t0, t1, 11); X = np.array([[sum(v for d, v in O[k] if ed[b] <= d < ed[b + 1]) for b in range(10)] for k in G]); N = np.array([len(O[k]) for k in G]); m = np.array([np.mean([v for _, v in O[k]]) for k in G]); me = G.index((30, 26, 40, .2)); bad, out, cur, md = [], [], [], []
                for c in itertools.combinations(range(10), 5): o = [b for b in range(10) if b not in c]; I, U = X[:, c].sum(1), X[:, o].sum(1); b = I.argmax(); bad.append((U < U[b]).mean() < .5); out.append(U[b]); cur.append(U[me]); md.append(np.median(U))
                print("F3", nm, len(G), "가지, 플러스", f"{(X.sum(1) > 0).mean():.0%}", "한 번 평균 중간", f"{np.median(m):+.2%}", "지금", f"{m[me]:+.2%}", "합계 순위", int((X.sum(1) > X[me].sum()).sum()) + 1, "| PBO", f"{np.mean(bad):.0%}", "안 본 절반 수익합: 1등 골라 쓰기", f"{np.mean(out):+.0%}", "지금 숫자", f"{np.mean(cur):+.0%}", "아무 숫자(중간)", f"{np.mean(md):+.0%}")
                for i, nn in enumerate(("매수", "추매", "매도", "손절")): print("    ", nn, {str(k): f"{np.mean([m[j] for j, y in enumerate(G) if y[i] == k]):+.2%}" for k in sorted({y[i] for y in G})})
