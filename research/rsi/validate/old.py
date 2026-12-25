"""F4: 분봉 없는 2010~2023 속슬. 하루를 시가·종가 두 점으로 보고 둘 다에서 매매(전 시험은 종가만 써서 신호 절반을 놓침). RSI 길이는 진짜 240분 RSI와 가장 가까운 7(수익 안 봄). 손절은 하루 저가로 확인(닿으면 -20% 또는 시가가 더 낮으면 시가)."""
import sys, os, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from core import wilder, FEE, st, go as G4, P, R
D = pd.read_pickle(f"{SP}/x/daily3x.pkl")
def go(d, buy=30, add=26, sell=40, stop=.2, ent=None, n=7):
    v = np.column_stack([d.o.values, d.c.values]).ravel(); lo = np.column_stack([d.o.values, d.l.values]).ravel(); lo = np.minimum(lo, v); r = wilder(v, n); T = []; i = 30; armed = True; q = 0; N = len(v)
    while i < N - 1:
        if ent is not None:
            if q >= len(ent): break
            i = ent[q]; q += 1
        else:
            if r[i] > buy: armed = True
            if not (armed and r[i] <= buy): i += 1; continue
        p1 = v[i]; p2 = 0; av = p1; lim = p1 * (1 - stop); x = v[-1]; why = "보유"; j = i
        while j + 1 < N:
            j += 1
            if lo[j] <= lim: x = min(lim, v[j]) if j % 2 == 0 else lim; why = "손절"; break
            if r[j] >= sell and v[j] / av - 1 - FEE > 0: x = v[j]; why = "매도"; break
            if j == i + 1 and v[j] < v[i] and r[j] <= add and r[j] < r[i]: p2 = v[j]; av = 2 / (1 / p1 + 1 / p2)
        T.append((d.index[i // 2], .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0))); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns=["d", "r"])
if __name__ == "__main__":
    S = D["SOXL"]; J = pd.read_pickle(f"{SP}/x/J.pkl"); a = go(S); real = [J.index[0]]; p = P(J); t4 = {p.t[x[0]].date() for x in G4(p)}; z = a[a.d >= "2024-12-24"]; print("흉내 확인(최근 2년):", st(z.r), "| 진짜", st(R(G4(p))), "| 진짜 신호 날 중 하루 안에 잡은 것", sum(any(abs((pd.Timestamp(x) - y).days) <= 1 for y in z.d) for x in t4), "/", len(t4))
    w = [i for i in range(60, 2 * len(S) - 2)]; g = go(S, ent=w)
    for u, e in (("2010-03", "2012"), ("2013", "2015"), ("2016", "2018"), ("2019", "2021"), ("2022", "2023"), ("2010-03", "2023")): m = (a.d >= u) & (a.d < str(int(e) + 1)); k = (g.d >= u) & (g.d < str(int(e) + 1)); h = S.c[(S.index >= u) & (S.index < str(int(e) + 1))]; print(f"F4 {u}~{e}", st(a.r[m]), "| 아무 때", f"{g.r[k].mean():+.2%}", "| 보유", f"{h.iloc[-1] / h.iloc[0] - 1:+,.0%} 낙폭 {(h / h.cummax() - 1).min():.0%}")
    y = a[a.d < "2024"]; print("해마다", {int(k): f"{len(v)}번 {np.prod(1 + v) - 1:+.0%}" for k, v in y.groupby(y.d.dt.year).r}); print("플러스 해", sum(np.prod(1 + v) > 1 for _, v in y.groupby(y.d.dt.year).r)); v = y.r.values; b = np.random.default_rng(1).choice(v, (20000, len(v))).mean(1); print("2010~2023 평균 90% 범위", f"{np.quantile(b, .05):+.2%} ~ {np.quantile(b, .95):+.2%}")
