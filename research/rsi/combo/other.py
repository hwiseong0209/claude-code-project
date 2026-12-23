"""나머지 27종목: 지금 규칙(한 번에) / 오더블럭 기다리기 / FVG 기다리기 / 같은 구간 아무 때. 손절 = 20% × 종목 폭/SOXL 폭"""
import sys; SP = sys.argv[1]; from multiprocessing import Pool; import numpy as np, pandas as pd
A = "SOXX NVDA AMD AVGO QQQ MU SNDK SMH TSM INTC MRVL LRCX AMAT KLAC ARM QCOM ASML TSLA XLK SPY AAPL MSFT META AMZN GOOGL PLTR NFLX".split()
def job(t):
    sys.path.insert(0, f"{SP}/day"); import pipe as P
    z = P.clean(P.load(t, {}))[0][["o", "h", "l", "c"]]; z = z[z.index.weekday < 5]; dy = z.c.resample("1D").last().dropna().pct_change().abs().median(); G = {"J_": z.assign(v=1.), "STOP_": max(.02, .2 * dy / .040), "__name__": "x"}; exec(open(f"{SP}/combo/ga.py").read().split("if __name__")[0], G); ga, ZT, en = G["ga"], G["ZT"], G["en"]; out = []
    sg = [d for d, w, x in G["E"] if w == "1차"]; f0 = [np.searchsorted(ZT, np.datetime64(x + pd.Timedelta(hours=4))) for x in sg]; ok = [i for i, f in enumerate(f0) if f < len(ZT)]
    q = lambda f, s: pd.DataFrame(dict(t=pd.DatetimeIndex(s), px=1e9, st=0., tp=1e9, e=0, lowr=0, m=60, f=f))
    b0 = ga(q([f0[i] for i in ok], [sg[i] + pd.Timedelta(hours=4) for i in ok]), "E1")[0].assign(w="바로")
    out.append(b0); X = {}
    for k in "DC": X[k] = G["fills"](G["dets"](k)); out += [ga(X[k], e)[0].assign(w=k + e) for e in ("E1", "E2", "E3")]
    rng = np.random.default_rng(5)
    for n in range(4):
        F = []
        for x in sg:
            i = G["b"].index.get_loc(x); j = i + 1
            while j < len(en) and not (G["hd"][j] and G["r"][j] >= 40): j += 1
            lo, hi = np.searchsorted(ZT, en[i]), np.searchsorted(ZT, en[min(j, len(en) - 1)])
            if hi > lo: F.append(rng.integers(lo, hi))
        F = sorted(F); out.append(ga(q(F, ZT[F] if len(F) else []), "E1")[0].assign(w="아무때"))
    return pd.concat(out).assign(tk=t, stop=G["STOP"])
if __name__ == "__main__":
    with Pool(4) as p: y = pd.concat(p.map(job, A if len(sys.argv) < 3 else sys.argv[2].split(","), chunksize=1)).reset_index(drop=True)
    y.to_pickle(f"{SP}/combo/other.pkl"); print("손절폭", y.groupby("tk").stop.first().round(3).to_dict())
    for w in ("바로", "아무때", "DE1", "CE1", "DE2", "CE2", "DE3", "CE3"):
        v = y[y.w == w]; a = v.d < "2026-01-01"; g = v.groupby("tk").r.mean(); print(f"{w:5s} {len(v):5d}번 승 {(v.r > 0).mean():.0%} 평균 {v.r.mean():+.2%} 손절폭으로 나눈 평균 {(v.r / v.stop).mean():+.3f} | 25년 {v.r[a].mean():+.2%} 26년 {v.r[~a].mean():+.2%} | 플러스 종목 {(g > 0).sum()}/{len(g)}")
    B = y[y.w == "바로"].set_index(["tk", "sig"]).r; B = B[~B.index.duplicated()]
    for k in ("DE1", "CE1"): v = y[y.w == k].drop_duplicates(["tk", "sig"]).set_index(["tk", "sig"]).r; j = pd.concat([v, B], axis=1, keys=["a", "b"]).dropna(); e = j.a - j.b; print(k, "짝", len(j), f"기다림 {j.a.mean():+.2%} 바로 {j.b.mean():+.2%} 차이 t {e.mean() / e.std() * len(e) ** .5:.1f}", "| 놓친 신호 바로 샀으면", f"{B[~B.index.isin(v.index)].mean():+.2%} ({(~B.index.isin(v.index)).sum()}번)")
