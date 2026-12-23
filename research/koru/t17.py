import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); rows = []
for x in [x for x in G.index if x >= pd.Timestamp("2026-06-02").date()]:
    k = day(x, B) if x >= B.index[0].date() else day(x, E, 3); k = day(x, yk) if k is None else k; q = sh(x)
    if k is None or q is None: continue
    w = k.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill(); gp = np.array([G.삼[x], G.닉[x]]); c1 = np.array([z.c.iloc[0] - 1 for z in q]); avg = (q[0].c + q[1].c) / 2
    for h in ("09:01", "09:02", "09:03"):
        a = T(x, h); mv = np.array([z.o[a] - 1 for z in q]); z = w[a:T(x, "09:15")]; rows.append(dict(d=x, h=h, av=((1 + gp) * (1 + mv) - 1).mean(), c1=c1.min(), mn=mv.min(), up=mv.mean(), kk=w.o[a] - 1, 익1=ex(w, x, h, .01, .9, end="09:14"), 익2=ex(w, x, h, .02, .9, end="09:14"), 꺾=trade(w, avg, a, None)[0], lo=z.l.min() / w.o[a] - 1))
R = pd.DataFrame(rows); R.to_pickle(f"{SP}/koru/R17.pkl"); c = R.av >= .013; cut = pd.Timestamp("2026-10-01").date()
for n, f in (("평균만 오르는 중(앞 결과)", c & (R.up > 0)), ("①첫 1분봉 둘 다 양봉", c & (R.c1 > 0)), ("①+살 때도 9시 위", c & (R.c1 > 0) & (R.mn > 0)), ("②살 때 둘 다 9시 위", c & (R.mn > 0)), ("③②+코루도 양봉", c & (R.mn > 0) & (R.kk > 0)), ("④하나라도 9시 아래", c & (R.mn <= 0)), ("1.3% 조건 없이 ②", R.mn > 0), ("1.3% 조건 없이 ①", R.c1 > 0)):
    q = R[f].drop_duplicates("d"); v = q.익1; print(f"{n:22s} {g(v)} (이긴 수 {(v>0).sum()}, 월 {len(q)/6.7:.1f}) | 10~12월 {g(v[q.d>=cut])} | 6~9월 {g(v[q.d<cut])} | 익2 {g(q.익2)} | 꺾임 {g(q.꺾)} | 질때 {v[v<=0].mean():+.2%} 최악 {v.min():+.1%} t {v.mean()/v.std()*len(v)**.5:.2f} 매수분 {q.h.value_counts().to_dict()}")
x = R[R.d == pd.Timestamp("2026-12-23").date()]; print((x.drop(columns=["d"]).set_index("h") * 100).round(2).to_string())
