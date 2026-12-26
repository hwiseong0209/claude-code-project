"""12/26 사용자 생각: 봉이 끝나자마자 사람들이 몰리니 미리 사는 게 낫다. 확인: RSI 30 이하로 처음 끝난 봉 직후의 가격·거래량을 (1) 같은 시각에 끝난 보통 봉, (2) RSI 30~40으로 끝난 봉과 비교. 몰림이 있으면 직후 가격이 비교보다 뚜렷이 오르고 첫 1~3분 거래량 비율이 커야 함."""
import sys, os, contextlib, io, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()): from early5 import *
V = pd.read_pickle(f"{SP}/x/soxl1m.pkl"); V.index = V.index.tz_localize(None) if V.index.tz is not None else V.index; vc = "v" if "v" in V else ("volume" if "volume" in V else None); vv = V[vc].reindex(zt).values if vc else None
H = (0, 1, 2, 3, 5, 10, 30, 60); O = []
for i in range(40, p.n - 1):
    if not p.h[i]: continue
    e = p.e[i]; k = zt.searchsorted(e)
    if k >= len(zt) - 70 or zt[k] - e > 3 * M1 or p.K[i] - p.K[i - 1] < 30: continue
    f = {m: p.zc[zt.searchsorted(e + (m + 1) * M1) - 1] / p.c[i] - 1 for m in H}; a = zt.searchsorted(e - 5 * M1); b5 = p.c[i] / p.zc[max(a - 1, 0)] - 1; vr = np.nan
    if vv is not None: x1, x0 = np.nansum(vv[k:zt.searchsorted(e + 3 * M1)]) / 3, np.nansum(vv[zt.searchsorted(e - 30 * M1):k]) / 30; vr = x1 / x0 if x0 > 0 else np.nan
    O.append(dict(i=i, h=e.hour, r=p.r[i], pr=p.r[i - 1], b5=b5, o=p.zo[k] / p.c[i] - 1, vr=vr, **{f"m{m}": f[m] for m in H}))
D = pd.DataFrame(O); S = D[(D.r <= 30) & (D.pr > 30)]; L = D[(D.r > 30) & (D.r <= 40)]; Z = D[(D.r > 40)]; cols = ["b5", "o"] + [f"m{m}" for m in H]
W = lambda G: (G.groupby("h")[cols + ["vr"]].mean().mul(S.h.value_counts(normalize=True), axis=0)).sum()
print("신호 봉(바로 이어서 거래된 것만)", len(S), "끝난 시각(뉴욕)", S.h.value_counts().sort_index().to_dict())
for n, x in (("신호 봉 평균", S[cols].mean()), ("신호 봉 중간", S[cols].median()), ("RSI 30~40 봉(같은 시각)", W(L)), ("보통 봉(같은 시각)", W(Z))): print(f"{n:22s}", {("끝나기 전 5분" if c == "b5" else "첫 거래" if c == "o" else f"{int(c[1:]) + 1}분 뒤"): f"{x[c]:+.2%}" for c in cols})
print("오른 비율(신호 봉)", {f"{m + 1}분": f"{(S[f'm{m}'] > 0).mean():.0%}" for m in H}); g = S[[f"m{m}" for m in H]]; print("평균/오차 t", {f"{int(c[1:]) + 1}분": round(g[c].mean() / g[c].std() * len(g) ** .5, 1) for c in g})
print("직후 3분 거래량 ÷ 앞 30분 평균: 중간값", "신호", round(S.vr.median(), 2), "30~40", round(L.vr.median(), 2), "보통", round(Z.vr.median(), 2)); print("  시각별 신호/보통", {int(h): (round(S.vr[S.h == h].median(), 2), round(Z.vr[Z.h == h].median(), 2), int((S.h == h).sum())) for h in sorted(S.h.unique())})
for hu in (0, 1, 2, 4): show(f"끝난 뒤, 알림 받고 {hu}분 만에", run(0, 0, human=hu))
for hu in (0, 1, 2, 4): show(f"5분 전, 알림 받고 {hu}분 만에", run(5, 0, human=hu))
