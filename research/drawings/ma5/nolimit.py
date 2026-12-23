import sys, io, contextlib, numpy as np, pandas as pd; SP = sys.argv[1]; q = contextlib.redirect_stdout(io.StringIO()); q.__enter__()
exec(open(f"{SP}/ma5/soxl.py").read().split("def eq")[0]); m = {200: m2, 60: m6}; st, S_ = set(), []
for d in X.index:
    for k in (200, 60):
        if k in st and c[d] > m[k][d]: st.discard(k)
        if f(m[k])[d] if False else HF[k][d] if "HF" in globals() else (HF := {z: f(m[z]) for z in m})[k][d]: st.add(k)
    S_.append((200 in st, bool(st)))
S_ = pd.DataFrame(S_, index=X.index, columns=["이백", "둘중"]); HDs = {"없음": np.zeros(len(I), bool), "5거래일": HD.copy(), "200일선 뚫을 때까지": S_.이백.reindex(I, method="ffill").values.astype(bool), "막힌 선 다 뚫을 때까지": S_.둘중.reindex(I, method="ffill").values.astype(bool)}; run0 = run
src = open(f"{SP}/ma5/soxl.py").read(); body = src[src.index("def run"):src.index("def eq")].replace("range(1, 6)", "range(1, 400)"); exec(body); runL, runL5 = run, run0; L_ = {}
for n, h in HDs.items(): HD = h; L_[n] = {lab: run(.04, 2, s, True) for lab, s in (("5년", "2021-12-22"), ("2012~", "2012-01-01"))}
ns = {"sys": sys, "np": np, "pd": pd}; b = open(f"{SP}/ma5/soxs.py").read().split("def eq")[0]; exec(b, ns); SH5 = ns["run"](.05, 1, "2021-12-22"); exec(b[b.index("def run"):].replace("range(1, 6)", "range(1, 400)"), ns); SH = {lab: ns["run"](.05, 1, s) for lab, s in (("5년", "2021-12-22"), ("2011~", "2011-01-01"))}
q.__exit__(None, None, None); W = lambda r: f"이길때 {r[r>0].mean():+.1%} 질때 {r[r<=0].mean():+.1%} 최악 {r.min():.0%}"
for n in L_:
    for lab, a in L_[n].items(): r = a.g - .0008; print(f"속슬 제한 없음 | 나스닥 쉬기: {n} | {lab}", g(r), W(r), f"보유 평균 {a.n.mean():.1f}일 최장 {a.n.max()}일")
for lab, a in SH.items(): print("SOXS 제한 없음", lab, g(a.g), W(a.g), f"보유 평균 {a.n.mean():.1f} 최장 {a.n.max()}")
print("   (5일 제한이던 때 SOXS)", g(SH5.g))
for n in ("없음", "막힌 선 다 뚫을 때까지"):
    a = L_[n]["5년"].copy(); a["g"] -= .0008; Z = pd.concat([a, SH["5년"]]).sort_values("e")
    for w in (.33, .5, 1.): e = (1 + w * Z.g).cumprod(); print(n, f"합계 {len(Z)}번 {(Z.g>0).mean():.0%} 비중 {w:.0%}: 연 {(e.iloc[-1]**.2-1):.1%} 낙폭 {(e/e.cummax().clip(lower=1)-1).min():.0%} 최근1년 빼면 연 {((1+w*Z.g[Z.e<'2025-12-22']).prod()**.25-1):.1%}")
print("지금 막힘 상태", S_.tail(3).values.tolist(), "나스닥", round(c.iloc[-1], 1), "60/200", round(m6.iloc[-1], 1), round(m2.iloc[-1], 1), "속스", round(sx.c.iloc[-1], 2), sx.index[-1].date())
