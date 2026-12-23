"""FVG 3캔들(첫=i-1, 가운데=i, 셋째=i+1). 틈으로 되돌아올 때 3분할(가까운 끝·중간·먼 끝). 손절 A=첫 캔들 저점(롱)/고점(숏), B=틈 먼 끝에서 2%.
익절 = FVG 뒤 되돌림 전 최고가(롱)/최저가(숏). 일봉으로 추적, 3배 합성, 수수료 뺌, 전체 돈 기준(안 산 몫은 0). 진입 13주 안, 보유 130일. 아무 날 = 앞뒤 2년 무작위 날 종가 진입, 같은 손절·익절 폭"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; X = pd.read_pickle(f"{SP}/set4/idx.pkl"); X["IXIC"] = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1986-01-01":]; F = .001
def go(D, sd, how, mn=.005):
    rng = np.random.default_rng(1); W = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna(); h, l = W.h.values, W.l.values; P = D.c.shift(1).values; O, H, L, C = (D[k].values for k in "ohlc"); ix = D.index; out = []; last = -1
    def walk(k, lv, stop, tp):
        v, pos = 1.0, []
        for j in range(k, min(len(D), k + 130)):
            lev = lambda q: v * (1 + 3 * sd * (q / P[j] - 1)); new = False
            for m, q in enumerate(lv):
                if len(pos) == m and (L[j] <= q if sd > 0 else H[j] >= q):
                    px = min(O[j], q) if sd > 0 else max(O[j], q)
                    if sd * (px - stop) <= 0: return None
                    pos.append(lev(px)); new = True
            pn = lambda q: sum(lev(q) * (1 - F) / (p * (1 + F)) - 1 for p in pos) / len(lv)
            if (L[j] <= stop if sd > 0 else H[j] >= stop): return pn(stop if new else (min(O[j], stop) if sd > 0 else max(O[j], stop))), j, len(pos), 0
            if not new and (H[j] >= tp if sd > 0 else L[j] <= tp): return pn(max(O[j], tp) if sd > 0 else min(O[j], tp)), j, len(pos), 1
            v = lev(C[j])
        return sum(v * (1 - F) / (p * (1 + F)) - 1 for p in pos) / len(lv), j, len(pos), 2
    for i in range(1, len(W) - 2):
        if W.index[i] < pd.Timestamp("1986-06-01" if how[1] else "2000-01-01"): continue
        near, far = (l[i+1], h[i-1]) if sd > 0 else (h[i+1], l[i-1])
        if sd * (near / far - 1) <= mn: continue
        a = ix.searchsorted(W.index[i+1], side="right"); k = next((j for j in range(a, min(len(D), a + 65)) if (L[j] <= near if sd > 0 else H[j] >= near)), None)
        if k is None or k <= last: continue
        stop = (l[i-1] if sd > 0 else h[i-1]) if how[0] == "첫캔들" else far * (1 - sd * .02); a0 = ix.searchsorted(W.index[i-1], side="right"); tp = H[a0:k+1].max() if sd > 0 else L[a0:k+1].min(); r = walk(k, [near, (near + far) / 2, far], stop, tp)
        if r is None: continue
        last = r[1]; e = near; u, dn = sd * (tp / e - 1), sd * (1 - stop / e); b = []
        if u > .003 and dn > 0:
            for m in rng.integers(max(2, k - 500), min(len(D) - 135, k + 500), 20) if len(D) - 135 > max(2, k - 500) else []:
                c0 = C[m]; v = 1.0; f = None
                for j in range(m + 1, m + 131):
                    s_, t_ = c0 * (1 - sd * dn), c0 * (1 + sd * u)
                    if (L[j] <= s_ if sd > 0 else H[j] >= s_): f = v * (1 + 3 * sd * ((min(O[j], s_) if sd > 0 else max(O[j], s_)) / P[j] - 1)); break
                    if (H[j] >= t_ if sd > 0 else L[j] <= t_): f = v * (1 + 3 * sd * ((max(O[j], t_) if sd > 0 else min(O[j], t_)) / P[j] - 1)); break
                    v *= 1 + 3 * sd * (C[j] / P[j] - 1)
                b.append((f if f is not None else v) * (1 - F) / (1 + F) - 1)
        out.append((ix[k], r[0], r[2], dn, np.mean(b) if b else np.nan, np.mean(np.array(b) > 0) if b else np.nan))
    return pd.DataFrame(out, columns=["d", "pnl", "n", "dn", "rb", "rw"])
if __name__ == "__main__":
    for sd, nm in ((1, "롱"), (-1, "숏")):
        for how in ("첫캔들", "2%"):
            T = {k: go(X[k], sd, (how, k == "IXIC")) for k in X}; o = pd.concat([T[k] for k in T if k != "IXIC"]); n = T["IXIC"]
            for lab, x in (("나스닥 2000~", n[n.d >= "2000"]), ("나스닥 2013~", n[n.d >= "2013"]), ("나스닥 86~99", n[n.d < "2000"]), ("미국 4개 2000~", o[o.d >= "2000"])):
                w, q = x[x.pnl > 0].pnl, x[x.pnl <= 0].pnl; print(f"{nm} 손절 {how} | {lab} {len(x)}번 승 {(x.pnl>0).mean():.0%} 평균 {x.pnl.mean()*100:+.1f} (익 {w.mean()*100:+.1f} 손 {q.mean()*100:+.1f} 최악 {x.pnl.min()*100:.0f}) 최고2제외 {x.pnl.sort_values()[:-2].mean()*100:+.1f} | 아무 날 {x.rw.mean():.0%} {x.rb.mean()*100:+.1f} | 손절거리 중앙 {x.dn.median():.1%}")
