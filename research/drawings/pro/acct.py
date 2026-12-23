import sys, numpy as np, pandas as pd; SP = sys.argv[1]; a = pd.read_pickle(f"{SP}/pro/luk_stk.pkl"); D = pd.read_pickle(f"{SP}/pro/stk.pkl"); days = D["AAPL"].index; days = days[days >= "2000"]
a["e"] = [D[t].index[min(D[t].index.get_loc(d) + m, len(D[t]) - 1)] for t, d, m in zip(a.t, a.d, a.m)]
for slot in (3, 5, 10):
    cur, op, s, n = 1., [], [], 0; by = dict(list(a.sort_values(["d", "risk"]).groupby("d")))
    for d in days:
        for o in [o for o in op if o[0] <= d]: cur += o[1] * o[2]; op.remove(o)
        if d in by:
            for q in by[d].itertuples():
                if len(op) < slot: op.append((q.e, cur / slot, q.r)); n += 1
        s.append(cur)
    s = pd.Series(s, days); f = lambda u: (u.iloc[-1] / u.iloc[0]) ** (365.25 / (u.index[-1] - u.index[0]).days) - 1; print(f"한 번에 1/{slot}: 연 {f(s):.1%} 최대낙폭 {(s/s.cummax()-1).min():.0%} | 최근 2년 연 {f(s[s.index >= '2024-12-22']):.1%} | 1년 {n/27:.0f}번")
r = a.sort_values("d").r; print("연속 손절 최장", max(len(z) for z in "".join("1" if v > 0 else "0" for v in r).split("1")), "큰 판 5개", a.sort_values("r").tail(5)[["t", "d", "r"]].round(2).values.tolist()); y = a.groupby(a.d.dt.year).r.agg(["size", "sum"]); print({k: (int(v['size']), round(v['sum'] * 100)) for k, v in y.iterrows()})
out = []
for t, d in D.items():
    c = d.c; e9, e21, e50 = (c.ewm(span=k, adjust=False).mean() for k in (9, 21, 50)); i = -1
    if c.iloc[i] > e50.iloc[i] and e9.iloc[i] > e21.iloc[i] > e21.iloc[i-5] and ((d.h / d.l) - 1).tail(20).mean() > .04 and c.pct_change(63).iloc[i] > .3 and (c * d.v).tail(20).mean() > 2e7: q = 9 - int(np.argmax(d.h.tail(10).values)); out.append((t, d.index[-1].strftime("%m-%d"), round(c.iloc[i], 2), f"3달 {c.pct_change(63).iloc[i]:+.0%}", f"고점 뒤 {q}일", f"9일선 {e9.iloc[i]:.2f}", f"21일선 {e21.iloc[i]:.2f}"))
print("지금 추세 조건 맞는 종목", len(out)); [print("  ", *z) for z in out]
