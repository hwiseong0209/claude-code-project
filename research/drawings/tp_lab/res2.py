"""저항선 = 지지선 작도기 v5를 그대로 뒤집음 (주봉, 미래 정보 없음).
- 앵커(하락 사이클 시작) = 직전 52주 저점 대비 10% 이상 오른 큰 스윙 고점(좌우 8주), 최근 5년 안, 그 뒤 안 넘어선 것
- 선 = 앵커에서, 그 뒤 확정된 더 낮은 스윙 고점(좌우 4주, 그 뒤 안 넘어선 것) 중 기울기 최대인 고점을 지나는 직선
- 닿은 고점 뒤로 주봉 종가가 선 +1% 위에서 마감했으면 무효. 유효한 선 중 지금 가장 낮은 선
매매(lab5 거울): 선 -6% 밑에 있다가 선 -3% 안으로 올라오면 SQQQ 3분할(-3%/-1.5%/선), 손절 지수 선 +1%
급등 = 15거래일 저점 대비 +8% 이상으로 올라온 자리. SQQQ = 지수 일간 x(-3) - 연 1%"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; PA, PT, UP, LOOK = 8, 4, 0.10, 260
W, LN = pd.read_pickle(f"{SP}/tp/lines_v5.pkl"); D = pd.read_pickle(f"{SP}/tp/ixic_daily.pkl")
def rlines(W):
    L, H, C = W.l.values, W.h.values, W.c.values; n = len(H); out = [None] * n
    pa = [i for i in range(PA, n - PA) if H[i] == H[i - PA:i + PA + 1].max() and H[i] >= L[max(0, i - 52):i + 1].min() * (1 + UP)]
    pt = np.array([i for i in range(PT, n - PT) if H[i] == H[i - PT:i + PT + 1].max()])
    for t in range(60, n):
        best = None
        for a in pa:
            if a + PA > t - 1 or t - a > LOOK: continue
            if H[a + 1:t].max() > H[a]: continue
            ps = pt[(pt > a) & (pt + PT <= t - 1) & (H[pt] < H[a])]
            ps = np.array([p for p in ps if H[p + 1:t].max() <= H[p]], dtype=int)
            if not len(ps): continue
            sl = (H[ps] - H[a]) / (ps - a); k = int(np.argmax(sl)); m = sl[k]; c = H[a] - m * a
            seg = np.arange(int(ps[k]) + 1, t)
            if len(seg) and (C[seg] > (m * seg + c) * 1.01).any(): continue
            v = m * t + c
            if best is None or v < best[0]: best = (v, m, c, a, int(ps[k]))
        if best: out[t] = best[1:]
    return out
RN = rlines(W); pd.to_pickle((W, RN), f"{SP}/tp/rlines_v5.pkl")
D = D["1986-01-01":]; pc = D.c.shift(1).values; SQ = (1 - 3 * D.c.pct_change().fillna(0) - 0.01 / 252).cumprod().values * 100; spc = np.r_[np.nan, SQ[:-1]]
wk = W.index.searchsorted(D.index); dates = D.index; O, Hh, Lw, Cc = D.o.values, D.h.values, D.l.values, D.c.values
ma250 = D.c.rolling(250).mean().values
def line_at(i, LNX):
    t = wk[i]; r = LNX[t] if t < len(LNX) else None
    if r is None: return np.nan
    m, c = r[:2]; return m * (t + (D.index[i] - W.index[t]).days / 7) + c
RV = np.array([line_at(i, RN) for i in range(len(D))]); SV = np.array([line_at(i, LN) for i in range(len(D))])
def fill_up(i, lv): return spc[i] * (1 - 3 * (max(O[i], lv) / pc[i] - 1))
def fill_dn(i, lv): return spc[i] * (1 - 3 * (min(O[i], lv) / pc[i] - 1))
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
def trade(LV, i0, rule):
    done = set(); prior_low = Lw[max(0, i0 - 130):i0].min()
    fast = Hh[i0] >= Cc[max(0, i0 - 15):i0].min() * 1.08
    pos, out, half_done, bounce, opened = [], [], False, None, True
    for i in range(i0, min(len(D), i0 + 260)):
        lv = LV[i] if not np.isnan(LV[i]) else LV[i - 1]
        if np.isnan(lv): break
        S = lv * 1.01
        if bounce is None and not half_done:
            for k, f in enumerate((0.97, 0.985, 1.0)):
                if k not in done and Hh[i] >= lv * f: done.add(k); pos.append([fill_up(i, lv * f), 1 / 3])
        if not pos: continue
        if Hh[i] >= S: out += [(p, w, fill_up(i, S)) for p, w in pos]; pos = []; break
        avg = np.average([p for p, _ in pos], weights=[w for _, w in pos])
        r = ("하락1~2일" if fast else {"혼합": "반+본전", "혼합-보유": "보유"}[rule]) if rule.startswith("혼합") else rule
        if r == "하락1~2일":
            if bounce is None and i > i0 and Cc[i] < pc[i]: bounce = i; out += [(p, w / 2, SQ[i]) for p, w in pos]; pos = [[p, w / 2] for p, w in pos]; continue
            if bounce is not None: out += [(p, w, SQ[i]) for p, w in pos]; pos = []; break
        elif r == "전저점":
            if Lw[i] <= prior_low: out += [(p, w, fill_dn(i, prior_low)) for p, w in pos]; pos = []; break
        elif r == "반+본전":
            if not half_done and Lw[i] <= prior_low: out += [(p, w / 2, fill_dn(i, prior_low)) for p, w in pos]; pos = [[p, w / 2] for p, w in pos]; half_done = True; continue
            if half_done and SQ[i] <= avg: out += [(p, w, SQ[i]) for p, w in pos]; pos = []; break
        elif r == "SQ+30%":
            if SQ[i] >= avg * 1.3: out += [(p, w, SQ[i]) for p, w in pos]; pos = []; break
    still = bool(pos) and i == len(D) - 1
    if pos: out += [(p, w, SQ[i]) for p, w in pos]
    return sum(w * (q / p - 1) for p, w, q in out), fast, dates[i0], dates[i], still, Cc[i0] < ma250[i0]
rows = []; S = setups(RV)
for rule in ("전저점", "반+본전", "보유", "SQ+30%", "하락1~2일", "혼합", "혼합-보유"):
    for i0 in S: rows.append((rule,) + trade(RV, i0, rule))
R = pd.DataFrame(rows, columns=["rule", "pnl", "fast", "d0", "d1", "open", "bear"]); R.to_pickle(f"{SP}/tp/res2.pkl")
def summ(x):
    w, l = x[x.pnl > 0].pnl, x[x.pnl <= 0].pnl
    return pd.Series(dict(n=len(x), 승률=f"{(x.pnl > 0).mean():.0%}", 평균익=f"{w.mean()*100:+.1f}" if len(w) else "-", 평균손=f"{l.mean()*100:+.1f}" if len(l) else "-", 한판기대=f"{x.pnl.mean()*100:+.1f}"))
print(f"저항 자리 {len(S)}개 (1986~), 급등 자리 비율 {R[R.rule == '혼합'].fast.mean():.0%}")
for nm, cond in (("2000~", R.d0 >= "2000"), ("1986~1999", R.d0 < "2000"), ("2013~", R.d0 >= "2013")):
    print(f"\n[{nm}]"); print(R[cond].groupby("rule", sort=False).apply(summ).to_string())
L5 = pd.read_pickle(f"{SP}/tp/lab5.pkl")
print("\n[지지 vs 저항, 혼합-보유, 2000~ / 250일선 위·아래]")
for nm, X in (("지지 롱", L5[L5.rule == "혼합-보유"]), ("저항 숏", R[R.rule == "혼합-보유"])):
    X = X[X.d0 >= "2000"]
    if nm == "지지 롱": X = X.assign(bear=[Cc[dates.searchsorted(d)] < ma250[dates.searchsorted(d)] for d in X.d0])
    for b in (False, True):
        y = X[X.bear == b]
        print(f"{nm} 250일선 {'아래' if b else '위'}: n={len(y)} 승률 {(y.pnl > 0).mean():.0%} 한판 {y.pnl.mean()*100:+.1f}%" if len(y) else f"{nm} {b}: 0")
i = len(D) - 1
print(f"\n오늘 {dates[i].date()} 지수 {Cc[i]:,.0f} 고가 {Hh[i]:,.0f} | 뒤집은 저항선:", "없음" if np.isnan(RV[i]) else f"{RV[i]:,.0f} ({Cc[i]/RV[i]-1:+.1%})", f"| 지지선 {SV[i]:,.0f} ({Cc[i]/SV[i]-1:+.1%})")
r = RN[-1]
if r: print("저항선 앵커", W.index[r[2]].date(), f"{W.h.iloc[r[2]]:,.0f}", "닿은 고점", W.index[r[3]].date(), f"{W.h.iloc[r[3]]:,.0f}")
print("최근 저항 자리 (혼합-보유):"); print(R[(R.rule == "혼합-보유") & (R.d0 >= "2024-01-01")][["d0", "d1", "pnl", "fast", "open", "bear"]].to_string(index=False))
