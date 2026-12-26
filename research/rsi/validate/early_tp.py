"""12/26 사용자 생각: 2차까지 샀을 때는 익절을 빨리. 결과 보기 전 기준:
바탕 = 언제든 2차(음봉, 1차보다 RSI·가격 낮음, 한 번), 손절 1차 -20%. 1차만 있을 때 매도는 그대로(RSI 40+수익). 2차 뒤 매도만 바꿈: RSI 40/38/35/33/30 + 수익, 봉 끝 수익이면 바로, 평단 +1/2/3/5% 닿으면 바로.
판정은 안 본 자료(속슬 2024, KORU, TECL, TQQQ + 다른 3배 8종)로. 합격 = (1) 안 본 자료 전체 한 번 평균이 지금 이상이거나, 평균이 10% 넘게 줄지 않으면서 손절 횟수가 20% 이상 줄고 (2) 12개 중 8개 이상 같은 방향 (3) 옆 숫자도 같은 방향. 속슬 2년은 확인용. 매도 뒤 RSI가 아직 30 이하면 30 위로 갔다 와야 새 신호."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); import add_any as Q; from add_any import *; from multiprocessing import Pool; from concurrent.futures import ThreadPoolExecutor as X
def g3(p, s2=40, tp=None, mx=999, add=30):
    r, c, o, H, lo, K, zc, n = p.r, p.c, p.o, p.h, p.lo, p.K, p.zc, p.n; T = []; i = 30; armed = True
    while i < n - 1:
        if r[i] > 30: armed = True
        if not (armed and H[i] and r[i] <= 30): i += 1; continue
        p1 = c[i]; p2 = 0; av = p1; lim = p1 * .8; j = i; s = 0; why = "보유"; x = c[-1]
        while j + 1 < n:
            j += 1; q = zc[K[j - 1]:K[j]] if lo[j] <= lim or (tp and p2) else None; a = b = 10**9
            if lo[j] <= lim: a = np.argmax(q <= lim)
            if tp and p2 and q is not None and len(q): g = av * (1 + tp + FEE); w = np.where(q >= g)[0]; b = w[0] if len(w) else b
            if min(a, b) < 10**9: x, why = (q[a], "손절") if a < b else (max(g, q[0]) if b == 0 else g, "매도"); break
            if H[j]:
                if (r[j] >= (s2 if p2 else 40)) and c[j] / av - 1 - FEE > 0: x = c[j]; why = "매도"; break
                s += 1
                if not p2 and s <= mx and c[j] < o[j] and r[j] <= add and r[j] < r[i] and c[j] < p1: p2 = c[j]; av = 2 / (1 / p1 + 1 / p2)
        T.append((p.e[i], .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0), why, bool(p2), (p.e[j] - p.e[i]).total_seconds() / 86400)); armed = why == "매도" and r[j] > 30; i = j + 1
    return pd.DataFrame(T, columns="d r why add day".split())
def dd(r): e = np.cumprod(1 + np.asarray(r)); return (e / np.maximum.accumulate(np.r_[1, e])[1:] - 1).min()
MODES = [("지금 RSI 40", 40, None), ("RSI 38", 38, None), ("RSI 35", 35, None), ("RSI 33", 33, None), ("RSI 30", 30, None), ("봉 끝 수익이면", 0, None), ("평단 +5%", 40, .05), ("평단 +3%", 40, .03), ("평단 +2%", 40, .02), ("평단 +1%", 40, .01)]
def one(s):
    try: return s, P(dl(s)[1])
    except Exception as e: return s, None
if __name__ == "__main__":
    M = L[1:] + [(s, p) for s, p in X(4).map(one, ["FAS", "TNA", "UPRO", "SPXL", "LABU", "YINN", "NVDL", "TSLL"]) if p is not None]; print("안 본 자료", [n for n, _ in M])
    for bn, mx, ad in (("언제든 2차", 999, 30), ("지금 봇(다음 봉 26)", 1, 26)):
        R0 = {n: g3(p, 40, None, mx, ad) for n, p in M}; B = pd.concat(R0.values()); print("##", bn)
        for m, s2, tp in MODES:
            G = {n: g3(p, s2, tp, mx, ad) for n, p in M}; A = pd.concat(G.values()); A4 = pd.concat([G[n] for n, _ in M[:4]]); k = A[A["add"]]; up = sum(G[n].r.mean() > R0[n].r.mean() for n in G); z = g3(L[0][1], s2, tp, mx, ad)
            print(f"  {m:12s} 안 본 12개 {len(A)}번 평균 {A.r.mean():+.2%} 손절 {(A.why == '손절').sum()}번 | 2차 산 것 {len(k)}번 승 {(k.r > 0).mean():.0%} 평균 {k.r.mean():+.2%} 보유 {k.day.median():.1f}일 | 지금보다 나은 상품 {up}/12 | 출렁이는 4개 {A4.r.mean():+.2%} 손절 {(A4.why == '손절').sum()} || 확인: 속슬 2년 {z.r.mean():+.2%} 승 {(z.r > 0).mean():.0%} 전액 {np.prod(1 + z.r) - 1:+.0%} 낙폭 {dd(z.r):.0%} 손절 {(z.why == '손절').sum()}")
