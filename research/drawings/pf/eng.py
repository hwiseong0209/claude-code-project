"""조합 전부 계산. 숏은 가격을 뒤집어(1/가격) 롱과 똑같이 계산. 하루(봉) 안에 손절·익절 둘 다 닿으면 손절."""
import numpy as np, pandas as pd
def flip(D): return pd.DataFrame(dict(o=1/D.o, h=1/D.l, l=1/D.h, c=1/D.c), index=D.index)
def feats(D, n200=200):
    c, h, l, o = D.c, D.h, D.l, D.o; pc = c.shift(); tr = pd.concat([h - l, (h - pc).abs(), (l - pc).abs()], axis=1).max(axis=1); atr = tr.rolling(14).mean(); d = c.diff()
    def rsi(k): u, v = d.clip(lower=0).ewm(alpha=1/k, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=1/k, adjust=False).mean(); return 100 - 100 / (1 + u / v.replace(0, 1e-12))
    r2, r14 = rsi(2), rsi(14); ibs = (c - l) / (h - l).replace(0, np.nan); rng = h - l; m = lambda k: c.rolling(k).mean(); body = (c - o).abs(); s = lambda x, k=1: x.shift(k); up = c > o; dn = c < o; sd = c.rolling(20).std(ddof=0)
    S = {"RSI2<5": r2 < 5, "RSI2<10": r2 < 10, "RSI2<20": r2 < 20, "RSI14<30": r14 < 30, "바닥권마감": ibs < .2, "바닥권+RSI2<10": (ibs < .2) & (r2 < 10), "3봉연속하락": (d < 0) & (s(d) < 0) & (s(d, 2) < 0), "볼린저아래": c < m(20) - 2 * sd, "큰음봉": dn & (body > 1.5 * s(atr)), "20봉신고가": c >= c.rolling(20).max(), "55봉신고가": c >= c.rolling(55).max(), "꼭대기마감": ibs > .8, "큰양봉": up & (body > 1.5 * s(atr)), "좁은봉NR7": rng <= rng.rolling(7).min(), "안쪽봉": (h < s(h)) & (l > s(l)), "감싸는양봉": up & s(dn).fillna(False).astype(bool) & (c > s(o)) & (o <= s(c)), "망치": ((np.minimum(o, c) - l) > 2 * body) & ((h - np.maximum(o, c)) < body) , "저점이탈후회복": (l < s(l.rolling(20).min())) & (c > s(l.rolling(20).min())), "FVG롱": (l > s(h, 2)) & s(up).fillna(False).astype(bool), "20선눌림": (l <= m(20)) & (c > m(20)) & (m(20) > s(m(20), 5)), "50선눌림": (l <= m(50)) & (c > m(50)) & (m(50) > s(m(50), 5)), "볼린저조임돌파": (s(sd) <= s(sd).rolling(60).quantile(.2)) & (c > m(20) + 2 * sd), "MACD골든": (lambda a: (a > a.ewm(span=9, adjust=False).mean()) & (s(a) <= s(a.ewm(span=9, adjust=False).mean())))(c.ewm(span=12, adjust=False).mean() - c.ewm(span=26, adjust=False).mean()), "갭상승": o > s(h), "갭하락회복": (o < s(l)) & (c > s(c)), "아무때나": c > 0}
    ma = m(n200); T = {"전체": c > 0, "추세위": c > ma, "추세아래": c < ma}; names = []; M = []
    for a, x in S.items():
        for b, y in T.items(): names.append((a, b)); M.append((x & y).fillna(False).values & ma.notna().values)
    return names, np.array(M), atr.values, m(5).values
ENT = ["종가", "다음시가", "지정가-0.5", "지정가-1", "돌파"]; STP = ["0.5ATR", "1ATR", "1.5ATR", "2ATR", "3ATR", "봉저점"]; EXT = ["2R", "3R", "5R", "5선위", "전봉고가위", "1봉", "3봉", "5봉", "10봉", "전봉저점따라"]
CFG = [(e, s, x) for e in ENT for s in STP for x in EXT]
def outcomes(D, atr, ma5, fee, H=10, eod=None):
    """모든 봉을 신호봉으로 보고 조합별 수익(본주, 수수료 뺌). eod: 그 봉까지만 들고 감(하루 안 정리)"""
    O, Hh, L, C = (D[k].values.astype(float) for k in "ohlc"); n = len(C); out = np.full((len(CFG), n), np.nan, np.float32); idx = np.arange(n); pad = lambda a, k: np.r_[a[k:], np.full(k, np.nan)]
    O1, H1, L1, C1 = pad(O, 1), pad(Hh, 1), pad(L, 1), pad(C, 1); q = 0
    for e in ENT:
        if e == "종가": P = C.copy(); first = 1
        elif e == "다음시가": P = O1.copy(); first = 1
        elif e == "돌파": P = np.where(H1 > Hh, np.maximum(O1, Hh), np.nan); first = 1
        else: lim = C - float(e.split("-")[1]) * atr; P = np.where(L1 <= lim, np.minimum(O1, lim), np.nan); first = 1
        for st in STP:
            S = (L - .02 * atr) if st == "봉저점" else P - float(st[:-3]) * atr; S = np.where(S < P * .9995, S, np.nan); Rk = P - S
            for x in EXT:
                live = np.isfinite(P) & np.isfinite(S); r = np.full(n, np.nan); tr = S.copy(); T = P + float(x[0]) * Rk if x[-1] == "R" else None; mx = H if x[-1] != "봉" else int(x[:-1])
                for k in range(1, mx + 1):
                    oo, hh, ll, cc = pad(O, k), pad(Hh, k), pad(L, k), pad(C, k); dead = live & ~np.isfinite(cc); live &= ~dead
                    entbar = k == 1 and e != "종가"; so = live & (ll <= tr); fill = tr if entbar else np.minimum(oo, tr); r[so] = (fill / P)[so] - 1; live &= ~so
                    if T is not None: to = live & (hh >= T) & (not (entbar and e.startswith("지정가"))); r[to] = ((T if entbar else np.maximum(oo, T)) / P)[to] - 1; live &= ~to
                    end = live & (k == mx)
                    if eod is not None: end |= live & (idx + k >= eod)
                    if x == "5선위": end |= live & (cc > pad(ma5, k))
                    elif x == "전봉고가위": end |= live & (cc > pad(Hh, k - 1))
                    r[end] = (cc / P)[end] - 1; live &= ~end
                    if x == "전봉저점따라": tr = np.fmax(tr, ll)
                    if not live.any(): break
                out[q] = r - fee; q += 1
    return out
def stat(M, X):
    """M: 신호×봉, X: 조합×봉 → 횟수, 이긴 수, 이긴 합, 진 합"""
    ok = np.isfinite(X); V = np.nan_to_num(X, nan=0.); w = (V > 0) & ok; A = M.astype(np.float32).T; f = lambda Z: Z.astype(np.float32) @ A; return np.stack([f(ok), f(w), f(np.where(w, V, 0)), f(np.where(ok & ~w, V, 0))])
