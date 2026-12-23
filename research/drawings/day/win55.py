import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); SP = sys.argv[1]; Z = pd.read_pickle(f"{SP}/day/daily.pkl")
s, x = Z["SOXX"], Z["^SOX"]; a = s.index[0]; SO = pd.concat([x[x.index < a] * (s.o.iloc[0] / x.o[a]), s])
def ind(D):
    c, h, l, o = D.c, D.h, D.l, D.o; d = c.diff(); u, v = d.clip(lower=0).ewm(alpha=.5, adjust=False).mean(), (-d.clip(upper=0)).ewm(alpha=.5, adjust=False).mean(); r2 = 100 - 100 / (1 + u / v.replace(0, 1e-12)); m = c.rolling; up = c > m(200).mean(); ibs = (c - l) / (h - l).replace(0, np.nan); w = pd.Series(D.index.dayofweek, D.index); mo = pd.Series(D.index.month, D.index); last = mo != mo.shift(-1); last.iloc[-1] = False; dn = (d < 0); f = pd.Series(False, D.index); t = ~f
    after = lambda n: ("n", n); x5 = c > m(5).mean()
    return {"RSI2<10, 5일선 위에서 매도": (up & (r2 < 10), x5), "RSI2 이틀합<35, 65 넘으면 매도": (up & ((r2 + r2.shift()) < 35), r2 > 65), "종가가 그날 바닥권, 전날 고가 넘으면 매도": (up & (ibs < .2), c > h.shift()), "3일 연속 하락, 5일선 위 매도": (up & dn & dn.shift(1, fill_value=False) & dn.shift(2, fill_value=False), x5), "7일 최저 종가, 7일 최고에 매도": (up & (c <= m(7).min()), c >= m(7).max()), "볼린저 하단 아래, 20일선에 매도": (up & (c < m(20).mean() - 2 * m(20).std(ddof=0)), c > m(20).mean()), "월요일 하락, 화요일 매도": (dn & (w == 0), after(1)), "월말 매수, 다음 달 3일째 매도": (last, after(3)), "상승장 밤새 들고 시가 매도": (up, after("o")), "하루 -3% 급락, 다음 날 매도": (up & (c.pct_change() < -.03), after(1)), "금요일 매수, 월요일 매도": (up & (w == 4), after(1)), "20일 신고가, 5일 뒤 매도": (up & (c >= m(20).max()), after(5)), "RSI2<10 (추세 안 봄)": (r2 < 10, x5), "갭하락 -1%, 시가 매수 종가 매도": (up.shift(1, fill_value=False) & (o / c.shift() - 1 < -.01), after("d"))}
def run(D, sig, ex, lev=3, delay=False, stop=None):
    O, H, L, C = (D[k].values for k in "ohlc"); S = sig.fillna(False).values; n = len(C); X = ex.fillna(False).values if not isinstance(ex, tuple) else None; out = []; i = 200; cost = .01 / 252
    while i < n - 1:
        if not S[i]: i += 1; continue
        if ex == ("n", "d") if X is None else False: out.append((i, i, lev * (C[i] / O[i] - 1) - .002)); i += 1; continue
        v = 1.; e = C[i]; lowest = 1.; j = i + 1; done = False
        if delay: v *= 1 + lev * (C[j] / O[j] - 1); e = O[j]; first = True
        while True:
            if not (delay and j == i + 1):
                if X is None and ex[1] == "o": v *= 1 + lev * (O[j] / C[j-1] - 1); break
                if stop and L[j] <= e * (1 - stop): p = min(O[j], e * (1 - stop)); v *= 1 + lev * (p / C[j-1] - 1); done = True; break
                lowest = min(lowest, v * (1 + lev * (L[j] / C[j-1] - 1))); v *= 1 + lev * (C[j] / C[j-1] - 1) - cost
            if (X is not None and X[j]) or (X is None and j - i >= ex[1]) or j == n - 1: break
            j += 1
        if delay and j + 1 < n and not done: v *= 1 + lev * (O[j+1] / C[j] - 1)
        out.append((i, j, v - 1 - .002, lowest - 1)); i = max(j, i + 1)
    return pd.DataFrame([(D.index[q[0]], D.index[q[1]], q[1] - q[0], q[2], q[3] if len(q) > 3 else np.nan) for q in out], columns=["d", "e", "n", "r", "low"])
def rnd(D, t, lev=3, up=True):
    """같은 추세, 같은 보유일수로 아무 날에나 들어갔을 때"""
    C = D.c.values; U = (D.c > D.c.rolling(200).mean()).values; idx = {q: k for k, q in enumerate(D.index)}; g = np.r_[0, lev * (C[1:] / C[:-1] - 1) - .01 / 252]; L = np.cumsum(np.log1p(np.clip(g, -.95, None))); res = {}
    for n in t.n.unique():
        m = max(1, n); ok = np.flatnonzero((U if up else np.ones(len(C), bool))[:-m]); ok = ok[ok >= 200]; ok = ok[D.index[ok] >= "2000"]; res[n] = np.exp(L[ok + m] - L[ok]) - 1.002
    return np.mean([res[n].mean() for n in t.n]), np.mean([(res[n] > 0).mean() for n in t.n])
f = lambda t: f"{len(t):3d}번 {(t.r>0).mean():4.0%} {t.r.mean()*100:+5.1f}%" if len(t) else "  0번"
if __name__ == "__main__":
    M = {"속스": SO, "QQQ": Z["QQQ"], "SPY": Z["SPY"]}; I = {k: ind(D) for k, D in M.items()}
    for nm in I["속스"]:
        t = run(SO, *I["속스"][nm]); t = t[t.d >= "2000"]; b = rnd(SO, t, up="추세 안 봄" not in nm and nm[:3] not in ("월요일", "월말 ")); T = (t.r.mean() - b[0]) / (t.r.std() / np.sqrt(len(t))); q = [run(M[k], *I[k][nm]) for k in ("QQQ", "SPY")]; q = [z[z.d >= "2000"] for z in q]; P = [t[t.d < "2013"], t[(t.d >= "2013") & (t.d < "2024-12-22")], t[t.d >= "2024-12-22"]]; ok = all((z.r > 0).mean() >= .55 and z.r.mean() > 0 for z in P if len(z)) and T >= 2 and all((z.r > 0).mean() >= .55 and z.r.mean() > 0 for z in q)
        print(("★" if ok else "  ") + nm); print("     전체", f(t), f"| 아무 날 {b[1]:.0%} {b[0]*100:+.1f}% t{T:.1f} | 보유 {t.n.mean():.1f}일 | 이길때 {t.r[t.r>0].mean()*100:+.1f} 질때 {t.r[t.r<=0].mean()*100:+.1f} 최악 {t.r.min()*100:+.0f}%"); print("     00~12", f(P[0]), "| 13~24", f(P[1]), "| 최근2년", f(P[2]), "| QQQ", f(q[0]), "| SPY", f(q[1]))
