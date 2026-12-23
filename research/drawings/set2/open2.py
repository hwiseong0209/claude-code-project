import sys, numpy as np, pandas as pd
SP = sys.argv[1]; D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1995-01-01":]; W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna(); N = 260
def load(q): e, s = q["e"], q["s"]; end = W.index[e-1]; X = D * s; return X, end, X[X.index > end].iloc[:90], X.c.shift(1)
def trade(X, A, P, side, entry, stop, tp=None, on=None):         # entry None=지금 종가, 아니면 그 값에 닿을 때. stop/tp는 날짜 함수
    v = 1.0; p = 1.0 if entry is None else None; d0 = None; k = 3 * side
    for d, r in A.iterrows():
        lev = lambda px: v * (1 + k * (px / P[d] - 1)); fresh = False
        if p is None:
            hit = r.h >= entry(d) if on == "up" else r.l <= entry(d)
            if hit: px = max(r.o, entry(d)) if on == "up" else min(r.o, entry(d)); p = lev(px); d0 = d.date(); fresh = True; ent = px
        if p is not None:
            S = stop(d); bad = (r.l <= S if side > 0 else r.h >= S) and not (fresh and side > 0 and r.o <= S)
            if bad: px = (min(r.o, S) if side > 0 else max(r.o, S)) if not fresh else S; return f"{side:+d} {d0} → 손절 {d.date()} {px:,.0f} {(lev(px)*.999/(p*1.001)-1)*100:+.1f}%"
            if tp and not fresh and (r.h >= tp(d) if side > 0 else r.l <= tp(d)): px = tp(d); return f"{side:+d} {d0} → 익절 {d.date()} {px:,.0f} {(lev(px)*.999/(p*1.001)-1)*100:+.1f}%"
        v = lev(r.c)
        if p is not None: best = max(globals().get("best", -9), v / p - 1) if not fresh else v / p - 1; globals()["best"] = best
    return f"{side:+d} {d0} → 보유 {d.date()} {r.c:,.0f} {(v*.999/(p*1.001)-1)*100:+.1f}% (종가 최고 {best*100:+.1f}%)"
q = pd.read_pickle(f"{SP}/set2/pool.pkl")[5]; X, end, A, P = load(q); L = q["x"].l.values; idx = lambda d: N - 1 + (d - end).days / 7
z = [z for z in q["ls"] if z[0] == "깨진"][0][1]; mine = lambda d: z[0] + z[1] * (idx(d) - z[2]); m = (L[208] - L[147]) / 61; user = lambda d: L[147] + m * (idx(d) - 147); sup = [z for z in q["ls"] if z[0] == "지지"][0][1]; hi = q["x"].h[200:].max()
print("2번 끝", end.date(), round(q["x"].c.iloc[-1]), "실제", round(q["x"].c.iloc[-1] / q["s"]), "전고점", round(hi), "사용자선", round(user(end)), "내 선", round(mine(end)))
print("숏(내 선 닿으면, +2%)", trade(X, A, P, -1, mine, lambda d: mine(d) * 1.02, None, "up")); print("롱(지금, 사용자선 -2%, 전고점 익절)", trade(X, A, P, 1, None, lambda d: user(d) * .98, lambda d: hi)); globals().pop("best", None); print("롱 보유", trade(X, A, P, 1, None, lambda d: user(d) * .98))
for d, r in A.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna().iloc[:16].iterrows(): print(d.date(), f"고 {r.h:,.0f} 저 {r.l:,.0f} 종 {r.c:,.0f} | 사용자선 {user(d):,.0f} 저 {r.l/user(d)-1:+.1%} | 내 선 {mine(d):,.0f} 고 {r.h/mine(d)-1:+.1%}")
q = pd.read_pickle(f"{SP}/set2/sent.pkl")[3]; X, end, A, P = load(q); up = lambda d: [z for z in q["ls"] if z[0] == "가로"][0][1][0]; globals().pop("best", None)
print("3번 숏(저항 +2%)", trade(X, A, P, -1, up, lambda d: up(d) * 1.02, None, "up")); print("3번 돌파롱(-2%)", trade(X, A, P, 1, up, lambda d: up(d) * .98, None, "up")); globals().pop("best", None); print("3번 돌파롱 9/30까지", trade(X, A[:"2014-09-30"], P, 1, up, lambda d: up(d) * .98, None, "up"))
