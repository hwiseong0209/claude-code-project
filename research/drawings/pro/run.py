"""룩 방식 숫자 그대로 전 종목. 종가 매수 / 다음날 시가 매수. 지금 신호·대기 종목도"""
import sys, warnings, numpy as np, pandas as pd; from multiprocessing import Pool; warnings.filterwarnings("ignore"); SP = sys.argv[1]; FEE = .002; OLD = set(pd.read_pickle(f"{SP}/pro/stk.pkl"))
def ex(O, L, C, e9, i, px, st):
    n = len(C)
    for j in range(i + 1, min(n, i + 120)):
        if L[j] <= st: return min(O[j], st) / px - 1 - FEE, j - i
        if C[j] < e9[j]: return C[j] / px - 1 - FEE, j - i
    j = min(n, i + 120) - 1; return C[j] / px - 1 - FEE, j - i
def part(k):
    D = pd.read_pickle(f"{SP}/all/d{k}.pkl"); S, B, now, wait = [], [], [], []; rng = np.random.default_rng(k)
    for t, d in D.items():
        d = d.astype(float)
        if len(d) < 90: continue
        O, H, L, C = (d[x].values for x in "ohlc"); e = {q: d.c.ewm(span=q, adjust=False).mean().values for q in (9, 21, 50)}; adr = ((d.h / d.l) - 1).rolling(20).mean().shift().values; hi = d.h.rolling(10).max().shift().values; r63 = d.c.pct_change(63).shift().values; dv = (d.c * d.v).rolling(20).mean().shift().values; n = len(C); busy = -1
        up = np.zeros(n, bool); up[70:] = (C[69:-1] > e[50][69:-1]) & (e[9][69:-1] > e[21][69:-1]) & (e[21][69:-1] > e[21][64:-6]); ok = up & (adr > .03) & (dv > 2e7) & (r63 > .3) & (d.index >= "2000") & (np.r_[1, C[:-1]] >= 3)
        for i in np.flatnonzero(ok):
            q = next((q for q in range(1, 11) if H[i-q] == hi[i]), 0); st = L[i] * .999
            sig = 3 <= q <= 7 and L[i] <= e[9][i-1] and L[i] >= e[21][i-1] * .98 and C[i] > O[i] and C[i] > e[9][i] and C[i] / st - 1 <= .03
            if sig and i >= n - 4: now.append((t, d.index[i].strftime("%m-%d"), round(C[i], 2), round(st, 2), round(C[-1], 2), round(e[9][-1], 2), round(L[i+1:].min(), 2) if i < n - 1 else None, round(adr[i], 3)))
            if i >= n - 1: continue
            if sig and i > busy: r, m = ex(O, L, C, e[9], i, C[i], st); ro = ex(O, L, C, e[9], i, O[i+1], st)[0] if O[i+1] > st else np.nan; S.append((t, d.index[i], r, ro, m, C[i] / st - 1, dv[i], adr[i])); busy = i + m
            elif C[i] > e[9][i] and rng.random() < .05: B.append((t, d.index[i], ex(O, L, C, e[9], i, C[i], C[i] * .977)[0], dv[i], adr[i]))
        i = n - 1; r = C[-1] / C[-64] - 1; a = ((d.h / d.l) - 1).tail(20).mean(); v = (d.c * d.v).tail(20).mean(); q = int(np.argmax(H[-10:][::-1]))
        if d.index[-1] == pd.Timestamp("2026-12-21") and C[-1] > e[50][-1] and e[9][-1] > e[21][-1] > e[21][-6] and a > .03 and v > 2e7 and r > .3 and C[-1] >= 3: wait.append((t, C[-1], r, q, e[9][-1], e[21][-1], v / 1e6, a))
    return S, B, now, wait
def g(r): r = r.dropna(); return f"{len(r):5d}번 {(r>0).mean():.0%} {r[r>0].mean()/-r[r<=0].mean():.1f}:1 {r.mean()*100:+.2f}%" if len(r) > 10 else f"{len(r)}번"
if __name__ == "__main__":
    with Pool(4) as p: Z = p.map(part, range(4))
    A = pd.DataFrame(sum((z[0] for z in Z), []), columns=["t", "d", "r", "ro", "m", "risk", "dv", "adr"]); B = pd.DataFrame(sum((z[1] for z in Z), []), columns=["t", "d", "r", "dv", "adr"]); A.to_pickle(f"{SP}/all/luk_all.pkl"); X = A[~A.t.isin(OLD)]; Bx = B[~B.t.isin(OLD)]
    V = pd.concat([pd.DataFrame({t: (d.c * d.v).rolling(20).mean().shift().iloc[::5] for t, d in pd.read_pickle(f"{SP}/all/d{k}.pkl").items()}) for k in range(4)], axis=1).sort_index().ffill(limit=5); RK = V.rank(axis=1, ascending=False); ri = RK.index.values
    def rank(a): p = np.clip(np.searchsorted(ri, a.d.values, "right") - 1, 0, None); c = RK.columns.get_indexer(a.t); return RK.values[p, c]
    A["rk"], B["rk"] = rank(A), rank(B); A.to_pickle(f"{SP}/all/luk_all.pkl"); PR = (("2000", "2030"), ("2000", "2013"), ("2013", "2024-12-22"), ("2024-12-22", "2030"))
    for nm, f in (("새 종목 전부 하루폭4%", lambda a: ~a.t.isin(OLD) & (a.adr > .04)), ("★거래대금 상위300 하루폭4%", lambda a: (a.rk <= 300) & (a.adr > .04)), ("  그중 새 종목", lambda a: (a.rk <= 300) & (a.adr > .04) & ~a.t.isin(OLD)), ("  상위300 하루폭3%", lambda a: a.rk <= 300), ("  상위100 하루폭3%", lambda a: a.rk <= 100), ("  300위 밖 하루폭4%", lambda a: (a.rk > 300) & (a.adr > .04))):
        x, b = A[f(A)], B[f(B)]; print(nm, x.t.nunique(), "종목")
        for u, v in PR: q, w = x[(x.d >= u) & (x.d < v)], b[(b.d >= u) & (b.d < v)]; print("    ", u, "종가", g(q.r), "| 다음날 시가", g(q.ro), "| 아무 날", g(w.r))
        y = x.groupby("d").r.mean(); print("     t", round(y.mean() / (y.std() / np.sqrt(len(y))), 1), "큰 1% 빼면", f"{x.r.sort_values()[:-max(1, len(x)//100)].mean()*100:+.2f}%")
    U = pd.read_pickle(f"{SP}/all/uni.pkl").set_index("T"); cap = U.cap / 1e9
    print("== 최근 4일 신호, 시총 100억+ (종목, 날, 산값, 손절, 지금, 9일선, 그 뒤 최저, 하루폭)"); [print("  ", *z, f"시총 {cap[z[0]]:.0f}B") for z in sum((z[2] for z in Z), []) if cap.get(z[0], 0) >= 10]
    W = sorted([z for z in sum((z[3] for z in Z), []) if cap.get(z[0], 0) >= 10], key=lambda z: -cap[z[0]]); print("== 추세 조건 맞는 대형주", len(W))
    for t, c, r, q, e9, e21, v, a in W: print(f"   {t} 시총 {cap[t]:.0f}B {c:.2f} 3달 {r:+.0%} 고점뒤 {q}일 9일선 {e9:.2f} ({e9/c-1:+.1%}) 21일선x.98 {e21*.98:.2f} 하루폭 {a:.1%} {U.name[t][:30]}")
