import urllib.request, zipfile, io, sys
from concurrent.futures import ThreadPoolExecutor
def f(s):
    for d in ("2026-12-18", "2026-12-17"):
        try: b = urllib.request.urlopen(f"https://data.binance.vision/data/futures/um/daily/klines/{s}/1d/{s}-1d-{d}.zip", timeout=15).read(); r = zipfile.ZipFile(io.BytesIO(b)); l = r.read(r.namelist()[0]).decode().strip().split("\n")[-1].split(","); return s, float(l[4]), float(l[7]) / 1e6
        except Exception as e: err = str(e)[:30]
    return s, None, err
S = "QQQ SPY SOXX SOXL TQQQ SOXS SQQQ IWM NVDA TSLA AMD MU SNDK AVGO INTC MRVL TSM ARM ASML LRCX AMAT AAPL MSFT META AMZN GOOGL PLTR NFLX MSTR COIN HOOD CRCL SKHYNIX APP RBLX SMCI ORCL".split()
with ThreadPoolExecutor(8) as ex: r = list(ex.map(f, [s + "USDT" for s in S]))
print("있음", [(s[:-4], round(p, 2), f"{v:.0f}M$") for s, p, v in r if p]); print("못 찾음", [s[:-4] for s, p, v in r if not p])
