import sys; sys.argv = [sys.argv[0], sys.argv[1]]; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/rsi"); from rsi_bt import *
z = pd.read_pickle(f"{SP}/rsi/soxl1m.pkl")
for H in (4, 2):
    b = bars(z, H); c = b.c[:"2026-12-22 19:59"]
    def at(p): q = c.copy(); q[pd.Timestamp("2026-12-22 20:00")] = p; return rsi(q).iloc[-1]
    P = np.arange(25, 48, .05); v = np.array([at(p) for p in P]); print(H * 60, "분: 애프터 마감 RSI", round(rsi(c).iloc[-1], 1), "| 36.98이면", round(at(36.98), 1), "| 30 되는 값", round(P[np.abs(v - 30).argmin()], 2), "| 45 되는 값", round(P[np.abs(v - 45).argmin()], 2))
