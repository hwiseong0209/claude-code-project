"""강세 주봉 FVG로 되돌아올 때 3분할 롱(꼭대기·중간·바닥), 손절 바닥 -2%. 익절: 산 뒤 기준 직전 고점(FVG 이후 되돌림 전 최고가) 또는 보유 26주. 일봉, 3배 합성, 수수료 뺌. 비교 = 같은 지수 같은 기간 아무 날 한 번에 사고 같은 폭 손절·익절"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; X = pd.read_pickle(f"{SP}/set3/idx.pkl"); X["IXIC"] = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1986-01-01":]; rng = np.random.default_rng(1)
def go(D, mn, start="2000-01-01"):
    W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna(); h, l, c, o = (W[k].values for k in "hlco"); P = D.c.shift(1).values; O, H, L, C = (D[k].values for k in "ohlc"); ix = D.index; out = []; last = -1
    hi1 = W.h.rolling(52).max().values
    for i in range(52, len(W) - 2):
        bot, top = h[i-1], l[i+1]
        if top <= bot * (1 + mn) or W.index[i] < pd.Timestamp(start): continue
        a = ix.searchsorted(W.index[i+1], side="right"); b = min(len(D), a + 65); k = next((j for j in range(a, b) if L[j] <= top), None)
        if k is None or k <= last: continue
        pk = max(H[a-10:k+1].max(), h[i+1], h[i]); stop = bot * .98; lv = [top, (top + bot) / 2, bot]; r = dict(d=ix[k], brk=c[i] < hi1[i] * .95)
        for nm, tp in (("전고점", pk), ("보유", None)):
            v, pos, res = 1.0, [], None
            for j in range(k, min(len(D), k + 130)):
                lev = lambda q: v * (1 + 3 * (q / P[j] - 1)); new = False
                for m, q in enumerate(lv):
                    if len(pos) == m and L[j] <= q: pos.append(lev(min(O[j], q)) if O[j] > stop else np.nan); new = True
                if L[j] <= stop: q = stop if new and O[j] > stop else min(O[j], stop); res = (0, lev(q), len(pos)); break
                if tp and not new and H[j] >= tp: res = (1, lev(max(O[j], tp)), len(pos)); break
                v = lev(C[j])
            if res is None: res = (np.nan, v, len(pos))
            r[nm] = res[0]; pp = [p for p in pos if p == p]; r[nm + "손익"] = np.mean([res[1] * .999 / (p * 1.001) - 1 for p in pp]) if pp else np.nan
            if nm == "전고점": last = j
        e0 = min(O[k], top); up, dnn = pk / e0 - 1, 1 - stop / e0; g = []
        for m in rng.integers(max(1, k - 500), min(len(D) - 135, k + 500), 30) if up > 0 and dnn > 0 else []:
            e = C[m]; v = 1.0; f = None
            for j in range(m + 1, m + 131):
                if L[j] <= e * (1 - dnn): f = v * (1 + 3 * (min(O[j], e * (1 - dnn)) / P[j] - 1)); break
                if H[j] >= e * (1 + up): f = v * (1 + 3 * (max(O[j], e * (1 + up)) / P[j] - 1)); break
                v *= 1 + 3 * (C[j] / P[j] - 1)
            g.append((f or v) * .999 / 1.001 - 1)
        r["아무날"] = np.mean(g) if g else np.nan; r["아무날승"] = np.mean(np.array(g) > 0) if g else np.nan; out.append(r)
    return pd.DataFrame(out).dropna(subset=["전고점손익"])
def show(nm, x): print(f"{nm}: {len(x)}번 | 전고점 익절 승 {(x['전고점손익']>0).mean():.0%} 평균 {x['전고점손익'].mean()*100:+.1f}% (아무 날 승 {x['아무날승'].mean():.0%} {x['아무날'].mean()*100:+.1f}%) | 26주 보유 {x['보유손익'].mean()*100:+.1f}%")
A = {}
for k in X: A[k] = go(X[k], .005)
n = A["IXIC"]; show("나스닥 2000~", n); show("나스닥 2013~", n[n.d >= "2013"]); show("나스닥, 1년 고점보다 5%+ 아래에서 생긴 것", n[n.brk]); o = pd.concat([A[k] for k in A if k != "IXIC"]); show("다른 지수 6개", o); show("다른 지수, 1년 고점보다 5%+ 아래", o[o.brk])
