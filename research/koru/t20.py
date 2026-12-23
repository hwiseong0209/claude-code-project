import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); R = pd.read_pickle(f"{SP}/koru/R17.pkl"); cut = pd.Timestamp("2026-10-01").date()
def run(x, h):
    k = day(x, B) if x >= B.index[0].date() else day(x, E, 3); k = day(x, yk) if k is None else k; w = k.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill(); q = sh(x); a, e = T(x, h), T(x, "09:30"); p = w.o[a]; r = {}
    co, cc = w.o, w.c; s1 = [z.c / z.o - 1 for z in q]; av = (s1[0] + s1[1]) / 2
    def out(f, step=1, cap=e, start=a):
        t = start
        while t < cap:
            u = t + M1(step)
            if u > cap: break
            if f(t, u): return co[u] / p - 1 - FEE, (u - a).seconds // 60
            t = u
        return co[cap] / p - 1 - FEE, (cap - a).seconds // 60
    r["코루1분"] = out(lambda t, u: cc[t] < co[t]); r["코루1분(1센트↑)"] = out(lambda t, u: cc[t] < co[t] * .9985); r["삼닉평균1분"] = out(lambda t, u: av.get(t, 0) < 0); r["삼닉둘다1분"] = out(lambda t, u: max(z.get(t, 0) for z in s1) < 0)
    for n in (3, 5):
        b = T(x, "09:00") + M1(-(-(a.minute) // n) * n) if a.minute % n else a; r[f"코루{n}분"] = out(lambda t, u: cc[u - M1(1)] < (co[t] if t > a else p), n, e, b)
    hit = next((t for t in w[a:T(x, "09:14")].index if w.h[t] >= p * 1.01), None); r["1%뒤 첫음봉"] = out(lambda t, u: cc[t] < co[t], 1, e, hit) if hit is not None else (co[T(x, "09:15")] / p - 1 - FEE, (T(x, "09:15") - a).seconds // 60)
    return r
def tab(q, nm):
    o = [run(x, h) for x, h in zip(q.d, q.h)]; d = q.d.values; res = {}
    for m in o[0]:
        v = pd.Series([z[m][0] for z in o]); n = pd.Series([z[m][1] for z in o]); res[m] = v; L = d >= cut; print(f"{nm} {m:12s} {g(v)} | 이길때 {v[v>0].mean():+.2%} 질때 {v[v<=0].mean():+.2%} 최악 {v.min():+.1%} | 보유 {n.median():.0f}분 | 1%↑ 번 날 {(v>=.01).sum()} | 10~12월 {g(v[L])} | 6~9월 {g(v[~L])} | t {v.mean()/v.std()*len(v)**.5:.2f}")
    return res
c = (R.av >= .013) & (R.mn > 0); q = R[c].drop_duplicates("d").reset_index(drop=True); res = tab(q, "규칙"); tab(R[R.h == "09:02"].reset_index(drop=True), "아무날")
f = pd.DataFrame({"d": q.d, "h": q.h, **{k: (v * 100).round(1) for k, v in res.items()}}); print(f[f.d >= cut].to_string(index=False))
