import sys; src = open(sys.argv[1] + "/combo/ga.py").read(); exec(src.split('if __name__')[0])
D = fills(dets("D")); t, ms = ga(D, "E1"); print("다시(속도 고친 뒤)", s(t))
B = base.set_index("d"); sg = {d: x for d, w, x in E if w == "1차"}
one, _ = ga(pd.DataFrame(dict(t=pd.DatetimeIndex([x + pd.Timedelta(hours=4) for x in sg]), px=1e9, st=0., tp=1e9, e=0, lowr=0, m=60, f=[np.searchsorted(ZT, np.datetime64(x + pd.Timedelta(hours=4))) for x in sg])), "E1"); print("신호에 한 번에 다 삼", s(one))
got = set(t.sig); a = one[one.sig.isin(got)]; z = one[~one.sig.isin(got)]; print("  오더블럭 나온 신호를 바로 샀으면", s(a)); print("  오더블럭 안 나온 신호(놓침)      ", s(z)); print("잡은 신호 짝 비교: 오더블럭", f"{t.r.mean():+.2%}", "바로", f"{a.r.mean():+.2%}")
# 같은 구간 아무 때
rng = np.random.default_rng(1); W = []
for q in t.itertuples():
    i = b.index.get_loc(q.sig); j = i + 1
    while j < len(b) and not (hd[j] and r[j] >= 40): j += 1
    lo, hi = np.searchsorted(ZT, en[i]), np.searchsorted(ZT, en[min(j, len(b) - 1)]); res = []
    for f in rng.integers(lo, hi, 150):
        p = ZO[f]; k = np.searchsorted(en, ZT[f], side="right"); g = f; xx = None
        while k < len(b):
            k2 = np.searchsorted(ZT, en[k]); w = np.where(ZC[g:k2] <= p * .8)[0]
            if len(w): xx = ZC[g + w[0]]; break
            g = k2
            if hd[k] and r[k] >= 40 and c[k] / p - 1 - FEE > 0: xx = c[k]; break
            k += 1
        res.append((xx if xx else ZC[-1]) / p - 1 - FEE)
    W.append(res)
W = np.array(W); sim = np.array([[W[i, rng.integers(150)] for i in range(len(W))] for _ in range(5000)]).mean(1); print("같은 구간 아무 때 샀을 때 평균", f"{W.mean():+.2%} 승률 {(W > 0).mean():.0%}", "오더블럭보다 좋을 확률", f"{(sim >= t.r.mean()).mean():.1%}")
print(t.assign(d=t.d.dt.strftime("%y-%m-%d %H:%M"), r=(t.r * 100).round(1), better=(t.better * 100).round(1))[["d", "m", "better", "r", "why"]].to_string(index=False))
