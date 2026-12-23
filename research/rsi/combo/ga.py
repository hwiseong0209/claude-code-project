"""(가)(라): SOXL 240분 RSI + 짧은 봉 롱 자리"""
import sys; exec(open(sys.argv[1] + "/combo/core.py").read()); sys.path.insert(0, f"{SP}/sig"); import ref as RF; from multiprocessing import Pool
J = globals().get('J_') if 'J_' in globals() else pd.read_pickle(f"{SP}/sig/J.pkl"); STOP = globals().get('STOP_', .2); b, E, base = RF.ref(J, stop=STOP); ZT = J.index.tz_localize(None).values; ZO, ZH, ZL, ZC = (J[k].values for k in "ohlc"); r, c, hd = b.r.values, b.c.values, b.trd.values; en = b.index.values + np.timedelta64(4, "h")
def dets(k): x = pd.concat([q for q in (setups(rs(J, m), m, k) for m in TF) if len(q)]); return x.sort_values("t").reset_index(drop=True)
def fills(x):
    """되돌아와 처음 닿는 1분(대기 = 봉 길이별, 그 전에 손절선 깨지면 무효)"""
    f = []
    for q in x.itertuples():
        a = np.searchsorted(ZT, np.datetime64(q.t)); z = np.searchsorted(ZT, np.datetime64(q.t + pd.Timedelta(minutes=q.m * WAIT[q.m]))); w = np.where(ZL[a:z] <= q.px)[0]; f.append(a + w[0] if len(w) and ZO[a + w[0]] > q.st else -1)
    x["f"] = f; return x[x.f >= 0].sort_values("f").reset_index(drop=True)
def ga(x, ex):
    out, armed, i, n = [], True, 15, len(b); ft = x.f.values; tt = x.t.values; miss = 0
    while i < n:
        if r[i] > 30: armed = True
        if not (armed and hd[i] and r[i] <= 30): i += 1; continue
        s = en[i]; j = i + 1
        while j < n and not (hd[j] and r[j] >= 40): j += 1
        we = en[min(j, n - 1)]; pos = np.searchsorted(ZT, s); got = False; stopd = False
        while True:
            u = np.where((ft >= pos) & (tt >= s))[0]; u = u[ZT[ft[u]] < we]
            if not len(u): break
            q = x.iloc[u[0]]; f = int(q.f); p = min(ZO[f], q.px); got = True; k = np.searchsorted(en, ZT[f], side="right"); g = f; why = None
            while k < n:
                k2 = np.searchsorted(ZT, en[k]); L, H, C_, O_ = ZL[g:k2], ZH[g:k2], ZC[g:k2], ZO[g:k2]
                if ex == "E1": w = np.where(C_ <= p * (1 - STOP))[0]; xp = C_[w[0]] if len(w) else None; hs = w[0] if len(w) else 10**9; ht = 10**9
                else:
                    w = np.where(L <= q.st)[0]; hs = w[0] if len(w) else 10**9; xp = min(O_[w[0]], q.st) if len(w) else None; v = np.where(H[1 if g == f else 0:] >= q.tp)[0]; ht = (v[0] + (1 if g == f else 0)) if len(v) and ex == "E2" else 10**9
                if hs <= ht and hs < 10**9: xx, z, why = xp, g + hs, "손절"; break
                if ht < 10**9: xx, z, why = max(q.tp, O_[ht]), g + ht, "익절"; break
                g = k2
                if ex != "E2" and hd[k] and r[k] >= 40 and c[k] / p - 1 - FEE > 0: xx, z, why = c[k], k2, "매도"; break
                k += 1
            if why is None: xx, z, why = ZC[-1], len(ZC) - 1, "보유"
            out.append((pd.Timestamp(ZT[f]), pd.Timestamp(ZT[min(z, len(ZT) - 1)]), xx / p - 1 - FEE, why, q.m, c[i] / p - 1, b.index[i])); pos = z + 1
            if ex == "E1":
                if why == "손절": stopd = True
                break
        miss += not got; i = max(i + 1, np.searchsorted(en, ZT[min(pos, len(ZT) - 1)]) if got else j); armed = not stopd
    return pd.DataFrame(out, columns="d e r why m better sig".split()), miss
def s(t, R="r"):
    v = t[R]; q = np.cumprod(1 + v.values); dd = (q / np.maximum(1, np.maximum.accumulate(q)) - 1).min(); y = t.d < "2026-01-01"; f = lambda a: f"{a.mean():+.2%}" if len(a) else "-"
    return f"{len(t):3d}번 {(v > 0).mean():4.0%} 평균 {v.mean():+.2%} 이길때 {f(v[v > 0])} 질때 {f(v[v <= 0])} 계좌 {q[-1] - 1:+.0%}/낙폭 {dd:.0%} | 25년 {f(v[y])} 26년 {f(v[~y])}" if len(t) else "0번"
if __name__ == "__main__":
    one = pd.DataFrame([(d, w, x) for d, w, x in E], columns="d w x".split()); print("지금 규칙(반+반)", s(base)); X = {}
    with Pool(4) as p: X = dict(zip("ABCD", p.map(dets, "ABCD")))
    X = {k: fills(v) for k, v in X.items()}; pd.to_pickle(X, f"{SP}/combo/X.pkl")
    # 비교용: 같은 신호에 한 번에 다 사는 것
    full = base.copy(); first = [x for d, w, x in E if w == "1차"]; print("신호 수", len(base))
    for k, nm in zip("ABCD", ("A 확정 모양", "B 느슨한 모양", "C FVG만", "D 오더블럭만")):
        print(f"== {nm}: 2년 전체 닿은 자리 {len(X[k])}")
        for ex in ("E1", "E2", "E3"): t, ms = ga(X[k], ex); t.to_pickle(f"{SP}/combo/ga_{k}{ex}.pkl"); print(f"   {ex}", s(t), f"| 자리 없어 놓친 신호 {ms}", f"신호가보다 싸게 산 정도 {t.better.mean():+.1%}" if len(t) else "")
