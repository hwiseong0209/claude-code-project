import sys; exec(open(sys.argv[1] + "/combo/lacore.py").read()); X = pd.read_pickle(f"{SP}/combo/X.pkl")["D"]; g0 = la(X, "zone rsi"); g1 = la(X, "zone"); B0 = la(None, "rsi"); rng = np.random.default_rng(2)
print("추매한 거래 이긴 비율", f"{(g0.r[g0.n == 2] > 0).mean():.0%}", int((g0.n == 2).sum()), "| 지금 규칙", f"{(B0.r[B0.n == 2] > 0).mean():.0%}", int((B0.n == 2).sum()))
j = g0.set_index("d").join(B0.set_index("d"), rsuffix="0"); j["차"] = j.r - j.r0; print("차이 난 거래", j[j.차.abs() > .001][["r0", "n0", "r", "n", "차"]].mul(100).round(1).to_string()); print("큰 차이 3번 빼면 평균", f"{j.차.sort_values()[:-3].mean():+.2%}", "전체", f"{j.차.mean():+.2%}")
W = []
for d in B0.d:
    i = b.index.get_loc(d); k = i + 1
    while k < len(b) and not (hd[k] and r[k] >= 40): k += 1
    lo, hi = np.searchsorted(ZT, en[i]), np.searchsorted(ZT, en[min(k, len(b) - 1)]); q = lo + np.where(ZO[lo:hi] < c[i])[0]; W.append(q)
has = np.array([len(q) > 0 for q in W]); p_ = (g1.n == 2).sum() / has.sum(); print("1차보다 싼 때가 있던 거래", has.sum(), "그중 오더블럭 추매", (g1.n == 2).sum())
def rnd(mode, always):
    f = sorted(rng.choice(q) for q in W if len(q) and (always or rng.random() < p_)); return la(pd.DataFrame(dict(t=pd.DatetimeIndex(ZT[f]), px=ZO[f] + 0., st=0., tp=1e9, e=0, lowr=0, m=60, f=f)), mode)
for mode, g in (("zone", g1), ("zone rsi", g0)):
    for al, l in ((False, "같은 횟수만큼"), (True, "모든 거래에")):
        S = [rnd(mode, al) for _ in range(250)]; m = np.array([x.r.mean() for x in S]); a = np.array([np.prod(1 + x.r) - 1 for x in S]); print(mode, l, "아무 때 추매 평균", f"{m.mean():+.2%} 계좌 {np.median(a):+.0%}", "오더블럭", f"{g.r.mean():+.2%}", "아무 때가 더 좋을 확률", f"평균 {(m >= g.r.mean()).mean():.1%} 계좌 {(a >= np.prod(1 + g.r) - 1).mean():.1%}")
