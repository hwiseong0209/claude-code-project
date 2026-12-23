"""가로 저항에 다시 닿은 날 종가 숏(SQQQ): 컷 = 저항 +buf 닿는 순간, 익절 = 저항 -2.5%/-5% 또는 65일"""
import sys, io, contextlib, numpy as np, pandas as pd
SP = sys.argv[1]; b_ = io.StringIO()
with contextlib.redirect_stdout(b_): exec(open(f"{SP}/tp/taps.py").read())
SQ = np.cumprod(1 - 3 * np.nan_to_num(C / pc - 1) - .01 / 252) * 100; sq = lambda i, x: SQ[i-1] * (1 - 3 * (x / pc[i] - 1)); X = E[C[E.j] <= E.R]
def sh(j, R, buf, tp):
    b = None
    for e in range(j + 1, min(N, j + 66)):
        if H[e] >= R * (1 + buf) * 1.0002: r = net(SQ[j], sq(e, max(O[e], R * (1 + buf)))); return r if b is None else .5 * net(SQ[j], SQ[b]) + .5 * r
        if tp == "1~2일":
            if b is not None: return .5 * net(SQ[j], SQ[b]) + .5 * net(SQ[j], SQ[e])
            if C[e] < pc[e]: b = e
        elif L[e] <= R * (1 - tp): return net(SQ[j], sq(e, min(O[e], R * (1 - tp))))
    return net(SQ[j], SQ[min(N - 1, j + 65)])
for nm, a, z in (("2000~", "2000", "2100"), ("2013~", "2013", "2100"), ("86~99", "1986", "2000")):
    for lab, y in (("2번째", X[X.n == 2]), ("3번째 이상", X[X.n >= 3])):
        y = y[(y.d >= a) & (y.d < z)].sort_values("j"); k, last = [], -99
        for r in y.itertuples():
            if r.j - last >= 20: k.append(r); last = r.j
        out = []
        for buf in (0, .02):
            for tp in ("1~2일", .025, .05): q = np.array([sh(r.j, r.R, buf, tp) for r in k]); out.append(f"컷+{buf:.0%} 익절 {tp}: 승 {(q > 0).mean():.0%} {q.mean()*100:+.1f} 최악 {q.min()*100:.0f}")
        print(f"[{nm}] {lab} {len(k)}번 | " + " | ".join(out))
