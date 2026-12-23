"""사용자 방식 자동 작도기 v5 (v4 + 깨진 저점은 안 씀) (주봉, 미래 정보 없음).
- 앵커(사이클 시작) = 직전 52주 고점 대비 10% 이상 빠진 큰 스윙 저점(좌우 8주), 최근 5년 안
- 선 = 앵커에서, 그 뒤 확정된 더 높은 스윙 저점(좌우 4주) 중 기울기 최소인 저점을 지나는 직선
- 그 닿은 저점 뒤로 주봉 종가가 선 -1% 밑에서 마감했으면 그 선은 무효(새 저점이 확정되면 다시 그려짐)
- 유효한 선들 중 지금 가장 높은 선 = 가격에 가장 가까운 지지선"""
import numpy as np, pandas as pd
PA, PT, DD, LOOK = 8, 4, 0.10, 260
def weekly(D): return D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
def lines(W):
    L, H, C = W.l.values, W.h.values, W.c.values; n = len(L); out = [None] * n
    pa = [i for i in range(PA, n - PA) if L[i] == L[i - PA:i + PA + 1].min() and L[i] <= H[max(0, i - 52):i + 1].max() * (1 - DD)]
    pt = np.array([i for i in range(PT, n - PT) if L[i] == L[i - PT:i + PT + 1].min()])
    for t in range(60, n):
        best = None
        for a in pa:
            if a + PA > t - 1 or t - a > LOOK: continue
            if L[a + 1:t].min() < L[a]: continue                     # 앵커가 깨졌으면 안 씀
            ps = pt[(pt > a) & (pt + PT <= t - 1) & (L[pt] > L[a])]
            ps = np.array([p for p in ps if L[p + 1:t].min() >= L[p]], dtype=int)   # 깨진 저점은 안 씀
            if not len(ps): continue
            sl = (L[ps] - L[a]) / (ps - a); k = int(np.argmin(sl)); m = sl[k]; c = L[a] - m * a
            seg = np.arange(int(ps[k]) + 1, t)
            if len(seg) and (C[seg] < (m * seg + c) * 0.99).any(): continue
            v = m * t + c
            if best is None or v > best[0]: best = (v, m, c, a, int(ps[k]))
        if best: out[t] = best[1:]
    return out
