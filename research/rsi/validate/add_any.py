"""12/26: 추매를 바로 다음 봉에서만(지금) vs 나중 봉에서도 허용(음봉 + RSI 26 이하 + 1차보다 RSI·가격 낮음, 한 번만). 기준(결과 보기 전): 본 자료 두 해와 안 본 자료 모두에서 한 번 평균이 높고 최악이 크게 나빠지지 않으면 바꿀 가치."""
import sys, os, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; h = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [h, h + "/../both"]; from core import *; from others import dl
def g2(p, mx=1, add=26):
    r, c, o, H, lo, K, zc, n = p.r, p.c, p.o, p.h, p.lo, p.K, p.zc, p.n; T = []; i = 30; armed = True
    while i < n - 1:
        if r[i] > 30: armed = True
        if not (armed and H[i] and r[i] <= 30): i += 1; continue
        p1 = c[i]; p2 = 0; av = p1; lim = p1 * .8; j = i; s = 0; why = "보유"; x = c[-1]; at = None
        while j + 1 < n:
            j += 1
            if lo[j] <= lim: q = zc[K[j - 1]:K[j]]; x = q[np.argmax(q <= lim)]; why = "손절"; break
            if H[j]:
                if r[j] >= 40 and c[j] / av - 1 - FEE > 0: x = c[j]; why = "매도"; break
                s += 1
                if not p2 and s <= mx and c[j] < o[j] and r[j] <= add and r[j] < r[i] and c[j] < p1: p2 = c[j]; at = j; av = 2 / (1 / p1 + 1 / p2)
        T.append((p.e[i], .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0), why, bool(p2), p2, p.e[at] if at else None)); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d r why add p2 at".split())
D = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); S = D["SOXL"]; J = pd.read_pickle(f"{SP}/x/J.pkl"); L = [("속슬 2년", P(J)), ("속슬 2024", P(S[S.index < pd.Timestamp("2024-12-24", tz="America/New_York")])), ("KORU", P(dl("KORU")[1])), ("TECL", P(D["TECL"])), ("TQQQ", P(D["TQQQ"]))]
if __name__ == "__main__":
    for n, p in L:
        print("##", n)
        for t, m in (("다음 봉만(지금)", 1), ("3번째 봉까지", 3), ("언제든", 999)): a = g2(p, m); k = a.d < "2025-12-24"; print(f"  {t:12s}", st(a.r), f"추매 {int(a['add'].sum())}번", (f"| 앞해 {a.r[k].mean():+.2%} 뒷해 {a.r[~k].mean():+.2%} | " if n == "속슬 2년" else "| ") + "손절 " + str(list(a.r[a.why == "손절"].map("{:+.1%}".format))))
    p = L[0][1]; a, b = g2(p, 1).set_index("d"), g2(p, 999).set_index("d"); print("달라진 거래", [(str(d)[2:13], f"{a.r[d]:+.1%}→{b.r[d]:+.1%}", a.why[d], b.why[d], f"추매 {b.p2[d]:.2f} {str(b['at'][d])[5:16]}") for d in b.index if d in a.index and b["add"][d] and not a["add"][d]])
