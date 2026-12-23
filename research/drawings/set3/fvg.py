"""주봉 FVG: 약세 = 가운데 장대음봉, 앞주 저가 > 다음주 고가. 1년 안에 그 틈을 다 메우러 온 첫날 앞주 저가에 숏, 손절 앞주 고가(사용자 방식), 익절 같은 거리(1R) 또는 틈 바닥. 강세는 거울. 일봉으로 따라감, 3배 합성, 수수료 뺌"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; X = pd.read_pickle(f"{SP}/set3/idx.pkl"); X["IXIC"] = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1986-01-01":]; rng = np.random.default_rng(1)
def go(D, side, body, start):
    W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna(); o, h, l, c = (W[k].values for k in "ohlc"); P = D.c.shift(1).values; O, H, L, C = (D[k].values for k in "ohlc"); idx = D.index; out = []; used = set()
    for i in range(1, len(W) - 2):
        if W.index[i] < pd.Timestamp(start) - pd.Timedelta(days=400): continue
        if side < 0: ok = (o[i] - c[i]) / o[i] >= body and l[i-1] > h[i+1]; ent, stp, bot = l[i-1], h[i-1], h[i+1]
        else: ok = (c[i] - o[i]) / o[i] >= body and h[i-1] < l[i+1]; ent, stp, bot = h[i-1], l[i-1], l[i+1]
        if not ok: continue
        a = idx.searchsorted(W.index[i+1], side="right"); b = idx.searchsorted(W.index[i+1] + pd.Timedelta(days=365)); k = next((j for j in range(a, min(b, len(D))) if (H[j] >= ent if side < 0 else L[j] <= ent)), None)
        if k is None or idx[k] < pd.Timestamp(start) or k in used: continue
        used.add(k); px = max(O[k], ent) if side < 0 else min(O[k], ent); r = dict(d=idx[k])
        if (px >= stp if side < 0 else px <= stp): continue
        for nm, tgt in (("1R", px + side * abs(stp - px)), ("틈바닥", bot)):
            v, p, res = 1.0, None, None
            for j in range(k, min(len(D), k + 250)):
                lev = lambda q: v * (1 + 3 * side * (q / P[j] - 1))
                if j == k: p = lev(px)
                if (H[j] >= stp if side < 0 else L[j] <= stp): q = stp if j == k else (max(O[j], stp) if side < 0 else min(O[j], stp)); res = (0, lev(q) * .999 / (p * 1.001) - 1); break
                if j > k and (L[j] <= tgt if side < 0 else H[j] >= tgt): q = min(O[j], tgt) if side < 0 else max(O[j], tgt); res = (1, lev(q) * .999 / (p * 1.001) - 1); break
                v = lev(C[j])
            if res is None: res = (np.nan, v * .999 / (p * 1.001) - 1)
            r[nm] = res[0]; r[nm + "손익"] = res[1]
        R = abs(stp / px - 1); r["R"] = R; hit = []                                                   # 아무 날 같은 거리: 앞뒤 2년 안 30일 무작위
        for m in rng.integers(max(1, k - 500), min(len(D) - 60, k + 500), 30):
            e = C[m]; w = np.nan
            for j in range(m + 1, min(len(D), m + 250)):
                if (H[j] >= e * (1 + R) if side < 0 else L[j] <= e * (1 - R)): w = 0; break
                if (L[j] <= e * (1 - R) if side < 0 else H[j] >= e * (1 + R)): w = 1; break
            hit.append(w)
        r["아무날"] = np.nanmean(hit); out.append(r)
    return pd.DataFrame(out)
def show(nm, x):
    if not len(x): print(nm, 0); return
    print(f"{nm}: {len(x)}번 | 같은 거리 먼저 {x['1R'].mean():.0%} (아무 날 {x['아무날'].mean():.0%}), 평균 {x['1R손익'].mean()*100:+.1f}% | 틈 바닥까지 {x['틈바닥'].mean():.0%}, 평균 {x['틈바닥손익'].mean()*100:+.1f}% | 손절 거리 {x.R.median():.1%}")
for side, t in ((-1, "약세 FVG 숏"), (1, "강세 FVG 롱")):
    for body in (.0, .03, .05):
        R = go(X["IXIC"], side, body, "2000-01-01"); show(f"{t} 나스닥 2000~ 몸통 {body:.0%}+", R)
        if len(R): show(f"   2013~", R[R.d >= "2013"])
    A = pd.concat([go(X[k], side, .03, "2000-01-01") for k in ("RUT", "SOX", "N225", "KS11", "GDAXI", "HSI")]); show(f"{t} 다른 지수 6개 2000~ 몸통 3%+", A)
