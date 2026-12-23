"""가로 저항을 k번째 두드릴 때 뚫나? 일봉, 미래 정보 없음.
저항 = 고점에서 PB% 이상 밀려 확정된 고점. 다시 -TOL 안으로 오르면 두드림 한 번(그 전에 PB% 이상 밀렸어야 새 두드림). 종가가 저항 +1% 위면 뚫린 것으로 끝. 최근 250일.
결과: 두드린 그 순간부터 65일 안에 +5% 먼저 / -5% 먼저. 삼각형 = 밀린 저점들이 계속 높아짐"""
import sys, numpy as np, pandas as pd
SP, PB, TOL = sys.argv[1], float(sys.argv[2]), float(sys.argv[3]); FEE = .001
D = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1986-01-01":]; O, H, L, C = (D[z].values for z in "ohlc"); N = len(D); dt = D.index; pc = np.r_[np.nan, C[:-1]]
TQ = np.cumprod(1 + 3 * np.nan_to_num(C / pc - 1) - .01 / 252) * 100; net = lambda p, q: q * (1 - FEE) / (p * (1 + FEE)) - 1; tq = lambda i, x: TQ[i-1] * (1 + 3 * (x / pc[i] - 1))
def first(i, b, s0=1):
    for j in range(i + s0, min(N, i + 66)):
        if H[j] >= b * 1.05 and L[j] <= b * .95: return "없음"
        if H[j] >= b * 1.05: return "상승"
        if L[j] <= b * .95: return "하락"
    return "없음"
ev = []
# 확정 고점
i, pk = 1, 0; piv = []
while i < N:
    if H[i] >= H[pk]: pk = i
    elif L[i] <= H[pk] * (1 - PB): piv.append((pk, i)); lo = i; k = i + 1                 # 밀림 확정, 다음 반등 고점 찾기
    if piv and piv[-1][1] == i:
        while k < N and H[k] < L[lo] * (1 + PB):
            if L[k] < L[lo]: lo = k
            k += 1
        pk = min(k, N - 1); i = pk
    i += 1
for a, cf in piv:
    R = H[a]; lows = []; lo = L[a+1:cf+1].min(); n = 1; j = cf + 1; armed = True
    while j < min(N, a + 250):
        if armed and H[j] >= R * (1 - TOL):
            n += 1; lows.append(lo); ev.append((a, j, n, R, len(lows) >= 2 and all(np.diff(lows) > 0), lows[-1])); armed = False; top = H[j]
        if C[j] > R * 1.01: break
        if armed: lo = min(lo, L[j])
        else:
            top = max(top, H[j]); R = max(R, min(H[j], R * 1.01))
            if L[j] <= top * (1 - PB): armed = True; lo = L[j]
        j += 1
E = pd.DataFrame(ev, columns=["a", "j", "n", "R", "tri", "lo"]).sort_values(["j", "n"]).drop_duplicates("j", keep="last")
E["d"] = dt[E.j]; E["px"] = [max(O[j], r * (1 - TOL)) for j, r in zip(E.j, E.R)]; E["res"] = [first(j, C[j]) for j in E.j]
def tr(j, p, stop, i0, tgt=1.10):
    for e in range(j + i0, min(N, j + 66)):
        if L[e] <= stop: return net(p, tq(e, min(O[e], stop)))
        if H[e] >= tgt * ref: return net(p, tq(e, max(O[e], tgt * ref)))
    return net(p, TQ[min(N - 1, j + 65)])
pre, brk = [], []
for r in E.itertuples():
    ref = C[r.j]; pre.append(tr(r.j, TQ[r.j], max(r.lo, C[r.j] * .90) * .99, 1))            # 두드린 날 종가에 미리 롱, 직전 저점 -1% 손절
    b = next((e for e in range(r.j, min(N, r.j + 40)) if C[e] > r.R), None)                     # 종가로 뚫으면 롱, 저항 -1% 손절
    if b is None: brk.append(np.nan); continue
    ref = C[b]; brk.append(tr(b, TQ[b], r.R * .99, 1))
E["pre"], E["brk"] = pre, brk; A = pd.Series([first(i, C[i]) for i in range(N - 67)], index=dt[:N-67]); E = E[E.j < N - 67]
print(f"### 밀림 {PB:.0%}, 두드림 범위 {TOL:.1%}")
for nm, a, z in (("2000~", "2000", "2100"), ("86~99", "1986", "2000"), ("2013~", "2013", "2100")):
    x = E[(E.d >= a) & (E.d < z)]; b = A[a:z]; print(f"[{nm}] 아무 날: +5% 먼저 {(b == '상승').mean():.0%}")
    for lab, y in [(f"{k}번째", x[x.n == k]) for k in (2, 3)] + [("4번째 이상", x[x.n >= 4]), ("삼각형(저점 높아짐)", x[x.tri]), ("삼각형 4번 이상", x[x.tri & (x.n >= 4)])]:
        if len(y): print(f"  {lab}: {len(y)}번 +5% 먼저 {(y.res == '상승').mean():.0%} -5% 먼저 {(y.res == '하락').mean():.0%} | 미리 롱 승 {(y.pre > 0).mean():.0%} {y.pre.mean()*100:+.1f}% | 40일 안 돌파 {y.brk.notna().mean():.0%}, 돌파 롱 승 {(y.brk.dropna() > 0).mean():.0%} {y.brk.mean()*100:+.1f}%")
h = E[(E.d >= "2022-12-01") & (E.d <= "2023-06-01")]; print("H 근처:", [(str(t.d.date()), t.n, round(t.R), t.tri, t.res) for t in h.itertuples()])
