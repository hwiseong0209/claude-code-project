"""12/26 사용자 생각: 수익권에 가면 손절선을 본절(평단+수수료 0.2%)로 올린다. 결과 보기 전 기준:
판정은 안 본 12개. 합격 = (1) 한 번 평균이 지금 이상이거나, 10% 넘게 줄지 않으면서 큰 손절(-20%)이 20% 이상 줄고 (2) 12개 중 8개 이상 같은 방향 (3) 옆 기준도 같은 방향. 속슬 2년은 확인용.
수익권 = 4시간봉이 평단+수수료 위로 끝남, 또는 가격이 평단 +1/2/3/5/8%에 닿음. 본절은 닿으면 체결(건너뛰면 그 분 시가). 본절로 팔린 뒤에는 RSI가 30 위로 갔다 와야 새 신호. '2차 뒤만' = 2차까지 산 거래에만 적용."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from early_tp import *
def g4(p, tr=None, only2=False, mx=999, add=30):
    r, c, o, H, lo, K, zc, zo, n = p.r, p.c, p.o, p.h, p.lo, p.K, p.zc, p.zo, p.n; T = []; i = 30; armed = True; N9 = 10**9
    while i < n - 1:
        if r[i] > 30: armed = True
        if not (armed and H[i] and r[i] <= 30): i += 1; continue
        p1 = c[i]; p2 = 0; av = p1; lim = p1 * .8; j = i; s = 0; why = "보유"; x = c[-1]; on = False
        while j + 1 < n:
            j += 1; q = zc[K[j - 1]:K[j]]; be = av * (1 + FEE); ok = tr is not None and (p2 or not only2); a = np.argmax(q <= lim) if lo[j] <= lim else N9; b = N9
            if ok and len(q):
                k = 0 if on else N9
                if not on and tr != "bar": w = np.where(q >= av * (1 + tr))[0]; k = w[0] + 1 if len(w) else N9; on = k < N9 and k <= a
                if k < N9: w = np.where(q[k:] <= be)[0]; b = k + w[0] if len(w) else N9
            if min(a, b) < N9:
                if b <= a: x = min(be, zo[K[j - 1] + b]) if zo[K[j - 1] + b] > 0 else be; why = "본절"
                else: x = q[a]; why = "손절"
                break
            if H[j]:
                pr = c[j] / av - 1 - FEE > 0
                if r[j] >= 40 and pr: x = c[j]; why = "매도"; break
                if ok and tr == "bar" and pr: on = True
                s += 1
                if not p2 and s <= mx and c[j] < o[j] and r[j] <= add and r[j] < r[i] and c[j] < p1: p2 = c[j]; av = 2 / (1 / p1 + 1 / p2); on = False
        T.append((p.e[i], .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0), why, bool(p2))); armed = r[j] > 30 if why != "손절" else False; i = j + 1
    return pd.DataFrame(T, columns="d r why add".split())
if __name__ == "__main__":
    M = L[1:] + [(s, p) for s, p in X(4).map(one, ["FAS", "TNA", "UPRO", "SPXL", "LABU", "YINN", "NVDL", "TSLL"]) if p is not None]; print("안 본 자료", len(M)); V = [("지금(본절 없음)", None, False), ("4시간봉이 수익이면", "bar", False), ("+1% 닿으면", .01, False), ("+2% 닿으면", .02, False), ("+3% 닿으면", .03, False), ("+5% 닿으면", .05, False), ("+8% 닿으면", .08, False), ("2차 뒤만, 봉 수익", "bar", True), ("2차 뒤만, +2%", .02, True), ("2차 뒤만, +3%", .03, True), ("2차 뒤만, +5%", .05, True)]
    for bn, mx, ad in (("언제든 2차", 999, 30), ("지금 봇(다음 봉 26)", 1, 26)):
        R0 = {n: g4(p, None, False, mx, ad) for n, p in M}; print("##", bn)
        for m, tr, o2 in V:
            G = {n: g4(p, tr, o2, mx, ad) for n, p in M}; A = pd.concat(G.values()); up = sum(G[n].r.mean() > R0[n].r.mean() for n in G); z = g4(L[0][1], tr, o2, mx, ad); A4 = pd.concat([G[n] for n, _ in M[:4]])
            print(f"  {m:14s} 안 본 12개 {len(A)}번 평균 {A.r.mean():+.2%} 합 {A.r.sum():+.0%} 승 {(A.r > .001).mean():.0%} 큰 손절 {(A.why == '손절').sum()} 본절 {(A.why == '본절').sum()} 나은 상품 {up}/12 | 출렁 4개 {A4.r.mean():+.2%} || 속슬 2년 {len(z)}번 {z.r.mean():+.2%} 승 {(z.r > .001).mean():.0%} 전액 {np.prod(1 + z.r) - 1:+.0%} 낙폭 {dd(z.r):.0%} 손절 {(z.why == '손절').sum()} 본절 {(z.why == '본절').sum()}")
    p = L[0][1]; a, b = g4(p).set_index("d"), g4(p, "bar").set_index("d"); print("속슬 2년 큰 손절", [(str(d)[2:13], f"{a.r[d]:+.1%}→{b.r[d]:+.1%} {b.why[d]}") for d in a.index[a.why == "손절"] if d in b.index]); print("본절로 잘린 큰 수익", sorted([(f"{a.r[d]:+.1%}→{b.r[d]:+.1%}", str(d)[2:13]) for d in a.index if d in b.index and b.why[d] == "본절" and a.r[d] > .03], key=lambda x: -float(x[0].split("%")[0]))[:6])
