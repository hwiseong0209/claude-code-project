import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/pf"); import relax as X, eng
E = X.DEV; FEE, FUND = .0008, .0003   # 왕복 수수료, 하루 펀딩(가정)
def curve(tr, D, Ls, days):
    """tr: (종목, 들어간 날, 나온 날, 본주 수익). 날마다 평가, 장중 저가로 최악 확인. 판마다 계좌×배수/동시 자리"""
    res = {}
    for L in Ls:
        cash = 1.; op = []; s, low = [], 1.; dead = False; by = {}; [by.setdefault(z[1], []).append(z) for z in tr]
        for d in days:
            pnl = 0.; worst = 0.; keep = []
            for z in op:
                t, a, b, r, n, px, c = z; q = D[t]; c1 = q.c[d] if d in q.index else c; x = px * (1 + r) if d >= b else c1; pnl += n * (x - c) / px - n * FUND; worst += n * ((min(q.l[d], x) if d < b and d in q.index else x) - c) / px
                if d >= b: pnl -= n * FEE / 2
                else: keep.append((t, a, b, r, n, px, c1))
            if cash + worst <= 0: dead = True; s.append(0.); break
            low = min(low, (cash + worst) / max(s + [1.])); cash += pnl; op = keep
            for z in by.get(d, []): n = cash * L; op.append((z[0], z[1], z[2], z[3], n, D[z[0]].c[d], D[z[0]].c[d])); cash -= n * FEE / 2
            s.append(cash)
        s = pd.Series(s, days[:len(s)]); yr = (days[-1] - days[0]).days / 365.25; res[L] = "청산" if dead else f"연 {s.iloc[-1]**(1/yr)-1:.0%}/{(s/s.cummax()-1).min():.0%}"
    return res
def tr(ts, k): return sum([[(t, a, b, (r + .002) / 3) for t, a, b, n, r, _ in X.sim((t, E[t][E[t].index >= "1999"], k)) if a >= pd.Timestamp("2000")] for t in ts], [])
def g(z): r = np.array([q[3] for q in z]) - FEE - FUND * 3; w, l = r[r > 0], r[r <= 0]; return f"{len(r)}번 {len(w)/len(r):.0%} {w.mean()/-l.mean():.2f}:1 본주 {r.mean()*100:+.2f}%"
days = E["SPY"].index; days = days[days >= "2000"]; K = ("볼린저아래", "추세위", "종가", "2ATR", "전봉저점따라")
for nm, ts in (("QQQ만", ["QQQ"]), ("QQQ+SPY+속스", ["QQQ", "SPY", "SOXX"])): z = tr(ts, K); print("볼린저 눌림", nm, g(z), {f"{L}배": v for L, v in curve(z, E, (1, 2, 3, 5, 10), days).items()})
A = pd.read_pickle(f"{SP}/pro/luk_stk.pkl"); D = pd.read_pickle(f"{SP}/pro/stk.pkl"); z = [(t, d, D[t].index[min(D[t].index.get_loc(d) + m, len(D[t]) - 1)], r + .002) for t, d, r, m in zip(A.t, A.d, A.r, A.m)]; print("룩 방식", g(z), {f"{L}배": v for L, v in curve(z, D, (.33, .5, 1, 2), days).items()})
