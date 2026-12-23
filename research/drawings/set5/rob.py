"""지지대 FVG 견고성: 기준을 바꿔가며. 비교 = 아무 날에 같은 간격으로 3분할, 같은 손절·익절 폭 (돈 들어간 정도까지 맞춤)"""
import sys, numpy as np, pandas as pd
SP, part = sys.argv[1], sys.argv[2]; sys.path.insert(0, f"{SP}/sf"); import run as R
KS = ("IXIC", "GSPC", "DJI", "RUT", "SOX"); DT = {k: R.load(SP, k) for k in KS}
def sup(W, LN, tol, nt, kind, only):
    H, L, C = W.h.values, W.l.values, W.c.values; n = len(W); out = [[] for _ in range(n)]
    hi = [(i, H[i]) for i in range(4, n-4) if H[i] == H[i-4:i+5].max()]; lo = [(i, L[i]) for i in range(4, n-4) if L[i] == L[i-4:i+5].min()]; sw = sorted({"둘": hi + lo, "저점": lo, "고점": hi}[only])
    for t in range(1, n):
        if kind in ("선", "모두", "겹침") and LN[t-1] is not None: out[t].append(("선", LN[t-1][0] * t + LN[t-1][1]))
        if kind == "선": continue
        ps = np.array([p for i, p in sw if t - 260 <= i <= t - 5]); c = C[t-1]
        for p in ps[(ps > c * .8) & (ps < c * 1.1)] if len(ps) else []:
            m = ps[np.abs(ps / p - 1) <= tol]
            if len(m) >= nt: out[t].append(("가로", float(np.median(m))))
        if kind == "겹침": a = [s for s in out[t] if s[0] == "선"]; b = [s for s in out[t] if s[0] == "가로"]; out[t] = [s for s in b if a and abs(s[1] / a[0][1] - 1) <= .03]
    return out
def tr(k, S, kind="A", stop="첫캔들"):
    D, W, LN = DT[k]; A = [D[c].values for c in "ohlc"] + [D.c.shift(1).values]; O, H, L, C, P = A; rng = np.random.default_rng(3); out = []; last = -1; ix = D.index
    for a, top, bot, st, i, hit in R.signals(D, W, S, kind):
        if a <= last or a < 300 or ix[a] < pd.Timestamp("1990"): continue
        f = ix.searchsorted(W.index[i-1], side="right"); near = H[f:a+1].max(); far = max(near, H[max(0, a-130):a+1].max()); st = st if stop == "첫캔들" else bot * .98; lv = [top, (top + bot) / 2, bot]; r = dict(d=ix[a], t=k, i=i, k=a, top=top, bot=bot, st=st, near=near, far=far, sup=hit[0] if hit else None)
        z = R.walk(A, a, lv, st, near, far, "가까운"); y = R.walk(A, a, lv, st, near, far, "먼")
        if z is None or y is None: continue
        r["가까운"], r["먼"], r["n"], last = z[0], y[0], y[2], y[1]; g = {"가까운": [], "먼": []}; lo_, hi_ = max(2, a - 500), min(len(C) - 135, a + 500)
        for b in rng.integers(lo_, hi_, 20) if hi_ > lo_ else []:
            q = C[b] / top
            for m in g:
                w = R.walk(A, b + 1, [1e9] + [x * q for x in lv[1:]], st * q, near * q, far * q, m)
                if w: g[m].append(w[0])
        for m in g: r["r" + m] = np.mean(g[m]) if g[m] else np.nan; r["w" + m] = np.mean(np.array(g[m]) > 0) if g[m] else np.nan
        out.append(r)
    return pd.DataFrame(out)
def show(nm, x):
    x = x[x.d >= "2000"]; s = f"{nm}: {len(x)}번"
    if len(x) < 5: return s
    for m in ("가까운", "먼"): s += f" | {m} {(x[m]>0).mean():.0%} {x[m].mean()*100:+.1f} (제외2 {x[m].sort_values()[:-2].mean()*100:+.1f}) 아무날 {x['w'+m].mean():.0%} {x['r'+m].mean()*100:+.1f}"
    return s
def allk(S, **kw): return pd.concat([tr(k, S[k], **kw) for k in KS])
mk = lambda tol, nt, kind, only: {k: sup(DT[k][1], DT[k][2], tol, nt, kind, only) for k in KS}
if part == "0":
    x = allk(mk(.015, 3, "가로", "둘")); pd.to_pickle(x, f"{SP}/sf/base.pkl"); print(show("기본(가로 3번, 1.5%)", x))
    for k in KS: print(show("   " + k, x[x.t == k]))
    print(show("   2013~", x[x.d >= "2013"])); print(show("   2000~2012", x[x.d < "2013"])); o = x[x.d < "2000"]; print("   90~99", len(o), f"가까운 {(o['가까운']>0).mean():.0%} {o['가까운'].mean()*100:+.1f} 아무날 {o['r가까운'].mean()*100:+.1f} 먼 {o['먼'].mean()*100:+.1f} 아무날 {o['r먼'].mean()*100:+.1f}")
    y = x[x.d >= "2000"].sort_values("d"); g = (y.d.diff().dt.days > 21).cumsum(); c = y.groupby(g.values)[["가까운", "r가까운", "먼", "r먼"]].mean(); print("   같은 시기 묶으면", len(c), "번", (c * 100).mean().round(1).to_dict(), "차이 t", {m: round(((c[m] - c["r" + m]).mean() / (c[m] - c["r" + m]).std() * len(c) ** .5), 2) for m in ("가까운", "먼")})
    print(show("기본, 2% 손절", allk(mk(.015, 3, "가로", "둘"), stop="2%")))
if part == "1":
    for tol, nt in ((.01, 3), (.02, 3), (.015, 2), (.015, 4), (.02, 5)): print(show(f"가로 {nt}번 {tol:.1%}", allk(mk(tol, nt, "가로", "둘"))))
if part == "2":
    for only in ("저점", "고점"): print(show(f"가로 {only}만 3번 2%", allk(mk(.02, 3, "가로", only))))
    print(show("선만", allk(mk(.015, 3, "선", "둘")))); print(show("선+가로 겹침(3% 안)", allk(mk(.015, 3, "겹침", "둘"))))
if part == "3":
    print(show("옛 FVG, 가로", allk(mk(.015, 3, "가로", "둘"), kind="B"))); print(show("옛 FVG, 선", allk(mk(.015, 3, "선", "둘"), kind="B"))); print(show("지지대 아닌 FVG", allk(mk(.015, 3, "모두", "둘"), kind="N")))
def full(nm, x):
    print(show(nm, x)); y = x[x.d >= "2000"].sort_values("d"); print(show("   2000~2012", x[x.d < "2013"]), "\n" + show("   2013~", x[x.d >= "2013"])); g = (y.d.diff().dt.days > 21).cumsum(); c = y.groupby(g.values)[["가까운", "r가까운"]].mean(); dd = c["가까운"] - c["r가까운"]; print(f"   묶으면 {len(c)}번 {c['가까운'].mean()*100:+.1f} vs {c['r가까운'].mean()*100:+.1f} t {dd.mean()/dd.std()*len(c)**.5:.2f} |", " ".join(f"{k} {len(z)}번 {z['가까운'].mean()*100:+.1f}/{z['r가까운'].mean()*100:+.1f}" for k, z in y.groupby("t")))
if part == "4": full("옛 FVG 가로 3번 1.5%", allk(mk(.015, 3, "가로", "둘"), kind="B"))
if part == "5":
    for tol, nt in ((.01, 3), (.02, 3), (.015, 2)): full(f"옛 FVG 가로 {nt}번 {tol:.1%}", allk(mk(tol, nt, "가로", "둘"), kind="B"))
if part == "6":
    for tol, nt in ((.015, 4), (.02, 5)): full(f"옛 FVG 가로 {nt}번 {tol:.1%}", allk(mk(tol, nt, "가로", "둘"), kind="B"))
    full("옛 FVG 가로 3번 1.5% 손절 2%", allk(mk(.015, 3, "가로", "둘"), kind="B", stop="2%"))
