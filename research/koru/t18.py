import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); rows = []
for x in [x for x in G.index if x >= pd.Timestamp("2026-06-02").date()]:
    k = day(x, B) if x >= B.index[0].date() else day(x, E, 3); k = day(x, yk) if k is None else k; q = sh(x)
    if k is None or q is None: continue
    w = k.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill(); gp = np.array([G.삼[x], G.닉[x]])
    for h in ("09:01", "09:02", "09:03"):
        a = T(x, h); mv = np.array([z.o[a] - 1 for z in q]); z = w[a:T(x, "09:14")]; rows.append(dict(d=x, h=h, av=((1 + gp) * (1 + mv) - 1).mean(), mn=mv.min(), 이미=w.o[a] - 1, 뒤=w.o[T(x, "09:15")] / w.o[a] - 1, 최고=z.h.max() / w.o[a] - 1, 최저=z.l.min() / w.o[a] - 1, **{f"익{int(t*100)}": ex(w, x, h, t, .9, end="09:14") for t in (.01, .02, .03)}, 끝까지=w.o[T(x, "09:15")] / w.o[a] - 1 - FEE))
R = pd.DataFrame(rows); cut = pd.Timestamp("2026-10-01").date(); p = lambda v: f"{v.mean():+.2%}"
for cn, c in (("평균 +1.3%↑", R.av >= .013), ("1.3% 조건 없음", R.av > -9)):
    for t in (0, .003, .005, .007, .01):
        q = R[c & (R.mn > t)].drop_duplicates("d")
        if len(q) < 3: print(cn, t, len(q)); continue
        v = q.익1; print(f"{cn} 둘 다 9시보다 +{t:.1%}↑ {len(q)}번 | 코루: 살 때 이미 {p(q.이미)}, 산 뒤 15분까지 {p(q.뒤)}, 최고 {q.최고.median():+.1%} 최저 {q.최저.median():+.1%} | " + " ".join(f"{m} {g(q[m])}" for m in ("익1", "익2", "익3", "끝까지")) + f" | 10월~ 익1 {g(v[q.d>=cut])} 익2 {g(q.익2[q.d>=cut])} / 6~9월 익1 {g(v[q.d<cut])} 익2 {g(q.익2[q.d<cut])}")
q = R[(R.av >= .013) & (R.mn > 0)].drop_duplicates("d"); v = q.익1; print("0.16 풀이: 이긴", (v > 0).sum(), f"번 x {v[v>0].mean():+.2%}, 진 {(v<=0).sum()}번 x {v[v<=0].mean():+.2%}, 합 {v.sum():+.2%} / {len(v)}번 | 수수료 전 평균 {v.mean()+FEE:+.2%}"); print("30번 뒤 1/1 투자 누적", f"{(1+v).prod()-1:+.1%}", "10월~", f"{(1+v[q.d>=cut]).prod()-1:+.1%}"); s = R[(R.mn > .005)].drop_duplicates("d"); print(s.tail(12)[["d", "h", "av", "mn", "이미", "최고", "최저", "익1", "익2", "끝까지"]].assign(**{c: (s[c] * 100).round(1) for c in ("av", "mn", "이미", "최고", "최저", "익1", "익2", "끝까지")}).to_string(index=False))
