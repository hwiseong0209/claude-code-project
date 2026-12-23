"""(다) 기법 그대로(손절 = 깊은 저점, 익절 2배)에 RSI 조건만. 28종목"""
import sys; SP = sys.argv[1]; import numpy as np, pandas as pd; from multiprocessing import Pool
A = "SOXL SOXX NVDA AMD AVGO QQQ MU SNDK SMH TSM INTC MRVL LRCX AMAT KLAC ARM QCOM ASML TSLA XLK SPY AAPL MSFT META AMZN GOOGL PLTR NFLX".split()
def job(t):
    G = {"__name__": "x"}
    if t != "SOXL":
        sys.path.insert(0, f"{SP}/day"); import pipe as P
        z = P.clean(P.load(t, {}))[0][["o", "h", "l", "c"]]; G |= {"J_": z[z.index.weekday < 5].assign(v=1.), "STOP_": .1}
    exec(open(f"{SP}/combo/ga.py").read().split("if __name__")[0], G); ZT, ZO, ZH, ZL, ZC, en, r = (G[k] for k in ("ZT", "ZO", "ZH", "ZL", "ZC", "en", "r")); N = len(ZT); rk = np.searchsorted(en, ZT, side="right") - 1; R4 = np.where(rk >= 0, r[np.maximum(rk, 0)], np.nan); rng = np.random.default_rng(4); out = []
    def tr(f, p, st, tp):
        z = min(N, f + (2000 if t != "SOXL" else 10000)); w = np.where(ZL[f:z] <= st)[0]; v = np.where(ZH[f+1:z] >= tp)[0]; a = w[0] if len(w) else 10**9; g = v[0] + 1 if len(v) else 10**9
        if a <= g and a < 10**9: return min(ZO[f + a], st) if a else st, f + a
        if g < 10**9: return max(tp, ZO[f + g]), f + g
        return ZC[z - 1], z - 1
    pool = {q: np.where(R4 <= q)[0] for q in (30, 35, 40, 101)}
    for k in "ABCD":
        x = [q for q in (G["setups"](G["rs"](G["J"], m), m, k) for m in (5, 10, 15, 30, 60)) if len(q)]
        if not x: continue
        x = pd.concat(x).sort_values("t").reset_index(drop=True)
        if not len(x): continue
        x = G["fills"](x); last = -1
        for q in x.itertuples():
            f = int(q.f)
            if f <= last or f >= N - 2: continue
            p = min(ZO[f], q.px); xx, e = tr(f, p, q.st, q.tp); last = e; lv = next(u for u in (30, 35, 40, 101) if not R4[f] > u); po = pool[lv]; rr = []
            for g in rng.choice(po[po < N - 2], 6) if (po < N - 2).any() else []: s_ = ZO[g] / p; rr.append(tr(g, ZO[g], q.st * s_, q.tp * s_)[0] / ZO[g] - 1.002)
            out.append((t, k, q.m, ZT[f], xx / p - 1.002, np.mean(rr) if rr else np.nan, R4[f], q.lowr))
    return pd.DataFrame(out, columns="tk k m d r rr r4 lowr".split())
if __name__ == "__main__":
    with Pool(4) as p: y = pd.concat(p.map(job, A, chunksize=1)).reset_index(drop=True)
    y.to_pickle(f"{SP}/combo/da.pkl"); g = lambda v: f"{len(v):5d}번 승 {(v.r > 0).mean():.0%} 손익비 {v.r[v.r > 0].mean() / -v.r[v.r <= 0].mean():.1f} 평균 {v.r.mean():+.2%} (아무 때 {v.rr.mean():+.2%})" if len(v) > 1 else f"{len(v)}번"
    for k, nm in zip("ABCD", ("A 확정 모양", "B 느슨한 모양", "C FVG만", "D 오더블럭만")):
        v = y[y.k == k]; print(nm); [print(f"   {l:18s} {g(v[m])}") for l, m in (("RSI 안 봄", v.r > -9), ("240분 RSI 30 이하", v.r4 <= 30), ("35 이하", v.r4 <= 35), ("40 이하", v.r4 <= 40), ("같은 봉 RSI 30 이하", v.lowr <= 30), ("둘 다(40 & 30)", (v.r4 <= 40) & (v.lowr <= 30)))]
    v = y[y.tk == "SOXL"]; print("SOXL만"); [print("  ", k, l, g(v[(v.k == k) & m])) for k in "ABCD" for l, m in (("전부", v.r > -9), ("RSI<=35", v.r4 <= 35), ("같은 봉 RSI<=30", v.lowr <= 30))]
