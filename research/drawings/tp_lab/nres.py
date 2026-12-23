"""n차 저항 (12/22). 저항선 묶음 = 깨진 지지선 여러 개(앵커마다 하나, 꼬리끼리) + 최고점에서 내려오는 선(flip4).
지지선: 앵커=v5 큰 스윙 저점(안 깨진 것), 닿은 점=확정 스윙 저점(안 깨진 것) 중 기울기 최소. 주봉 종가 선-1% 밑이면 깨짐 → LIFE주 동안 저항, 주봉 종가 선+1% 위면 끝.
에피소드: 가장 낮은 저항(1차)보다 6% 밑에 있다가 -3% 안으로 올라오면 시작. 그때 위에 있는 저항을 낮은 순서로 1차,2차,3차(1.5% 안은 하나로)."""
import sys, importlib.util, numpy as np, pandas as pd
SP, LIFE = sys.argv[1], int(sys.argv[2]); FEE = 0.001; PA, PT, DD, LOOK = 8, 4, 0.10, 260
D0 = pd.read_pickle(f"{SP}/tl/ixic_now.pkl"); W = D0.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
wL, wH, wC = W.l.values, W.h.values, W.c.values; n = len(W)
src = open(f"{SP}/tp/flip4.py").read(); ns = {"np": np}; exec(src[src.index("def top_lines(W"):src.index("SP = sys.argv[1]; FEE")], ns); TOP = ns["top_lines"](W, 0.10, 0.05)
pa = [i for i in range(PA, n - PA) if wL[i] == wL[i-PA:i+PA+1].min() and wL[i] <= wH[max(0, i-52):i+1].max() * (1 - DD)]
pt = np.array([i for i in range(PT, n - PT) if wL[i] == wL[i-PT:i+PT+1].min()])
act = [[] for _ in range(n + 1)]                       # 주 t에 쓸 수 있는 저항선 (t-1 주까지의 정보만)
for a in pa:
    prev = None
    for t in range(a + PA + 2, min(n, a + LOOK) + 1):
        if prev is not None and wC[t-1] < (prev[0] * (t-1) + prev[1]) * .99:      # 지난주 종가로 깨짐
            m, c = prev[:2]
            for u in range(t, min(n, t + LIFE) + (1 if t + LIFE >= n else 0)):
                if u > t and wC[u-1] > (m * (u-1) + c) * 1.01: break
                if u <= n: act[u].append((m, c, "깨진", a, prev[2]))
            prev = None
        if wL[a+1:t].min() < wL[a]: break
        ps = [p for p in pt[(pt > a) & (pt + PT <= t - 1) & (wL[pt] > wL[a])] if wL[p+1:t].min() >= wL[p]]
        if not ps: prev = None; continue
        ps = np.array(ps); sl = (wL[ps] - wL[a]) / (ps - a); k = int(np.argmin(sl)); m = sl[k]; c = wL[a] - m * a; sg = np.arange(ps[k] + 1, t)
        prev = None if (wC[sg] < (m * sg + c) * .99).any() else (m, c, int(ps[k]))
for t in range(n):
    if TOP[t]: act[t].append((TOP[t][0], TOP[t][1], "내려오는", TOP[t][2], TOP[t][3]))
D = D0["1986-01-01":]; O, H, L, C = (D[z].values for z in "ohlc"); pc = np.r_[np.nan, C[:-1]]; ret = np.nan_to_num(C / pc - 1); N = len(D); dates = D.index
TQ = np.cumprod(1 + 3 * ret - .01 / 252) * 100; SQ = np.cumprod(1 - 3 * ret - .01 / 252) * 100; wk = W.index.searchsorted(dates)
val = lambda r, i: r[0] * (wk[i] + (dates[i] - W.index[wk[i]]).days / 7) + r[1]
net = lambda p, q: q * (1 - FEE) / (p * (1 + FEE)) - 1
sqx = lambda i, x: SQ[i-1] * (1 - 3 * (x / pc[i] - 1)); tqx = lambda i, x: TQ[i-1] * (1 + 3 * (x / pc[i] - 1))
def levels(i):
    v = sorted(((val(r, i), r) for r in act[min(wk[i], n)]), key=lambda z: z[0]); return v
def stack(v, base):
    out = []
    for x, r in v:
        if x < base: continue
        if not out or x > out[-1][0] * 1.015: out.append((x, r))
    return out
eps, i, arm = [], 260, None
while i < N:
    v = levels(i); up = [z for z in v if z[0] > C[i-1] * .99]
    if not up: i += 1; arm = None; continue
    lo, r1 = up[0]
    if C[i-1] <= lo * .94: arm = r1[:2]
    if arm is not None and H[i] >= lo * .97 and C[i-1] <= lo * 1.0:
        eps.append((i, stack(v, lo * .999))); arm = None; j = i
        while j < N - 1 and not (C[j] <= val(r1, j) * .94 or C[j] > val(r1, j) * 1.03): j += 1
        i = j + 1; continue
    i += 1
def first5(i, b, thr=.05):
    for j in range(i, min(N, i + 66)):
        if j > i and H[j] >= b * (1 + thr) and L[j] <= b * (1 - thr): return "상승"
        if H[j] >= b * (1 + thr): return "상승"
        if (L[j] if j > i else C[j]) <= b * (1 - thr): return "하락"
    return "없음"
rows = []
for i0, st in eps:
    for k, (x, r) in enumerate(st[:4]):
        for i in range(i0, min(N, i0 + 130)):
            if H[i] >= val(r, i): rows.append((dates[i0], k + 1, dates[i], max(O[i], val(r, i)), first5(i, max(O[i], val(r, i))), r[2])); break
T = pd.DataFrame(rows, columns=["ep", "k", "d", "px", "res", "kind"])
def trade(i0, st, mode):
    """mode: 단일 / n차 / 5대5. 숏 익절 = 하락 1~2일, 돌파 = 선 닿는 즉시(장중), 롱 손절 = 돌파선 값 -1% 고정, 롱 목표 = 전고점(n차는 다음 저항)"""
    pnl, lv, k, i, log = 0.0, [r for _, r in st], 0, i0, []; hi = H[max(0, i0 - 130):i0].max()
    if mode == "5대5" and len(lv) > 1 and st[1][0] <= st[0][0] * 1.10: grp = [lv[0], lv[1]]
    else: grp = None
    while True:
        # 숏
        wgt = .5 if grp else 1.0; pos, b, brk = {}, None, None; tg = [(z, f, wgt / 3) for z, f in enumerate((.97, .985, 1.0))]; r = lv[k]; last = grp[1] if grp else r; closed = False
        for j in range(i, min(N, i0 + 260)):
            v = val(r, j)
            if b is None and not closed:
                for z, f, w in tg:
                    if z not in pos and H[j] >= v * f and (j > i or k == 0 or f == 1.0): x = max(O[j], v * f); pos[z] = [sqx(j, x), w, j]
                if grp and 9 not in pos and H[j] >= val(last, j): pos[9] = [sqx(j, max(O[j], val(last, j))), .5, j]
            vb = val(last, j)
            if H[j] > vb * 1.0005 and (j > i0 or H[j] > vb):
                x = max(O[j], vb); pnl += sum(w * (net(p, sqx(j, x)) if b is None else 0.5 * net(p, sqx(j, x))) for p, w, _ in pos.values()) if not closed else 0; brk = (j, x); break
            if not closed:
                if b is not None: pnl += sum(w * .5 * net(p, SQ[j]) for p, w, _ in pos.values()); closed = True
                elif pos and C[j] < pc[j] and j > min(q[2] for q in pos.values()): b = j; pnl += sum(w * .5 * net(p, SQ[j]) for p, w, _ in pos.values())
            if closed and C[j] <= v * .94: return pnl, log
        if brk is None:
            if not closed: pnl += sum(w * (net(p, SQ[j]) if b is None else .5 * net(p, SQ[j])) for p, w, _ in pos.values())
            return pnl, log
        # 롱
        j, x = brk; stop = val(last, j) * .99; f = tqx(j, x); kk = k + (2 if grp else 1); grp = None; nxt = lv[kk] if mode != "단일" and kk < len(lv) else None; done = None
        if C[j] <= stop: pnl += net(f, TQ[j]); log.append("롱손절"); return pnl, log
        for e in range(j + 1, min(N, j + 261)):
            if L[e] <= stop: pnl += net(f, tqx(e, min(O[e], stop))); log.append("롱손절"); return pnl, log
            tgt = val(nxt, e) if nxt is not None else (hi if hi > x * 1.01 else np.inf)
            if H[e] >= tgt: pnl += net(f, tqx(e, max(O[e], tgt))); log.append("다음저항" if nxt is not None else "전고점"); done = e; break
        if done is None: pnl += net(f, TQ[e]) if j + 1 < N else 0; return pnl, log
        if nxt is None: return pnl, log
        k, i = kk, done
if __name__ == "__main__":
    A = pd.Series([first5(i + 1, C[i]) for i in range(260, N - 67)], index=dates[260:N - 67])
    for nm, a, z in (("2000~", "2000", "2100"), ("86~99", "1986", "2000"), ("2013~", "2013", "2100")):
        x = T[(T.ep >= a) & (T.ep < z) & (T.d < dates[-67])]; print(f"[{nm}] 5% 하락 먼저 | 아무 날 {(A[a:z] == '하락').mean():.0%} |", " | ".join(f"{k}차 {len(y)}번 {(y.res == '하락').mean():.0%}" for k, y in x.groupby("k")))
        E = [(i, s) for i, s in eps if a <= str(dates[i].date()) < z]; print("   자리", len(E), "2차 있는 자리", sum(len(s) > 1 for _, s in E))
        for sub, F in (("전체", E), ("2차 저항 있는 자리만", [e for e in E if len(e[1]) > 1])):
            for mode in ("단일", "n차", "5대5"):
                q = np.array([trade(i, s, mode)[0] for i, s in F]); print(f"   {sub} {mode}: {len(q)} 승 {(q > 0).mean():.0%} 평균 {q.mean()*100:+.1f} 최고2 제외 {np.sort(q)[:-2].mean()*100:+.1f} 최악 {q.min()*100:.0f}")
    print("지금 저항:", [(round(x), r[2], W.index[r[3]].date().isoformat(), W.index[r[4]].date().isoformat()) for x, r in levels(N - 1)], "종가", round(C[-1]))
    h = dates.searchsorted(pd.Timestamp("2022-12-12")); print("H 12/12 저항:", [(round(x), r[2], W.index[r[3]].date().isoformat(), W.index[r[4]].date().isoformat()) for x, r in levels(h)])
