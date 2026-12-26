"""12/26 사용자 생각: 2차까지 산 뒤에는 RSI 37부터 분할매도. 결과 보기 전 기준: 판정은 안 본 12개의 2차까지 산 거래. 합격 = 한 번 평균이 지금 이상, 12개 중 8개 이상 같은 방향(변화 없는 상품은 뺌, 그래도 8개), 옆 숫자(36·38)도 같은 방향. 속슬 2년은 확인용.
각 조각은 4시간봉 종가 RSI가 그 숫자 이상이고 평단+수수료보다 비쌀 때 판다. 손절(1차 -20%)은 남은 것 전부. 1차만 산 거래는 지금처럼 40에 전부."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early_tp import *
def g5(p, legs=((1, 40),), mx=1, add=26):
    r, c, o, H, lo, K, zc, n = p.r, p.c, p.o, p.h, p.lo, p.K, p.zc, p.n; T = []; i = 30; armed = True
    while i < n - 1:
        if r[i] > 30: armed = True
        if not (armed and H[i] and r[i] <= 30): i += 1; continue
        p1 = c[i]; p2 = 0; av = p1; lim = p1 * .8; j = i; s = 0; why = "보유"; left = [(1, 40)]; got = 0.; ret = lambda x: .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0)
        while j + 1 < n:
            j += 1
            if lo[j] <= lim: q = zc[K[j - 1]:K[j]]; got += sum(w for w, _ in left) * ret(q[np.argmax(q <= lim)]); left = []; why = "손절"; break
            if H[j]:
                if c[j] / av - 1 - FEE > 0: got += sum(w for w, l in left if r[j] >= l) * ret(c[j]); left = [(w, l) for w, l in left if r[j] < l]
                if not left: why = "매도"; break
                s += 1
                if not p2 and s <= mx and c[j] < o[j] and r[j] <= add and r[j] < r[i] and c[j] < p1: p2 = c[j]; av = 2 / (1 / p1 + 1 / p2); left = list(legs)
        if left: got += sum(w for w, _ in left) * ret(c[-1])
        T.append((p.e[i], got, why, bool(p2), (p.e[j] - p.e[i]).total_seconds() / 86400)); armed = why == "매도" and r[j] > 30; i = j + 1
    return pd.DataFrame(T, columns="d r why add day".split())
if __name__ == "__main__":
    M = L[1:] + [(s, p) for s, p in X(4).map(one, ["FAS", "TNA", "UPRO", "SPXL", "LABU", "YINN", "NVDL", "TSLL"]) if p is not None]; h, t = .5, 1 / 3
    V = [("지금: 40 전부", ((1, 40),)), ("37 절반, 40 절반", ((h, 37), (h, 40))), ("36 절반, 40 절반", ((h, 36), (h, 40))), ("38 절반, 40 절반", ((h, 38), (h, 40))), ("37 절반, 43 절반", ((h, 37), (h, 43))), ("37 절반, 45 절반", ((h, 37), (h, 45))), ("36 절반, 45 절반", ((h, 36), (h, 45))), ("38 절반, 45 절반", ((h, 38), (h, 45))), ("37·40·43 셋", ((t, 37), (t, 40), (t, 43))), ("37·40·45 셋", ((t, 37), (t, 40), (t, 45))), ("40 절반, 45 절반", ((h, 40), (h, 45))), ("37 전부", ((1, 37),)), ("45 전부", ((1, 45),))]
    for bn, mx, ad in (("지금 봇 2차(다음 봉 26)", 1, 26), ("언제든 2차", 999, 30)):
        z0 = g3(L[0][1], 40, None, mx, ad); assert np.allclose(z0.r, g5(L[0][1], ((1, 40),), mx, ad).r); print("##", bn, "(기준선은 전 코드와 같음)"); B = None
        for n, lg in V:
            G = {k: g5(p, lg, mx, ad) for k, p in M}; D = {k: g.r[g["add"]] for k, g in G.items()}; B = B or D; A = pd.concat(D.values()); w = pd.concat([g[g["add"]] for g in G.values()]); up, dn = sum(D[k].mean() > B[k].mean() + 1e-9 for k in D), sum(D[k].mean() < B[k].mean() - 1e-9 for k in D); a = g5(L[0][1], lg, mx, ad); q = a[a["add"]]
            print(f"  {n:14s} 안 본 {len(A)}번 평균 {A.mean():+.2%} 합 {A.sum():+.0%} 승 {(A > 0).mean():.0%} 손절 {(w.why == '손절').sum()} {w.day.mean():.1f}일 나은 {up} 못한 {dn} || 속슬 2년 {len(q)}번 평균 {q.r.mean():+.2%} 손해 {(q.r <= 0).sum()} | 전체 {len(a)}번 {a.r.mean():+.2%} | 속슬 2024 {len(D['속슬 2024'])}번 {D['속슬 2024'].mean():+.2%}")
