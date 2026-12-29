"""fear_calm.py 기준 7: 지금 6개 신호 통장(kr_fix 순서)의 맨 뒤에 공포 둔감 신호(속슬 > KORU > UPRO)를 넣으면 통장이 좋아지는지.
값은 15분봉 16:00 종가로 다시 잼(통장 시가 평가와 같은 자료). 돈 전부(두 다리)."""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; H = os.path.dirname(os.path.abspath(__file__)); sys.path[:0] = [H, os.path.join(H, "../strategy2b"), os.path.join(H, "../rsi/validate")]
import numpy as np, pandas as pd
with contextlib.redirect_stdout(io.StringIO()):
    import kr_fix; from many_pri import macct; from all6 import N
import fear_calm as FC
SP = sys.argv[1]; TR, C, pk, Y = kr_fix.load(); D = FC.load(); F = FC.fear_days(D["^VIX"])
def on15(s, X):
    q = C[s]; out = []
    for x in X.itertuples():
        d, e = x.d + pd.Timedelta(hours=16), x.e + pd.Timedelta(hours=16)
        i, j = q.index.searchsorted(d, side="right") - 1, q.index.searchsorted(e, side="right") - 1
        if i < 0 or j <= i: continue
        p, z = q.iloc[i], q.iloc[j]; r = z / p - 1 - FC.FEE; out.append(dict(d=d, e=e, r=r, w="매도", legs=[(d, e, r, p), (d, e, r, p)]))
    return pd.DataFrame(out)
A = {k: TR[k].r.mean() for k in N}; L = sorted(A, key=lambda k: -A[k])
for s, k in (("SOXL", "FS"), ("KORU", "FK"), ("UPRO", "FU")):
    TR[k] = on15(s, FC.trades(D[s], F)); C[k] = C[s]; print(k, "15분봉으로 다시 잰 것", len(TR[k]), f"{TR[k].r.mean():+.2%}")
for t0 in ("2024-12-24", "2026-01-01"):
    for n, LL in (("지금 6개", L), ("+ 공포 둔감(맨 뒤)", L + ["FS", "FK", "FU"]), ("+ 공포 둔감 속슬만(맨 뒤)", L + ["FS"])):
        e, dd, used, cut, v = macct({k: TR[k] for k in LL}, C, {k: i for i, k in enumerate(LL)}, t0); m = v.resample("ME").last().pct_change().dropna(); m = m[m.index <= "2026-12-31"]
        print(t0[:4], n, f"{e:+.0%} 낙폭 {dd:.0%} 나쁜 달 {m.min():+.1%} 손해 달 {(m < -.001).sum()}/{len(m)} | 산 것 {dict((k, x) for k, x in used.items() if k[0] == 'F')} 갈아탐 {cut} 월 {sum(used.values()) / len(m):.1f}번")
X = pd.concat([FC.trades(D[s], F).assign(s=s) for s in FC.MAIN]); U = [x for s in FC.U18 for x in [FC.trades(D[s], F)]]; U0 = [FC.trades(D[s], F, calm=False) for s in FC.U18]
print("안 본 18개: 덜 빠짐 있음", f"{pd.concat(U).r.mean():+.2%}", "없음", f"{pd.concat(U0).r.mean():+.2%}", "| 덜 빠짐이 나은 상품", sum(a.r.mean() > b.r.mean() for a, b in zip(U, U0)), "/ 18")
