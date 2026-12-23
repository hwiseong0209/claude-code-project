"""5분봉 FVG (최근 60일, 장전·장후 포함, 야후). 3분할, 손절 첫 캔들 저점, 익절 FVG 뒤 고점(+0.0), 하루 안(78봉) 정리. 수수료 0.1%씩. 아무 때 = 같은 폭"""
import sys, json, urllib.request, numpy as np, pandas as pd
SP = sys.argv[1]; F = .001
def get(t):
    u = f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=60d&interval=5m&includePrePost=true"; r = json.load(urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=40))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    return pd.DataFrame({k: q[n] for k, n in (("o", "open"), ("h", "high"), ("l", "low"), ("c", "close"), ("v", "volume"))}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("Asia/Seoul")).dropna()
def walk(O, H, L, C, k, lv, st, tp):
    pos = []
    for j in range(k, min(len(C), k + 78)):
        new = False
        for m, q in enumerate(lv):
            if len(pos) == m and L[j] <= q:
                p = min(O[j], q)
                if p <= st: return None
                pos.append(p); new = True
        pn = lambda x: sum(x * (1 - F) / (p * (1 + F)) - 1 for p in pos) / 3 * (3 / len(lv))
        if L[j] <= st: return pn(st if new else min(O[j], st)), len(pos)
        if not new and H[j] >= tp: return pn(max(O[j], tp)), len(pos)
    return pn(C[j]), len(pos)
for t in ("SOXL", "TQQQ"):
    D = get(t); O, H, L, C = (D[k].values for k in "ohlc"); print(t, D.index[0].strftime("%m/%d"), "~", D.index[-1].strftime("%m/%d %H:%M"), len(D), "마지막", round(C[-1], 2))
    if t == "SOXL": print(D["2026-12-22 05:50":"2026-12-22 08:35"].drop(columns="v").round(2).iloc[[0, 1, 2, 3, 4]]); z = D["2026-12-22 06:10":]; print("그 뒤 최저/최고/시간", round(z.l.min(), 2), z.l.idxmin().strftime("%H:%M"), "|", round(z.h.max(), 2), z.h.idxmax().strftime("%H:%M")); print(D["2026-12-22 09:00":].tail(3).round(2))
    b = np.abs(C - O); hrs = D.index.tz_convert("America/New_York"); reg = np.array([(9.5 <= a.hour + a.minute / 60 < 16) for a in hrs]); rng = np.random.default_rng(1)
    for big in (False, True):
        for only in (False, True):
            r, rn, last = [], [], -1
            for i in range(20, len(D) - 80):
                top, bot = L[i+1], H[i-1]
                if top / bot - 1 < .002 or (big and not b[i] > b[i-1] + b[i+1]) or (only and not reg[i]) or i <= last: continue
                k = next((j for j in range(i + 2, min(len(D) - 79, i + 80)) if L[j] <= top), None)
                if k is None: continue
                tp = H[i:k+1].max(); st = L[i-1]; lv = [top, (top + bot) / 2, bot]; w = walk(O, H, L, C, k, lv, st, tp)
                if w is None: continue
                last = k; r.append(w[0])
                for m in rng.integers(20, len(D) - 80, 5): f = C[m] / top; q = walk(O, H, L, C, m + 1, [1e9] + [x * f for x in lv[1:]], st * f, tp * f); rn.append(q[0]) if q else None
            r, rn = np.array(r), np.array(rn); print(f"  {'가운데 큼' if big else '전체'} {'정규장' if only else '모든 시간'}: {len(r)}번 {(r>0).mean():.0%} 평균 {r.mean()*100:+.2f}% (수수료 전 {r.mean()*100+.13:+.2f}쯤) | 아무 때 {(rn>0).mean():.0%} {rn.mean()*100:+.2f}%")
