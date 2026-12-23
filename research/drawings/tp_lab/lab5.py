"""익절 규칙 비교. 진입·손절은 사용자 규칙 그대로, 선은 자동 작도기 v4.
- 자리: 선 위 +6% 이상에 있다가 선 +3% 안으로 내려오면 TQQQ 3분할(+3%/+1.5%/선), 각 1/3
- 손절: 지수가 선 -1% 닿는 순간 남은 것 전량 (갭이면 시가)
- 급락 = 첫 체결일 기준 15거래일 고점 대비 -8% 이상
- TQQQ = 지수 일간 x3 - 연 1% (2010 이전 상장 전이라 전 구간 같은 합성으로 통일)"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; W, LN = pd.read_pickle(f"{SP}/tp/lines_v5.pkl"); D = pd.read_pickle(f"{SP}/tp/ixic_daily.pkl")
D = D["1986-01-01":]; pc = D.c.shift(1); TQ = (1 + 3 * D.c.pct_change().fillna(0) - 0.01 / 252).cumprod() * 100; tpc = TQ.shift(1)
wk = W.index.searchsorted(D.index)                       # 그 날이 속한 주 번호
def line_at(i):                                          # 그 날 쓸 수 있는 선 (그 주 시작 시점 선)
    t = wk[i]; r = LN[t] if t < len(LN) else None
    if r is None: return None
    m, c, a, tc = r; frac = (D.index[i] - W.index[t]).days / 7
    return m * (t + frac) + c
LV = np.array([line_at(i) if line_at(i) is not None else np.nan for i in range(len(D))])
dates = D.index; O, Hh, Lw, Cc, P, TP_, TQc = D.o.values, D.h.values, D.l.values, D.c.values, pc.values, tpc.values, TQ.values
def fill_dn(i, lv): return TP_[i] * (1 + 3 * (min(O[i], lv) / P[i] - 1))
def fill_up(i, lv): return TP_[i] * (1 + 3 * (max(O[i], lv) / P[i] - 1))
def setups():
    S, armed, i = [], False, 1
    while i < len(D):
        lv = LV[i]
        if np.isnan(lv): armed = False; i += 1; continue
        if Cc[i] >= lv * 1.06: armed = True
        if armed and Lw[i] <= lv * 1.03:
            S.append(i); armed = False
            j = i                                         # 이 자리가 끝날 때까지(선 -1% 깨지거나 다시 +6% 위) 새 자리 안 셈
            while j < len(D) - 1 and not np.isnan(LV[j]) and Lw[j] > LV[j] * 0.99 and Cc[j] < LV[j] * 1.06: j += 1
            i = j + 1; continue
        i += 1
    return S
def trade(i0, rule):
    lv0 = [1.03, 1.015, 1.0]; fills = []; done = set(); start = i0
    prior_high = Hh[max(0, i0 - 130):i0].max()
    fast = Cc[max(0, i0 - 15):i0].max() > 0 and Lw[i0] <= Cc[max(0, i0 - 15):i0].max() * 0.92
    pos = []; out = []; half_done = False; bounce = None; be = False; touch_line = None
    for i in range(i0, min(len(D), i0 + 260)):
        lv = LV[i] if not np.isnan(LV[i]) else (LV[i - 1] if i > 0 else np.nan)
        if np.isnan(lv): break
        S = lv * 0.99
        if bounce is None and not half_done:
            for k, f in enumerate(lv0):
                if k not in done and Lw[i] <= lv * f: done.add(k); pos.append([fill_dn(i, lv * f), 1 / 3])
        if not pos: continue
        if Lw[i] <= S: out += [(p, w, fill_dn(i, S)) for p, w in pos]; pos = []; break
        avg = np.average([p for p, _ in pos], weights=[w for _, w in pos])
        r = {"혼합": "반+본전", "혼합-보유": "보유", "혼합-30반": "30반+보유"}.get(rule, rule) if not (fast and rule.startswith("혼합")) else "반등1~2일"
        if r == "반등1~2일":
            if bounce is None and i > i0 and Cc[i] > P[i]: bounce = i; out += [(p, w / 2, TQc[i]) for p, w in pos]; pos = [[p, w / 2] for p, w in pos]; continue
            if bounce is not None: out += [(p, w, TQc[i]) for p, w in pos]; pos = []; break
        elif r == "전고점":
            if Hh[i] >= prior_high: out += [(p, w, fill_up(i, prior_high)) for p, w in pos]; pos = []; break
        elif r == "반+본전":
            if not half_done and Hh[i] >= prior_high: out += [(p, w / 2, fill_up(i, prior_high)) for p, w in pos]; pos = [[p, w / 2] for p, w in pos]; half_done = True; continue
            if half_done and TQc[i] <= avg: out += [(p, w, TQc[i]) for p, w in pos]; pos = []; break
        elif r == "보유":
            pass
        elif r == "TQ+30%":
            tgt = avg * 1.3
            if TQc[i] >= tgt: out += [(p, w, TQc[i]) for p, w in pos]; pos = []; break
        elif r == "30반+보유":
            if not half_done and TQc[i] >= avg * 1.3: out += [(p, w / 2, TQc[i]) for p, w in pos]; pos = [[p, w / 2] for p, w in pos]; half_done = True; continue
        elif r == "반+선보유":
            if not half_done and Hh[i] >= prior_high: out += [(p, w / 2, fill_up(i, prior_high)) for p, w in pos]; pos = [[p, w / 2] for p, w in pos]; half_done = True; continue
    if pos: out += [(p, w, TQc[i]) for p, w in pos]
    pnl = sum(w * (q / p - 1) for p, w, q in out); used = sum(w for _, w, _ in out)
    return pnl, used, fast, dates[i0], dates[i]
S = setups()
print(f"자리 {len(S)}개 (1986~)")
rules = ["전고점", "반+본전", "보유", "TQ+30%", "반등1~2일", "혼합", "혼합-보유", "혼합-30반"]
rows = []
for rule in rules:
    for i0 in S:
        pnl, used, fast, d0, d1 = trade(i0, rule); rows.append((rule, d0, d1, pnl, used, fast))
R = pd.DataFrame(rows, columns=["rule", "d0", "d1", "pnl", "used", "fast"]); R.to_pickle(f"{SP}/tp/lab5.pkl")
def summ(x):
    w, l = x[x.pnl > 0].pnl, x[x.pnl <= 0].pnl
    return pd.Series(dict(n=len(x), 승률=f"{(x.pnl > 0).mean():.0%}", 평균익=f"{w.mean()*100:+.1f}" if len(w) else "-", 평균손=f"{l.mean()*100:+.1f}" if len(l) else "-",
                          손익비=f"{w.mean()/-l.mean():.1f}" if len(w) and len(l) and l.mean() < 0 else "-", 한판기대=f"{x.pnl.mean()*100:+.1f}", 보유일=f"{(x.d1 - x.d0).dt.days.median():.0f}"))
for nm, cond in (("2000~", R.d0 >= "2000"), ("1986~1999 (과최적화 확인)", R.d0 < "2000"), ("2013~", R.d0 >= "2013")):
    print(f"\n[{nm}]"); print(R[cond].groupby("rule", sort=False).apply(summ).to_string())
print("급락 자리 비율", f"{R[R.rule == '혼합'].fast.mean():.0%}")
