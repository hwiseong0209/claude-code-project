import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/ma5/day.py").read().split('if __name__')[0].replace("86400*365*7", "86400*365*28")); X = get("^IXIC"); c = X.c; bl = (c < c.rolling(60).mean()) & (c < c.rolling(200).mean()); rng = np.random.default_rng(3); RR = {}
def ex(O, H, L, C, j, P, sl, tp, mx):
    S, T = P * (1 + sl), P * (1 - tp); n = len(C)
    for b in range(j, min(n, j + mx + 1)):
        if (H[b] >= S and b > j) or (b == j and C[b] >= S): return 1 - (max(O[b], S) if b > j else C[b]) / P - FEE, b
        if b > j and L[b] <= T: return 1 - min(O[b], T) / P - FEE, b
    b = min(n, j + mx + 1) - 1; return 1 - C[b] / P - FEE, b
for t in "SOXX SMH NVDA AMD MU AVGO TSM INTC MRVL QCOM AMAT LRCX KLAC ASML TXN ON MCHP".split():
    d = get(t); d = d[(d.index <= "2026-12-21") & (d.index >= "2001")]; O, H, L, C = (d[k].values.astype(float) for k in "ohlc"); pc = np.r_[C[0], C[:-1]]; atr = pd.Series(np.maximum(H - L, np.maximum(abs(H - pc), abs(L - pc)))).rolling(20).mean().values / C; m5 = pd.Series(C).rolling(5).mean().values; p4 = pd.Series(C).rolling(4).mean().values; dv = C / m5 - 1; B = bl.reindex(d.index, method="ffill").values; k_ = np.full(len(C), .04) if t == "SOXX" else 1.42 * atr; k_ = np.nan_to_num(k_, nan=.05)
    for tpn, mx in ((1, 5), (2, 10)):
        busy = -1; arm = None
        for i in range(25, len(C) - 1):
            if dv[i] <= -k_[i]: arm = i
            if arm is not None and i > arm and i - arm <= 10 and i > busy:
                tg = p4[i-1]
                if H[i] >= tg:
                    if B[i-1]: r, b = ex(O, H, L, C, i, max(O[i], tg), k_[i-1], tpn * k_[i-1], mx); RR.setdefault((tpn, "신호"), []).append((t, d.index[i], r)); busy = b
                    arm = None
        w = np.flatnonzero(B[:-12]); w = w[w > 25]
        for i in rng.choice(w, 250, replace=False): r, b = ex(O, H, L, C, i, C[i], k_[i], tpn * k_[i], mx); RR.setdefault((tpn, "아무"), []).append((t, d.index[i], r))
for tpn in (1, 2):
    a, b = (pd.DataFrame(RR[(tpn, q)], columns=["t", "d", "r"]) for q in ("신호", "아무")); print(f"익절 {tpn}배")
    for n, m, mb in (("SOXX 5년", (a.t == "SOXX") & (a.d >= "2021-12-22"), (b.t == "SOXX") & (b.d >= "2021-12-22")), ("SOXX 2001~", a.t == "SOXX", b.t == "SOXX"), ("반도체 16종목 5년", (a.t != "SOXX") & (a.d >= "2021-12-22"), (b.t != "SOXX") & (b.d >= "2021-12-22"))): print("   ", n, g(a.r[m]), "| 아무 날 숏", g(b.r[mb]))
q = get("SOXX"); n = X.iloc[-1]; print("지금 나스닥", round(n.c, 1), "속스", round(q.c.iloc[-1], 2), "내일 5일선 자리(오늘 종가=지금이면)", round(q.c.tail(4).mean(), 2))
