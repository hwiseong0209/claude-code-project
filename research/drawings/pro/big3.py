"""그날 거래대금 상위 300 대형주, 본주 1배, 비용 0.2%. 세 규칙 + 같은 출구의 아무 날(200일선 위)"""
import sys, warnings, numpy as np, pandas as pd; from multiprocessing import Pool; warnings.filterwarnings("ignore"); SP = sys.argv[1]; FEE = .002
def part(a):
    k, RK = a; D = pd.read_pickle(f"{SP}/all/d{k}.pkl"); S = []; now = []; rng = np.random.default_rng(k); ri = RK.index.values
    for t, d in D.items():
        if t not in RK or len(d) < 260: continue
        d = d.astype(float); O, H, L, C = (d[x].values for x in "ohlc"); n = len(C); rk = RK[t].values[np.clip(np.searchsorted(ri, d.index.values, "right") - 1, 0, None)]; big = (rk <= 300) & (d.index >= "2000")
        if not big.any(): continue
        pc = np.r_[C[0], C[:-1]]; tr = np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc))); at = pd.Series(tr).rolling(14).mean().values; ma = d.c.rolling(200).mean().values; m5 = d.c.rolling(5).mean().values; m20 = d.c.rolling(20).mean(); lo = (m20 - 2 * d.c.rolling(20).std(ddof=0)).values; ch = d.c.diff(); u = ch.clip(lower=0).ewm(alpha=.5, adjust=False).mean(); v = (-ch.clip(upper=0)).ewm(alpha=.5, adjust=False).mean(); rs = (100 * u / (u + v)).values; dn = (ch < 0).values; dn3 = dn & np.r_[False, dn[:-1]] & np.r_[False, False, dn[:-2]]; up = big & (C > ma) & (C >= 3)
        for nm, sg, sl, xt in (("가 볼린저", up & (C < lo), "2A", "따라"), ("나 3일하락", up & dn3, "저점", "10"), ("다 RSI2", up & (rs < 10), "2A", "5선"), ("가 아무", up & (rng.random(n) < .03), "2A", "따라"), ("나 아무", up & (rng.random(n) < .03), "저점", "10"), ("다 아무", up & (rng.random(n) < .03), "2A", "5선")):
            if nm[2:] != "아무" and sg[-1]: now.append((nm, t, C[-1], C[-1] - 2 * at[-1] if sl == "2A" else L[-1] - .02 * at[-1], rk[-1]))
            idx = np.flatnonzero(sg); idx = idx[idx < n - 12]
            if not len(idx): continue
            for ent in ("종가", "시가"):
                P = C[idx] if ent == "종가" else O[idx+1]; st = C[idx] - 2 * at[idx] if sl == "2A" else L[idx] - .02 * at[idx]; good = st < P * .9995; ii, P, st = idx[good], P[good], st[good]; s0 = st.copy(); r = np.full(len(ii), np.nan); Q = np.zeros(len(ii), int)
                for q in range(1, 11):
                    b = ii + q; op = np.isnan(r); hit = op & (L[b] <= st); px = st if (q == 1 and ent == "시가") else np.minimum(O[b], st); r[hit] = (px / P - 1)[hit]; Q[hit] = q; op &= ~hit; z = op & ((C[b] > m5[b]) if xt == "5선" else False) if q < 10 else op; r[z] = (C[b] / P - 1)[z]; Q[z] = q
                    if xt == "따라": st = np.maximum(st, L[b])
                busy = -1
                for w, i in enumerate(ii):
                    if i > busy: S.append((nm, ent, t, d.index[i], r[w] - FEE, Q[w], P[w] / s0[w] - 1, rk[i])); busy = i + Q[w]
    return S, now
def g(r): return f"{len(r):5d}번 {(r>0).mean():.0%} {r[r>0].mean()/-r[r<=0].mean():.2f}:1 {r.mean()*100:+.2f}%" if len(r) > 10 else f"{len(r)}번"
if __name__ == "__main__":
    import os
    V = None if os.path.exists(f"{SP}/all/rk.pkl") else pd.concat([pd.DataFrame({t: (d.c * d.v).rolling(20).mean().shift().iloc[::5] for t, d in pd.read_pickle(f"{SP}/all/d{k}.pkl").items()}) for k in range(4)], axis=1).sort_index().ffill(limit=5); RK = pd.read_pickle(f"{SP}/all/rk.pkl")
    with Pool(4) as p: Z = p.map(part, [(k, RK[[c for c in pd.read_pickle(f"{SP}/all/uni.pkl")["T"].tolist()[k::4] if c in RK]]) for k in range(4)])
    A = pd.DataFrame(sum((z[0] for z in Z), []), columns=["k", "ent", "t", "d", "r", "n", "risk", "rk"]); A.to_pickle(f"{SP}/all/big3.pkl")
    for nm in ("가 볼린저", "나 3일하락", "다 RSI2"):
        for ent in ("종가", "시가"):
            x, b = A[(A.k == nm) & (A.ent == ent)], A[(A.k == nm[:2] + "아무") & (A.ent == ent)]; y = x.groupby("d").r.mean(); print(f"■ {nm} {ent}매수", g(x.r), "| 아무 날", g(b.r), f"| t {y.mean()/(y.std()/np.sqrt(len(y))):.1f} 1년 {len(x)/27:.0f}번 최악 {x.r.min():.0%} 손절폭 {x.risk.median():.1%}")
            print("    ", " | ".join(f"{u[:4]}~ {g(x.r[(x.d >= u) & (x.d < v)])} (아무 {b.r[(b.d >= u) & (b.d < v)].mean()*100:+.2f})" for u, v in (("2000", "2013"), ("2013", "2024-12-22"), ("2024-12-22", "2030"))), "| 상위100", g(x.r[x.rk <= 100]))
    cap = pd.read_pickle(f"{SP}/all/uni.pkl").set_index("T").cap / 1e9; print("== 12/21 종가 신호(시총 100억+)"); [print("  ", nm, t, f"{c:.2f} 손절 {s:.2f} ({s/c-1:+.1%}) 시총 {cap.get(t, 0):.0f}B") for nm, t, c, s, k in sorted(sum((z[1] for z in Z), []), key=lambda q: (q[0], -cap.get(q[1], 0))) if cap.get(t, 0) >= 10]
