"""-20%에서 나머지 절반을 산 뒤 반등에 팔기(결과 보기 전 기록). 파는 자리: 추매가에서 +5% / +10% / 본전(평단+수수료) / 본전+3%, 못 가면 1차가 -30% 또는 -40%에서 손절.
비교 = 그냥 -20%에서 손절(정한 돈의 약 -10%). 39종목은 -20/-30/-40과 +5/+10/+3을 그 종목 변동에 맞춰 줄임."""
import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from rescue import prep, sim2, FEE
G = [(n, s) for s in (.3, .4) for n in ("+5%", "+10%", "본전", "본전+3%")]
def ev(z, k=1.):
    p = prep(z); t = sim2(z, .2 * k, prep=p); zt, c = p[3], p[4]; b = p[0]; O = []
    for x in t[(t.why == "손절") & (t.n == 1)].itertuples():
        p0 = b.c[pd.Timestamp(x.d) - pd.Timedelta(hours=4)]; a = np.searchsorted(zt, np.datetime64(x.e)); p1 = c[a]; q = c[a + 1:]; av = 2 / (1 / p0 + 1 / p1); row = {"d": x.d, "e": x.e, "손절": x.r}
        for s in (.3, .4): w = np.where(q <= p0 * (1 - s * k))[0]; m = w[0] if len(w) else len(q); row[f"최고{s:.0%}"] = q[:m].max() / p1 - 1 if m else 0.
        row["본전까지"] = av * (1 + FEE) / p1 - 1
        for n, s in G:
            T = {"+5%": p1 * (1 + .05 * k), "+10%": p1 * (1 + .10 * k), "본전": av * (1 + FEE), "본전+3%": av * (1 + FEE + .03 * k)}[n]; w = np.where((q >= T) | (q <= p0 * (1 - s * k)))[0]; y = q[w[0]] if len(w) else c[-1]; y = min(y, T) if y >= T else y; row[n, s] = .5 * (y / p0 - 1 - FEE) + .5 * (y / p1 - 1 - FEE); row["팔림", n, s] = bool(len(w)) and q[w[0]] >= T
        O.append(row)
    return pd.DataFrame(O)
def job(x): z = x[1]; k = z.c.resample("1D").last().dropna().pct_change().abs().median() / .04; return ev(z, max(.1, k)).assign(k=k)
if __name__ == "__main__":
    D = pd.read_pickle(f"{SP}/x/yh60.pkl")
    with Pool(4) as q: W = pd.concat([x for x in q.map(job, D[1:], chunksize=1) if len(x)])
    for n, t in (("속슬 1분봉 2년", ev(pd.read_pickle(f"{SP}/x/J.pkl"))), ("속슬 야후 2.9년", ev(D[0][1]))):
        print("##", n, len(t), "번"); [print("  ", f"{r['d']:%y-%m-%d} -20% 닿은 때 {r['e']:%m-%d %H:%M}", f"손절 {r['손절']:+.1%} | 추매가에서 최고 반등(-30% 전) {r['최고30%']:+.1%} (-40% 전) {r['최고40%']:+.1%} | 본전까지 필요 {r['본전까지']:+.1%}") for _, r in t.iterrows()]
        for g in G: print("    ", g[0], f"손절 -{g[1]:.0%}", f"평균 {t[g].mean():+.1%}", [f"{v:+.0%}" for v in t[g]], "팔린 횟수", int(t[("팔림",) + g].sum()), "| 그냥 손절 평균", f"{t['손절'].mean():+.1%}")
    u = W["k"]; print("## 39종목", len(W), "번 (속슬 변동으로 환산)", f"그냥 손절 {(W['손절'] / u).mean():+.1%}"); [print("    ", g[0], f"-{g[1]:.0%}", f"{(W[g] / u).mean():+.1%} 손절보다 나은 비율 {(W[g] > W['손절']).mean():.0%} 팔린 비율 {W[('팔림',) + g].mean():.0%} 최악 {(W[g] / u).quantile(.05):+.0%}") for g in G]
