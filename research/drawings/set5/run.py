"""주요 지지대 + FVG 롱. 지지대 = (선) 주봉 v5 지지선, (가로) 5년 안 주봉 스윙 고점·저점 3개 이상이 1.5% 안에 모인 가격대.
A = 지지대에 닿은 뒤 생긴 강세 FVG(세 캔들 최저가가 지지대 -2%~+3%, 셋째 종가가 지지대 위)로 되돌아올 때 3분할
B = 전에 생긴(1년 안, 아직 안 메워진) 강세 FVG가 지지대 ±1.5%와 겹친 자리에 위에서 내려올 때 3분할
N = 지지대와 상관없는 FVG(A 조건 아님) / 손절 = 첫 캔들 저점. 익절: 가까운(FVG 뒤 최고가) / 먼(130일 최고가) / 70(가까운 데서 70%, 나머지 평단 손절, 먼 데까지). 전체 돈 기준, 3배, 수수료 뺌"""
import sys, numpy as np, pandas as pd
F = .001
def load(SP, k): return pd.read_pickle(f"{SP}/sf/{k}.pkl")
def supports(W, LN):
    H, L, C = W.h.values, W.l.values, W.c.values; n = len(W); sw = sorted([(i, H[i]) for i in range(4, n-4) if H[i] == H[i-4:i+5].max()] + [(i, L[i]) for i in range(4, n-4) if L[i] == L[i-4:i+5].min()]); out = []
    for t in range(n):
        s = [("선", LN[t][0] * t + LN[t][1])] if LN[t] is not None else []
        ps = np.array([p for i, p in sw if t - 260 <= i <= t - 5]); c = C[t-1] if t else np.nan
        for p in ps[(ps > c * .8) & (ps < c * 1.1)] if len(ps) else []:
            m = ps[np.abs(ps / p - 1) <= .015]
            if len(m) >= 3: s.append(("가로", float(np.median(m))))
        out.append(s)
    return out
def walk(A, k, lv, stop, near, far, mode):
    O, H, L, C, P = A; v, pos, got, w, be = 1.0, [], 0.0, 1.0, False
    for j in range(k, min(len(C), k + 130)):
        lev = lambda q: v * (1 + 3 * (q / P[j] - 1)); new = False
        if not be:
            for m, q in enumerate(lv):
                if len(pos) == m and L[j] <= q:
                    px = min(O[j], q)
                    if px <= stop: return None
                    pos.append((lev(px), px)); new = True
        pn = lambda q: w * sum(lev(q) * (1 - F) / (p * (1 + F)) - 1 for p, _ in pos) / len(lv); s = max(stop, np.mean([x for _, x in pos])) if be else stop
        if L[j] <= s: return got + pn(s if new else min(O[j], s)), j, len(pos)
        if not new:
            tp = near if mode == "가까운" or (mode == "70" and not be) else far
            if H[j] >= tp:
                if mode == "70" and not be and far > near * 1.005: a = pn(max(O[j], tp)); got += .7 * a; w = .3; be = True
                else: return got + pn(max(O[j], tp)), j, len(pos)
        v = lev(C[j])
    return got + w * sum(v * (1 - F) / (p * (1 + F)) - 1 for p, _ in pos) / len(lv), j, len(pos)
def signals(D, W, S, kind, mn=.005):
    h, l, c = W.h.values, W.l.values, W.c.values; ix = D.index; L, H = D.l.values, D.h.values; out = []
    for i in range(60, len(W) - 1):
        top, bot = l[i+1], h[i-1]
        if top / bot - 1 <= mn: continue
        lo = l[i-1:i+2].min(); hit = [s for s in S[i+1] if s[1] * .98 <= lo <= s[1] * 1.03 and c[i+1] > s[1]]; a = ix.searchsorted(W.index[i+1], side="right")
        if kind in ("A", "N"):
            if bool(hit) != (kind == "A"): continue
            k = next((j for j in range(a, min(len(D), a + 65)) if L[j] <= top), None)
            if k is not None: out.append((k, top, bot, l[i-1], i, hit))
        else:
            for t in range(i + 6, min(len(W), i + 53)):                            # t주에 처음 되돌아옴
                if l[t] > top: continue
                o = [s for s in S[t] if bot * .985 <= s[1] <= top * 1.015]
                if o: b = ix.searchsorted(W.index[t-1], side="right"); k = next((j for j in range(b, min(len(D), b + 6)) if L[j] <= top), None); out.append((k, top, bot, l[i-1], i, o)) if k else None
                break
    return sorted(out)
def trades(D, W, S, kind, seed=1, stopmode="첫캔들"):
    A = [D[k].values for k in "ohlc"] + [D.c.shift(1).values]; O, H, L, C, P = A; rng = np.random.default_rng(seed); out = []; last = -1; a0 = D.index
    for k, top, bot, st, i, hit in signals(D, W, S, kind):
        if k <= last or k < 300: continue
        f = a0.searchsorted(W.index[i-1], side="right"); near = H[f:k+1].max(); far = max(near, H[max(0, k-130):k+1].max()); st = st if stopmode == "첫캔들" else bot * .98; r = dict(d=a0[k], i=i, k=k, top=top, bot=bot, st=st, near=near, far=far, sup=hit[0] if hit else None, dn=1 - st / top)
        for m in ("가까운", "먼", "70"):
            z = walk(A, k, [top, (top + bot) / 2, bot], st, near, far, m)
            if z is None: break
            r[m] = z[0]; r["n"] = z[2]
            if m == "먼": last = z[1]; r["j"] = z[1]
        if "70" not in r: continue
        for m, tp in (("가까운", near), ("먼", far)):
            q = []
            lo_, hi_ = max(2, k - 500), min(len(C) - 135, k + 500)
            for b in rng.integers(lo_, hi_, 20) if hi_ > lo_ else []: q.append(walk(A, b + 1, [1e9], C[b] * st / top, C[b] * tp / top, C[b] * tp / top, m)[0]) if min(O[b+1], 1e9) > C[b] * st / top else None
            r["r" + m] = np.mean(q) if q else np.nan; r["w" + m] = np.mean(np.array(q) > 0) if q else np.nan
        out.append(r)
    return pd.DataFrame(out)
def line(nm, x):
    if len(x) < 3: return f"{nm}: {len(x)}번"
    f = lambda m: f"{(x[m]>0).mean():.0%} {x[m].mean()*100:+.1f} (최고2제외 {x[m].sort_values()[:-2].mean()*100:+.1f})"
    return f"{nm}: {len(x)}번 | 가까운 {f('가까운')} / 아무날 {x['w가까운'].mean():.0%} {x['r가까운'].mean()*100:+.1f} | 먼 {f('먼')} / 아무날 {x['w먼'].mean():.0%} {x['r먼'].mean()*100:+.1f} | 70 {f('70')} | 손절폭 {x.dn.median():.1%} 최악 {x['먼'].min()*100:.0f}"
if __name__ == "__main__":
    SP = sys.argv[1]; T = {}
    for k in ("IXIC", "GSPC", "DJI", "RUT", "SOX"):
        D, W, LN = load(SP, k); S = supports(W, LN)
        for kind in "ABN": x = trades(D, W, S, kind); x["t"] = k; T[(k, kind)] = x
    pd.to_pickle(T, f"{SP}/sf/T.pkl")
    for kind, nm in (("A", "지지대에서 생긴 FVG"), ("B", "지지대와 겹친 옛 FVG"), ("N", "지지대 아닌 FVG")):
        n = T[("IXIC", kind)]; o = pd.concat([T[(k, kind)] for k in ("GSPC", "DJI", "RUT", "SOX")]); print("==", nm)
        for lab, x in (("나스닥 2000~", n[n.d >= "2000"]), ("나스닥 2013~", n[n.d >= "2013"]), ("나스닥 ~99", n[n.d < "2000"]), ("미국4 2000~", o[o.d >= "2000"]), ("미국4 2013~", o[o.d >= "2013"])): print(line(lab, x))
        al = pd.concat([n, o]); al = al[al.d >= "2000"]
        if kind != "N":
            for t in ("선", "가로"): print(line(f"  5개 합 2000~, {t}만", al[al["sup"].map(lambda s: s[0] == t)]))
