"""taps.py 이어서: 미리 롱을 '같은 손절폭으로 아무 날 산 것'과 비교, 손절 위치 비교, 20일 안에 겹친 자리는 하나로"""
import sys, io, contextlib, numpy as np, pandas as pd
SP, PB, TOL = sys.argv[1], sys.argv[2], sys.argv[3]; buf = io.StringIO()
with contextlib.redirect_stdout(buf): exec(open(f"{SP}/tp/taps.py").read())
rng = np.random.default_rng(0)
def trade(j, sd, tg=.10):                      # j일 종가 매수, 지수 -sd 손절, +tg 익절, 65일
    b, p = C[j], TQ[j]; s, t = b * (1 - sd), b * (1 + tg)
    for e in range(j + 1, min(N, j + 66)):
        if L[e] <= s: return net(p, tq(e, min(O[e], s)))
        if H[e] >= t: return net(p, tq(e, max(O[e], t)))
    return net(p, TQ[min(N - 1, j + 65)])
def thin(x):
    out, last = [], -99
    for r in x.sort_values("j").itertuples():
        if r.j - last >= 20: out.append(r.Index); last = r.j
    return x.loc[out]
print(f"### 밀림 {PB} 범위 {TOL} (20일 안 겹침 제거)")
X = E[C[E.j] <= E.R * 1.01]                    # 두드린 날 종가가 아직 저항 근처(미돌파)인 것만
for nm, a, z in (("2000~", "2000", "2100"), ("86~99", "1986", "2000"), ("2013~", "2013", "2100"), ("최근2년", "2024-12-22", "2100")):
    x0 = X[(X.d >= a) & (X.d < z)]; days = np.where((dt >= a) & (dt < z) & (np.arange(N) < N - 67))[0]; print(f"[{nm}] 아무 날 +5% 먼저 {(A[a:z] == '상승').mean():.0%}")
    for lab, y in (("2번째", x0[x0.n == 2]), ("3번째 이상", x0[x0.n >= 3])):
        y = thin(y)
        if len(y) == 0: continue
        sd = [max(.01, min(.11, 1 - r.lo * .99 / C[r.j])) for r in y.itertuples()]; q = np.array([trade(r.j, s) for r, s in zip(y.itertuples(), sd)]); bs = np.array([trade(int(k), s) for s in sd for k in rng.choice(days, 60)])
        print(f"  {lab} {len(y)}번 +5% 먼저 {(y.res == '상승').mean():.0%} | 미리 롱 승 {(q > 0).mean():.0%} {q.mean()*100:+.1f} 최고2 제외 {np.sort(q)[:-2].mean()*100 if len(q) > 3 else 0:+.1f} 최악 {q.min()*100:.0f} (아무 날 {bs.mean()*100:+.1f}, z {(q.mean() - bs.mean()) / (bs.std() / np.sqrt(len(q))):+.1f})")
