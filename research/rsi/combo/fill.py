import sys; exec(open(sys.argv[1] + "/v2/core2.py").read()); Y1, Y5 = pd.read_pickle(f"{SP}/v2/yh.pkl"); J = pd.read_pickle(f"{SP}/sig/J.pkl"); ov = J[~((J.index.hour >= 4) & (J.index.hour < 20))]; p = pd.read_pickle(f"{SP}/v2/perp.pkl")[["o", "h", "l", "c"]]
Y = Y1[["o", "h", "l", "c"]]; full = pd.DatetimeIndex([x for x in pd.date_range(Y.index[0], min(Y.index[-1], p.index[-1]), freq="1min") if x.weekday() < 5 and 4 <= x.hour < 20]); days = set(Y.index.date); miss = full.difference(Y.index); miss = miss[[x.date() in days for x in miss]]
hm = pd.Series(1, index=miss).groupby([miss.date]).sum(); ru = pd.Series(miss); g = (ru.diff() != pd.Timedelta("1min")).cumsum(); L = ru.groupby(g).agg(["first", "size"]); print("야후 빈 분", len(miss), "5분 넘게 빈 구간", [(f"{a:%m-%d %H:%M}", n) for a, n in L[L["size"] >= 5].values][:30])
def filled(Y, mn=1):
    """야후에 없는 분 = 바이낸스 × (직전 야후 종가 / 같은 때 바이낸스 종가)"""
    k = miss.intersection(p.index); lc = Y.c.reindex(Y.index.union(p.index)).ffill(); last = pd.Series(Y.index, Y.index).reindex(Y.index.union(p.index)).ffill(); r = []; bad = 0
    for t in k:
        a = last.loc[t]
        if a not in p.index or a.date() != t.date(): bad += 1; continue
        r.append((t, *(p.loc[t, ["o", "h", "l", "c"]].values * Y.c.loc[a] / p.c.loc[a])))
    q = pd.DataFrame(r, columns=["t", *"ohlc"]).set_index("t"); print("채운 분", len(q), "못 채움", bad); j = J.index.intersection(q.index); print("채운 값과 폴리곤 종가 차이", (q.c[j] / J.c[j] - 1).abs().describe()[["50%", "max"]].round(4).to_dict()); return pd.concat([Y, q]).sort_index()
F = filled(Y); pd.to_pickle(F, f"{SP}/v2/F.pkl"); lo, hi = (Y.index[0] + pd.Timedelta(days=3)).tz_localize(None), min(Y.index[-1], J.index[-1]).tz_localize(None); B_ = J[J.index >= Y.index[0]]
for nm, y in (("그대로", Y), ("채움", F)):
    A = pd.concat([y, ov[ov.index >= Y.index[0]][["o", "h", "l", "c"]]]).sort_index()
    for pc in (False, True):
        r = []; dif = []
        for m in TF:
            f = lambda x: x[(x.t >= lo) & (x.t <= hi)].drop_duplicates("t").set_index("t").px; a, b = f(setups2(rs(A, m), m, 0., pc)), f(setups2(rs(B_, m), m, 0., pc)); k = a.index.intersection(b.index); r.append((len(b), len(a), ((a[k] / b[k] - 1).abs() < .001).sum())); dif += [(m, str(x)[5:16], "야후" if x in a.index else "폴리곤") for x in sorted(set(a.index) ^ set(b.index))]
        r = np.array(r); print(nm, "앞종가" if pc else "시가", r.sum(0).tolist(), f"일치 {r[:, 2].sum() / max(r[:, 0].sum(), r[:, 1].sum()):.0%}", dif)
