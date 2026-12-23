"""저항선 숏 시험 (SQQQ = 지수 일간 x(-3) - 연 1%, 합성).
저항선 두 종류:
 R-하락선: 큰 꼭지(52주 최고 스윙 고점, 좌우 8주)에서 출발, 그 뒤 확정된 더 낮은 스윙 고점(좌우 4주) 중 기울기가 가장 덜 가파른 것을 지나는 직선
          (모든 고점이 선 아래), 깨진 고점 안 씀, 종가가 선 +1% 위면 무효, 유효한 선 중 가장 낮은 것
 R-깨진지지선: 지지선(v5)이 주봉 종가로 -1% 깨지면 그 선을 26주 동안 저항으로 씀 (종가 +1% 회복하면 무효)
자리: 선 -6% 아래 있다가 선 -3% 안으로 올라오면 3분할 숏(-3%/-1.5%/선), 손절 = 지수가 선 +1% 닿는 순간
익절: 전저점 전량 / 선 뚫릴 때까지 보유 / 하락 1~2일 / 혼합(급등으로 왔으면 1~2일, 아니면 보유)"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/tp"); import drawer as DR
W, LN = pd.read_pickle(f"{SP}/tp/lines_v5.pkl"); D = pd.read_pickle(f"{SP}/tp/ixic_daily.pkl")["1986-01-01":]
L, H, C = W.l.values, W.h.values, W.c.values; n = len(W); PA, PT, LOOK = 8, 4, 260
ph = [i for i in range(PA, n - PA) if H[i] == H[i - PA:i + PA + 1].max() and H[i] >= H[max(0, i - 52):i + 1].max()]
pt = np.array([i for i in range(PT, n - PT) if H[i] == H[i - PT:i + PT + 1].max()])
RD = [None] * n
for t in range(60, n):
    best = None
    for a in ph:
        if a + PA > t - 1 or t - a > LOOK or H[a + 1:t].max() > H[a]: continue
        ps = pt[(pt > a) & (pt + PT <= t - 1) & (H[pt] < H[a])]
        ps = np.array([p for p in ps if H[p + 1:t].max() <= H[p]], dtype=int)
        if not len(ps): continue
        sl = (H[ps] - H[a]) / (ps - a); k = int(np.argmax(sl)); m = sl[k]; c = H[a] - m * a
        if m >= 0: continue
        seg = np.arange(int(ps[k]) + 1, t)
        if len(seg) and (C[seg] > (m * seg + c) * 1.01).any(): continue
        v = m * t + c
        if best is None or v < best[0]: best = (v, m, c)
    if best: RD[t] = best[1:]
RB = [None] * n; cur = None
for t in range(61, n):
    r = LN[t - 1]
    if r is not None and C[t - 1] < (r[0] * (t - 1) + r[1]) * 0.99: cur = (r[0], r[1], t - 1)
    if cur and (t - cur[2] > 26 or C[t - 1] > (cur[0] * (t - 1) + cur[1]) * 1.01): cur = None
    if cur: RB[t] = cur[:2]
pc = D.c.shift(1).values; SQ = (1 - 3 * D.c.pct_change().fillna(0) - 0.01 / 252).cumprod().values * 100; spc = np.r_[np.nan, SQ[:-1]]
O, Hh, Lw, Cc = D.o.values, D.h.values, D.l.values, D.c.values; dates = D.index; wk = W.index.searchsorted(D.index)
def lv_series(LNX):
    out = np.full(len(D), np.nan)
    for i in range(len(D)):
        t = wk[i]
        if t < n and LNX[t] is not None: m, c = LNX[t][:2]; out[i] = m * (t + (D.index[i] - W.index[t]).days / 7) + c
    return out
def fill_up(i, lv): return spc[i] * (1 - 3 * (max(O[i], lv) / pc[i] - 1))     # 지수가 lv까지 오를 때 SQQQ 값
def fill_dn(i, lv): return spc[i] * (1 - 3 * (min(O[i], lv) / pc[i] - 1))
def run(LV, rule, i0):
    prior_low = Lw[max(0, i0 - 130):i0].min(); fast = Hh[i0] >= Cc[max(0, i0 - 15):i0].min() * 1.08
    pos, out, done, bounce = [], [], set(), None
    for i in range(i0, min(len(D), i0 + 260)):
        lv = LV[i] if not np.isnan(LV[i]) else lv
        S = lv * 1.01
        if bounce is None:
            for k, f in enumerate((0.97, 0.985, 1.0)):
                if k not in done and Hh[i] >= lv * f: done.add(k); pos.append([fill_up(i, lv * f), 1 / 3])
        if not pos: continue
        if Hh[i] >= S: out += [(p, w, fill_up(i, S)) for p, w in pos]; pos = []; break
        r = rule if rule != "혼합" else ("하락1~2일" if fast else "보유")
        if r == "하락1~2일":
            if bounce is None and i > i0 and Cc[i] < pc[i]: bounce = i; out += [(p, w / 2, SQ[i]) for p, w in pos]; pos = [[p, w / 2] for p, w in pos]; continue
            if bounce is not None: out += [(p, w, SQ[i]) for p, w in pos]; pos = []; break
        elif r == "전저점" and Lw[i] <= prior_low: out += [(p, w, fill_dn(i, prior_low)) for p, w in pos]; pos = []; break
    if pos: out += [(p, w, SQ[i]) for p, w in pos]
    return sum(w * (q / p - 1) for p, w, q in out), fast, dates[i0], dates[i]
def setups(LV):
    S, armed, i = [], False, 1
    while i < len(D):
        lv = LV[i]
        if np.isnan(lv): armed = False; i += 1; continue
        if Cc[i] <= lv * 0.94: armed = True
        if armed and Hh[i] >= lv * 0.97:
            S.append(i); armed = False; j = i
            while j < len(D) - 1 and not np.isnan(LV[j]) and Hh[j] < LV[j] * 1.01 and Cc[j] > LV[j] * 0.94: j += 1
            i = j + 1; continue
        i += 1
    return S
rows = []
for nm, LNX in (("하락선", RD), ("깨진지지선", RB)):
    LV = lv_series(LNX); S = setups(LV)
    for rule in ("전저점", "보유", "하락1~2일", "혼합"):
        for i0 in S: pnl, fast, d0, d1 = run(LV, rule, i0); rows.append((nm, rule, d0, d1, pnl, fast))
R = pd.DataFrame(rows, columns=["type", "rule", "d0", "d1", "pnl", "fast"]); R.to_pickle(f"{SP}/tp/res.pkl")
def summ(x):
    w, l = x[x.pnl > 0].pnl, x[x.pnl <= 0].pnl
    return pd.Series(dict(n=len(x), 승률=f"{(x.pnl > 0).mean():.0%}", 평균익=f"{w.mean()*100:+.1f}" if len(w) else "-", 평균손=f"{l.mean()*100:+.1f}" if len(l) else "-", 한판기대=f"{x.pnl.mean()*100:+.1f}"))
for nm, cond in (("2000~", R.d0 >= "2000"), ("1986~1999", R.d0 < "2000"), ("2013~", R.d0 >= "2013")):
    print(f"\n[{nm}]"); print(R[cond].groupby(["type", "rule"], sort=False).apply(summ).to_string())
# 오늘 상태
for nm, LNX in (("하락선", RD), ("깨진지지선", RB)):
    t = n - 1; r = LNX[t]
    print(f"\n오늘 {nm}:", "없음" if r is None else f"{r[0] * (t + (D.index[-1] - W.index[t]).days / 7) + r[1]:,.0f} (지수 {Cc[-1]:,.0f}, {Cc[-1] / (r[0] * (t + (D.index[-1] - W.index[t]).days / 7) + r[1]) - 1:+.1%})")
r = LN[n - 1]; print("오늘 지지선(v5):", "없음" if r is None else f"{r[0] * (n - 1 + (D.index[-1] - W.index[-1]).days / 7) + r[1]:,.0f}")
print("최근 자리:", R[(R.rule == "혼합") & (R.d0 >= "2025-01-01")][["type", "d0", "d1", "pnl"]].round(3).to_string(index=False))
