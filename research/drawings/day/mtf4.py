"""1시간봉에서 자리(지지저항+오더블럭<=FVG+추세), 5분봉에서 진입. 5분봉 시뮬(프리·애프터 포함), 왕복 0.2%.
A 1시간봉만: 매수 구간 위에 닿으면 바로 / B 5분 장악형(닿은 뒤 5분 캔들이 앞 반대색 캔들 몸통을 덮음) 다음 시가 / C 5분 FVG(가운데 몸통 1.5 ATR) 생기면 다음 시가 / D 5분 FVG로 되돌아올 때
손절: 5저 = 닿은 뒤 5분봉 최저, 1저 = 1시간봉 오더블럭 저점(닿으면). A의 1저종 = 5분 종가로 이탈. 익절 = 1시간봉 직전 고점. 최대 5일"""
import sys, numpy as np, pandas as pd, time
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import tri4 as T3, eng as E; F = .001; DAY = 192
def sim(O, H, L, C, a, px, st, tp, sd, close=False, lim=5 * DAY):
    pn = lambda q: sd * (q / px - 1) - 2 * F
    if sd * (tp - px) <= 0 or sd * (px - st) <= 0: return None
    for j in range(a, min(len(C), a + lim)):
        adv, fav = (L[j], H[j]) if sd > 0 else (H[j], L[j])
        if not close and sd * (adv - st) <= 0: return pn(min(O[j], st) if sd > 0 else max(O[j], st)) if j > a else pn(st)
        if close and sd * (C[j] - st) < 0: return pn(C[j])
        if j > a and sd * (fav - tp) >= 0: return pn(max(O[j], tp) if sd > 0 else min(O[j], tp))
    return pn(C[j])
def job(a):
    tk, D1, D5, W = a; Z = T3.run(D1.tail(1100), "60m", tk, hi=1); out = []
    if not len(Z): return Z
    O, H, L, C = (D5[k].values for k in "ohlc"); ix = D5.index; n = len(C); tr = np.r_[H[0] - L[0], np.maximum(H[1:], C[:-1]) - np.minimum(L[1:], C[:-1])]; atr = pd.Series(tr).rolling(20).mean().values; D1 = D1.tail(1100)
    for z in Z.itertuples():
        t1 = D1.index[z.i + 1]; t1 = min(t1 + pd.Timedelta(hours=1), t1.normalize() + pd.Timedelta(hours=16)); s = ix.searchsorted(t1)
        if D1.index[z.i] < ix[0] or s >= n - 5: continue
        sd = z.sd; e = ix.searchsorted(t1 + pd.Timedelta(days=10)); lo = L if sd > 0 else H; t0 = next((t for t in range(s, min(n - 3, e)) if sd * (lo[t] - z.et) <= 0), None); r = dict(tk=tk, sd=sd, sig=D1.index[z.i], zi=z.i, et=z.et, zb=z.zb, top=z.top, bot=z.bot, zt=z.zt, lev=z.lev, cnt=z.cnt, three=z.three, strict=z.strict, trend=z.trend, touch=t0 is not None)
        if t0 is None: out.append(r); continue
        p = ix.searchsorted(D1.index[z.i]); tp = H[p:t0+1].max() if sd > 0 else L[p:t0+1].min(); px = min(O[t0], z.et) if sd > 0 else max(O[t0], z.et); r.update(t0=t0, d=ix[t0], day=ix[t0].date(), tp=tp, A1=sim(O, H, L, C, t0, px, z.zb, tp, sd), A종=sim(O, H, L, C, t0, px, z.zb, tp, sd, True)); got = {}
        for t in range(t0 + 1, min(n - 2, t0 + W)):
            if sd * (C[t] - z.zb) < 0: break                          # 5분 종가가 오더블럭 저점 이탈 = 자리 무효
            sw = L[t0:t+1].min() if sd > 0 else H[t0:t+1].max(); g = lambda y: sd * (C[y] - O[y])
            if "B" not in got and g(t) > 0 > g(t-1) and sd * (O[t] - C[t-1]) <= 0 and sd * (C[t] - O[t-1]) >= 0 and g(t) > -g(t-1) >= .1 * atr[t-1] and abs(C[t] - O[t]) >= .5 * atr[t-1]: got["B"] = t; r["tB"] = t; r["swB"] = sw; r["B5"] = sim(O, H, L, C, t + 1, O[t+1], sw, tp, sd); r["B1"] = sim(O, H, L, C, t + 1, O[t+1], min(z.zb, sw) if sd > 0 else max(z.zb, sw), tp, sd)
            f0, f1 = (H[t-2], L[t]) if sd > 0 else (L[t-2], H[t])
            if "C" not in got and t - 2 >= t0 - 1 and sd * (f1 - f0) >= .15 * atr[t-2] and g(t-1) >= 1.5 * atr[t-2]:
                got["C"] = t; r["tC"] = t; r["fv"] = (f0, f1); r["C5"] = sim(O, H, L, C, t + 1, O[t+1], sw, tp, sd); u = next((y for y in range(t + 1, min(n - 2, t + 60)) if sd * (lo[y] - f1) <= 0), None)
                if u is not None: r["tD"] = u; r["D5"] = sim(O, H, L, C, u, min(O[u], f1) if sd > 0 else max(O[u], f1), sw, tp, sd)
            if len(got) == 2: break
        out.append(r)
    return pd.DataFrame(out)
def g(y, k):
    q = y[y[k].notna()] if k in y else y[:0]
    if len(q) < 4: return f"{len(q)}번 {[round(v*100,1) for v in q[k]] if len(q) else ''}"
    v = q[k].astype(float) * 100; d = v.groupby(q.day).mean(); return f"{len(q)}번/{q.day.nunique()}일 {(v>0).mean():.0%} {v.mean():+.2f} 익{v[v>0].mean():+.1f} 손{v[v<=0].mean():+.1f} 합{v.sum():+.0f} 상위3빼면{v.sort_values()[:-3].mean():+.2f} 날짜t{d.mean()/d.std()*len(d)**.5:.1f}"
if __name__ == "__main__":
    from multiprocessing import Pool
    t = time.time(); X = pd.read_pickle(f"{SP}/day/bars4.pkl"); tk = sorted({a for a, b in X if (a, "5m") in X and (a, "60m") in X}); print(len(tk), "종목")
    with Pool(4) as p: x = pd.concat(p.map(job, [(k, X[(k, "60m")], X[(k, "5m")], DAY) for k in tk], chunksize=2)).reset_index(drop=True)
    x.to_pickle(f"{SP}/day/mtf.pkl"); print(round(time.time() - t), "초, 자리", len(x), "닿음", x.touch.sum())
    N = {"A1": "1시간봉만, 닿으면 손절", "A종": "1시간봉만, 종가 손절", "B5": "5분 장악형, 5분 저점 손절", "B1": "5분 장악형, 1시간 저점 손절", "C5": "5분 FVG 생기면", "D5": "5분 FVG로 되돌아올 때"}
    y = x[x.touch]
    for l, q in (("지지저항+추세", y[(y.cnt >= 3) & y.trend]), ("지지저항+추세+같은 색", y[(y.cnt >= 3) & y.trend & y.three]), ("지지저항+추세+진짜 겹침", y[(y.cnt >= 3) & y.trend & y.strict]), ("지지저항, 추세 반대", y[(y.cnt >= 3) & ~y.trend]), ("지지저항 없음+추세", y[(y.cnt < 3) & y.trend]), ("속슬 전부", y[y.tk == "SOXL"])):
        print("==", l, len(q))
        for k, v in N.items(): print("   ", v, g(q, k))
