"""내가 긋는 구간: 무작위, 날짜 숨김, 가격은 배율을 바꿔 숨김. 정답은 key.pkl에만. 화면 안 자료로만 선을 찾음."""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["2000-01-01":]; W = D
rng = np.random.default_rng(); N = 170; AFT = 65
def cands(x):
    L, H, C = x.l.values, x.h.values, x.c.values; n = len(x); r = []
    sl = [i for i in range(3, n - 3) if L[i] == L[i-3:i+4].min()]; sh = [i for i in range(3, n - 3) if H[i] == H[i-3:i+4].max()]
    big = [i for i in sl if L[i] == L[max(0, i-8):i+9].min() and L[i] <= H[:i+1].max() * .94]
    for a in big:                                                        # 저점끼리: 사이 종가가 안 뚫음
        for b in sl:
            if b - a < 8 or L[b] <= L[a]: continue
            m = (L[b] - L[a]) / (b - a); f = lambda i: L[a] + m * (i - a); mid = np.arange(a, b + 1)
            if (C[mid] < f(mid) * .995).any() or (L[mid] < f(mid) * .985).any(): continue
            aft = np.arange(b + 1, n); br = [i for i in aft if C[i] < f(i) * .995]; t = sum(abs(L[p] / f(p) - 1) < .012 for p in sl if p >= a)
            r.append(("상승선", a, b, f(n - 1), t, br[0] if br else None))
    a = int(np.argmax(H))
    for b in sh:
        if b - a < 6 or L[a:b+1].min() > H[a] * .94: continue
        m = (H[b] - H[a]) / (b - a); f = lambda i: H[a] + m * (i - a); mid = np.arange(a, b + 1)
        if (C[mid] > f(mid) * 1.005).any(): continue
        aft = np.arange(b + 1, n); br = [i for i in aft if C[i] > f(i) * 1.005]; r.append(("하락선", a, b, f(n - 1), sum(abs(H[p] / f(p) - 1) < .012 for p in sh if p >= a), br[0] if br else None))
    for a in sh:                                                         # 가로: 고점끼리 1.2% 안, 사이 5% 이상 밀림
        k = [a]
        for b in sh:
            if b > k[-1] and abs(H[b] / H[a] - 1) < .012 and L[k[-1]:b].min() <= H[a] * .97: k.append(b)
        if len(k) >= 2 and not (C[a:n] > H[a] * 1.012).any(): r.append(("가로저항", a, k[-1], H[a], len(k), None))
    return r
if __name__ == "__main__":
    ok = []
    for e in range(N, len(W) - AFT - 1):
        d = W.index[e]
        if any(pd.Timestamp(p) <= d <= pd.Timestamp(q) for p, q in (("2011-05-01", "2011-12-31"), ("2019-02-01", "2019-11-30"), ("2022-08-01", "2023-09-30"), ("2026-04-01", "2026-12-31"))) or (W.o.iloc[e-N:e] == W.c.iloc[e-N:e]).mean() > .02: continue
        x = W.iloc[e-N:e]; c = x.c.iloc[-1]
        if x.h.max() / x.l.min() > 1.32 or x.h.max() / x.l.min() < 1.12: continue
        if any(abs(v / c - 1) < .03 and t >= 2 for _, _, _, v, t, _ in cands(x)): ok.append(e)
    yr = {}
    for e in ok: yr.setdefault(W.index[e].year, []).append(e)
    y = sorted(yr)[rng.integers(len(yr))]; e = yr[y][rng.integers(len(yr[y]))]; s = 1000 / W.c.iloc[e-N] * rng.uniform(.6, 1.6)
    pd.to_pickle(dict(e=e, s=s, end=W.index[e-1]), f"{SP}/mine/key.pkl"); x = (W.iloc[e-N:e] * s).reset_index(drop=True); x.to_pickle(f"{SP}/mine/x.pkl"); print("고를 수 있는 주", len(ok), "해", len(yr), "| 뽑음 (날짜 안 봄)")
