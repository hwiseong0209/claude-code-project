import sys, numpy as np, pandas as pd; SP = sys.argv[1]; X = pd.read_pickle(f"{SP}/koru/R25.pkl"); R = pd.read_pickle(f"{SP}/koru/R23.pkl").set_index("d"); G = pd.read_pickle(f"{SP}/koru/G1d.pkl"); Z = "Asia/Seoul"; T = lambda x, h: pd.Timestamp(f"{x} {h}", tz=Z); FEE = .002; cut = pd.Timestamp("2026-10-01").date()
print(type(G), list(getattr(G, "columns", [])), G.index[-2:]); g = lambda v: f"{len(v):3d}번 {(v>0).mean():4.0%} {v.mean():+.2%} t{v.mean()/v.std()*len(v)**.5:+.1f}" if len(v) > 1 else f"{len(v)}번 " + " ".join(f"{q:+.1%}" for q in v)
C = {"아무 날": lambda s, h: s > -9, "평균 1.3↑": lambda s, h: (s + h) / 2 >= .013, "평균 2↑": lambda s, h: (s + h) / 2 >= .02, "둘 다 1.5↑": lambda s, h: np.minimum(s, h) >= .015, "닉스 1.3↑": lambda s, h: h >= .013, "닉스 1.5↑": lambda s, h: h >= .015, "닉스 2↑": lambda s, h: h >= .02, "삼전 1.5↑": lambda s, h: s >= .015, "닉스 1.5↑ 삼전 1.5↓": lambda s, h: (h >= .015) & (s < .015), "삼전 1.5↑ 닉스 1.5↓": lambda s, h: (s >= .015) & (h < .015)}
K = pd.read_pickle(f"{SP}/koru/KORU_pol1m.pkl"); K.columns = [c.lower()[0] if c.lower() in ("open", "high", "low", "close", "volume") else c for c in K.columns]; rows = []
for x in sorted(set(K.between_time("09:00", "09:15").index.date)):
    if x not in G.index: continue
    k = K[T(x, "08:40"):T(x, "09:40")]; n = len(k[T(x, "09:00"):T(x, "09:15")]); full = k.reindex(pd.date_range(T(x, "08:40"), T(x, "09:40"), freq="1min")); full = full.assign(c=full.c.ffill()); full = full.assign(**{q: full[q].fillna(full.c) for q in "ohl"}); w = full[T(x, "09:00"):][["o", "h", "l", "c"]].values
    if n < 8 or not np.isfinite(w[2, 0]): continue
    p, on, j = w[2, 0], False, 2
    while j < 15 or (on and j < 30):
        if max(w[j, 0], w[j, 3]) >= p * 1.01: on = True
        b = w[j, 3] < w[j, 0]; j += 1
        if on and b: break
    rows.append(dict(d=x, s=G.삼[x], h=G.닉[x], a=w[15, 0] / p - 1 - FEE, b=w[j, 0] / p - 1 - FEE, n=n))
W = pd.DataFrame(rows); print("겨울 날", len(W), W.d.min(), W.d.max(), "9:00~9:15 중 거래 있던 분 중앙", W.n.median(), "큰 값", W.loc[W.a.abs() > .04, ["d", "a"]].values.tolist())
for l, f in C.items(): m = f(W.s, W.h); y = X.set_index("d"); u = f(G.삼.reindex(y.index), G.닉.reindex(y.index)); print(f"  갭 {l:16s} 겨울 9:15 {g(W.a[m])} | 코루음봉 {g(W.b[m])} || 올해 6월~ 9:15 {g(y['152'][u])} | 코루음봉 {g(y['코루2'][u])}")
print("== 양봉 2개(삼닉 둘 다) + 기준, 9:03 매수, 삼닉 +0.5% 뒤 첫 음봉"); y = X.set_index("d"); two = (R.s1 & R.s2 & R.h1 & R.h2 & (R.up3 > 0)).reindex(y.index)
for l, f in C.items(): q = y[two & f(y.cs3, y.ch3)]; L = np.array([d >= cut for d in q.index]); print(f"  {l:16s} {g(q.삼닉3)} | 코루음봉 {g(q.코루3)} | 10~12월 {g(q.삼닉3[L])} 6~9월 {g(q.삼닉3[~L])}")
print("== 양봉 조건 없이, 둘 다 9시 위 첫 분"); 
def first(f):
    o = []
    for d, r in y.iterrows():
        for i in (1, 2, 3):
            if r[f"us{i}"] > 0 and r[f"uh{i}"] > 0 and f(r[f"cs{i}"], r[f"ch{i}"]): o.append((d, i, r[f"삼닉{i}"])); break
    return pd.DataFrame(o, columns=["d", "i", "r"]).set_index("d")
for l, f in C.items(): q = first(f); print(f"  {l:16s} {g(q.r)}")
q = first(C["닉스 1.5↑"]); print("닉스 1.5↑ 진 날", [(str(d), f"{v:+.1%}") for d, v in q.r[q.r <= 0].items()], "이길때", f"{q.r[q.r>0].mean():+.2%}", "질때", f"{q.r[q.r<=0].mean():+.2%}", "월별", q.r.groupby([str(d)[:7] for d in q.index]).agg(["size", "mean"]).round(4).T.to_dict()); a = first(C["평균 1.3↑"]); print("평균에만", [(str(d), f"{a.r[d]:+.1%}", f"삼 {y.cs1[d]:+.1%} 닉 {y.ch1[d]:+.1%}") for d in a.index if d not in q.index], "닉스에만", [(str(d), f"{q.r[d]:+.1%}") for d in q.index if d not in a.index]); d = y.index[-1]; print("오늘", d, f"닉스 9:01 {y.ch1[d]:+.2%} 9:02 {y.ch2[d]:+.2%} 9:03 {y.ch3[d]:+.2%} 삼전 9:03 {y.cs3[d]:+.2%}")
