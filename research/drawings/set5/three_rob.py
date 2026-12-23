import sys, numpy as np, pandas as pd
SP, mode = sys.argv[1], sys.argv[2]; sys.path.insert(0, f"{SP}/sf"); import three as T; R = T.R; KS = ("IXIC", "GSPC", "DJI", "RUT", "SOX")
def go(k, look=104, tol=.015, w=4, win=130, tps=(.05, .10, .15, .20, 9), start="2000", stop="첫", pl="bk", lim=130):
    D, W, _ = R.load(SP, k); D = D[D.index >= "1985"]; W = W[W.index >= "1985"]; A = [D[c].values for c in "ohlc"] + [D.c.shift(1).values]; O, H, L, C, P = A; ix = D.index; rng = np.random.default_rng(3); n = len(C); up = C > D.c.rolling(250).mean().values; out = []; last = -1
    for s in T.find(W, 1, look, w, tol):
        i = s["i"]
        if not s[pl] or W.index[i] < pd.Timestamp(start): continue
        top, bot = s["top"], s["bot"]; st = s["st"] if stop == "첫" else bot * .98; a = ix.searchsorted(W.index[i+1], side="right"); j = next((x for x in range(a, min(n, a + win)) if L[x] <= top), None)
        if j is None or j <= last or j + 5 > n: continue
        lv = [top, (top + bot) / 2, bot]; r = dict(k=k, d=ix[j], w=W.index[i], three=s["three"], side=s["side"], dn=1 - st / top); lo, hi = max(260, j - 500), min(n - lim - 2, j + 500); q = np.arange(lo, hi) if hi > lo else np.array([], int); q = q[up[q]]; q = rng.choice(q, min(20, len(q)), replace=False) if len(q) else q; ok = True
        for t in tps:
            z = T.walk(A, j, lv, st, top * (1 + t), 1, lim)
            if z is None: ok = False; break
            r[t] = z[0]; v = [T.walk(A, m + 1, [None] + [x * C[m] / top for x in lv[1:]], st * C[m] / top, C[m] * (1 + t), 1, lim) for m in q]; v = [x[0] for x in v if x]; r[f"r{t}"] = np.mean(v) if v else np.nan
            if t == .10: last = z[1]; r["end"] = ix[z[1]]
        if ok: out.append(r)
    return pd.DataFrame(out)
def allk(**kw): return pd.concat([go(k, **kw) for k in KS]).reset_index(drop=True)
def t_(y, t): q = y.sort_values("d"); g = (q.d.diff().dt.days > 28).cumsum().values; c = (q[t] - q[f"r{t}"]).groupby(g).mean(); return f"묶어서 {len(c)}번 차 {c.mean()*100:+.1f} t {c.mean()/c.std()*len(c)**.5:.1f}"
def s(y, t=.10): return f"{len(y)}번 {(y[t]>0).mean():.0%} {y[t].mean()*100:+.1f} (아무 날 {y[f'r{t}'].mean()*100:+.1f})" if len(y) else "0번"
if mode == "a":
    x = allk(); x.to_pickle(f"{SP}/sf/three_rob.pkl"); y = x[x.three]; print("기본 양3", s(y), t_(y, .10), "| 아님", s(x[~x.three])); print("  지수별", {k: s(z) for k, z in y.groupby("k")}); print("  2000~12", s(y[y.d < "2013"]), "| 2013~", s(y[y.d >= "2013"]), "| 최고 3개 빼면", f"{y[.10].sort_values()[:-3].mean()*100:+.1f}", "| 익", f"{y[y[.1]>0][.1].mean()*100:+.1f}", "손", f"{y[y[.1]<=0][.1].mean()*100:+.1f}", "최악", f"{y[.1].min()*100:.0f}", "손절폭", f"{y.dn.median():.1%}")
    for t in (.05, .15, .20, 9): print("  익절", t, s(y, t), t_(y, t))
    print("  나스닥 목록", [(r.w.date().isoformat(), r.d.date().isoformat(), f"{r[5]*100:+.0f}" if False else f"{getattr(r, '_8', 0)}") for r in y[y.k == "IXIC"].itertuples()][:0]); print(y[y.k == "IXIC"][["w", "d", "end", "side", .10]].round(2).to_string())
if mode == "b":
    for kw in (dict(tol=.01), dict(tol=.03), dict(look=52), dict(look=156)): x = allk(**kw); print(kw, "양3", s(x[x.three]), t_(x[x.three], .10), "| 아님", s(x[~x.three]))
if mode == "c":
    for kw in (dict(w=2), dict(w=6), dict(stop="2%"), dict(win=65)): x = allk(**kw); print(kw, "양3", s(x[x.three]), t_(x[x.three], .10), "| 아님", s(x[~x.three]))
if mode == "d":
    x = pd.concat([go(k, start="1986") for k in KS]); x = x[x.d < "2000"]; print("86~99 양3", s(x[x.three]), "| 아님", s(x[~x.three])); x = allk(pl="ov"); y = x[x.three]; print("겹침 양3", s(y), t_(y, .10), "| 아님", s(x[~x.three]))
if mode == "e":
    for k in KS:
        D, W, _ = R.load(SP, k); L = D.l
        for z in T.find(W[W.index >= "1997"], 1, 104, 4, .015):
            B = W[W.index >= "1997"]; d = B.index[z["i"]]
            if (z["bk"] or z["ov"]) and d >= pd.Timestamp("2026-03-01"): a = L[L.index > B.index[z["i"]+1]]; hit = a.index[a <= z["top"]]; brk = a.index[a <= z["st"]]; print(k, d.date(), "돌파" if z["bk"] else "겹침", "양3" if z["three"] else "아님", f"양옆 {z['side']:.0%}", f"FVG {z['bot']:,.0f}~{z['top']:,.0f} 손절 {z['st']:,.0f}", "닿음", hit[0].date() if len(hit) else None, "깨짐", brk[0].date() if len(brk) else None, "지금", round(D.c.iloc[-1]), D.index[-1].date())
