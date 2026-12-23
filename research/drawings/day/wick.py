import sys, pandas as pd; SP = sys.argv[1]; X = pd.read_pickle(f"{SP}/day/bars5.pkl"); a, b = "2025-03-12 10:30", "2025-03-12 11:35"
for t in ("SOXL", "NVDA", "AMD", "AVGO", "MU", "QQQ"):
    D = X[(t, "5m")].tz_convert("America/New_York") if X[(t, "5m")].index.tz else X[(t, "5m")]; V = D["2025-03-12 10:00":"2025-03-12 12:00"]; lo = V.l.idxmin(); print(t, "저점", lo.strftime("%H:%M"), round(V.l.min(), 2), f"10:30부터 저점까지 {(V.l.min()/D.o[pd.Timestamp('2025-03-12 10:30', tz='America/New_York')]-1)*100:+.1f}%", f"저점 뒤 12시까지 {(V.c.iloc[-1]/V.l.min()-1)*100:+.1f}%")
