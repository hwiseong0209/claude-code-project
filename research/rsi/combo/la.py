"""(라) 1차 절반은 RSI 그대로, 추매 절반만 오더블럭/FVG 자리(1차보다 싸야). (나) 신호 때 큰 봉 롱 자리 안에 있을 때만"""
import sys; src = open(sys.argv[1] + "/combo/ga.py").read(); exec(src.split('if __name__')[0])
def la(x, mode, need=0.):
    T, i, armed, n = [], 15, True, len(b)
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and hd[i] and r[i] <= 30): i += 1; continue
        P = [c[i]]; g = np.searchsorted(ZT, en[i]); j = i; seen = False; why = None
        q = x[(x.t.values >= en[i]) & (x.f.values >= g) & (np.minimum(x.px.values, 1e9) < P[0] * (1 - need))] if x is not None else None; ff = int(q.f.iloc[0]) if q is not None and len(q) else 10**9; fp = min(ZO[ff], q.px.iloc[0]) if ff < 10**9 else None
        while j + 1 < n:
            j += 1; k2 = np.searchsorted(ZT, en[j]); w = np.where(ZC[g:k2] <= P[0] * .8)[0]; sg = g + w[0] if len(w) else 10**9
            if "zone" in mode and len(P) == 1 and ff < k2 and ff < sg: P.append(fp)
            if sg < 10**9: xx = ZC[sg]; why = "손절"; break
            g = k2
            if hd[j]:
                av = len(P) / sum(1 / p for p in P)
                if r[j] >= 40 and c[j] / av - 1 - FEE > 0: xx = c[j]; why = "매도"; break
                if "rsi" in mode and not seen and len(P) == 1 and c[j] < b.o.values[j] and r[j] <= 26 and r[j] < r[i] and c[j] < P[0]: P.append(c[j])
                seen = True
        if why is None: xx = c[-1]
        T.append((b.index[i], b.index[j], sum(.5 * (xx / p - 1 - FEE) for p in P), len(P), why)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d e r n why".split())
def dm(t, tgt=.18):
    """낙폭을 지금 규칙과 같게 맞춘 계좌"""
    lo, hi = 0, 4
    for _ in range(40):
        k = (lo + hi) / 2; q = np.cumprod(1 + k * t.r.values); d = -(q / np.maximum(1, np.maximum.accumulate(q)) - 1).min(); lo, hi = (k, hi) if d < tgt else (lo, k)
    return f"낙폭 {tgt:.0%} 맞춤 계좌 {np.prod(1 + lo * t.r) - 1:+.0%}"
X = pd.read_pickle(f"{SP}/combo/X.pkl"); print("지금 규칙          ", s(la(None, "rsi")), dm(la(None, "rsi"))); print("추매 없음          ", s(la(None, "")), dm(la(None, "")))
for k, nm in (("D", "오더블럭"), ("C", "FVG")):
    for need in (0., .05): t = la(X[k], "zone", need); print(f"추매만 {nm}({need:.0%}+ 싸게)", s(t), "추매", (t.n == 2).sum(), dm(t)); 
    t = la(X[k], "zone rsi"); print(f"추매 RSI 또는 {nm}   ", s(t), "추매", (t.n == 2).sum(), dm(t))
# (나)
Z = []
for m in (60, 240, 1440):
    for k in "BCD":
        q = setups(rs(J, m), m, k)
        if len(q): Z.append(q.assign(k=k))
Z = pd.concat(Z).reset_index(drop=True); ZL_ = pd.Series(ZL); full = la(None, "rsi"); full["one"] = [np.nan] * len(full); hit = {k: [] for k in ("BCD", "C", "D", "B")}
for d in full.d:
    e = np.datetime64(d + pd.Timedelta(hours=4)); ei = np.searchsorted(ZT, e); P = c[b.index.get_loc(d)]; q = Z[(Z.t.values < e) & (Z.px >= P * .995) & (Z.st <= P)]; ok = []
    for z in q.itertuples():
        a = np.searchsorted(ZT, np.datetime64(z.t)); w = np.where(ZL[a:ei] <= z.px)[0]
        if len(w) and ZL[a:ei].min() > z.st and ZT[a + w[0]] >= e - np.timedelta64(24, "h"): ok.append(z.k)
    for h in hit: hit[h].append(any(o in h for o in ok))
for h, nm in (("BCD", "아무 자리나"), ("C", "FVG 안"), ("D", "오더블럭 안"), ("B", "둘 겹친 곳")): m = np.array(hit[h]); m.any() and print(f"(나) {nm}: 자리 안", s(full[m]), "\n         자리 밖", s(full[~m]))
