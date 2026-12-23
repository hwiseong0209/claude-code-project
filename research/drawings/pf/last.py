import sys, numpy as np, pandas as pd; from multiprocessing import Pool; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/pf"); import relax as X; g = X.g; pd.set_option("display.width", 250)
if __name__ == "__main__":
    T = pd.read_pickle(f"{SP}/pf/day1_T.pkl"); T = T[(T.방향 == "롱") & (T.n0 >= 650) & (T.신호 != "아무때나")].copy(); T["비율"] = np.minimum(*(T[f"승{k}"] * T[f"비{k}"] / (1 - T[f"승{k}"]) for k in (0, 1))); K = []; W = np.minimum(T.승0, T.승1); PF = np.minimum(T.비0, T.비1)
    for l, z in (("승률 50% 넘음(손익비 자유)", T[W > .5]), ("승률 40%대·손익비 1.5", T[(W >= .4) & (PF >= 1.5)]), ("승률 30%대·손익비 2", T[(W >= .3) & (W < .4) & (PF >= 2)]), ("승률 20%대·손익비 3", T[(W >= .2) & (W < .3) & (PF >= 3)])):
        z = z.sort_values("비율", ascending=False); print("--", l, len(z)); print(z.head(3)[["신호", "추세", "진입", "손절", "청산", "n0", "승0", "비0", "평0", "승1", "비1", "평1", "승2", "비2", "평2", "비율"]].round(2).to_string(index=False)) if len(z) else 0
        if len(z): K.append((l, tuple(z.iloc[0][["신호", "추세", "진입", "손절", "청산"]])))
    K.append(("3일하락 저점손절", ("3봉연속하락", "추세위", "종가", "봉저점", "10봉")))
    with Pool(4) as p:
        for l, k in K:
            b = ("아무때나",) + k[1:]; f = lambda U, k: pd.DataFrame(sum(p.map(X.sim, [(t, D[D.index >= "1999"], k) for t, D in U.items()]), []), columns=["t", "d", "e", "n", "r", "risk"]); a, c, cb = f(X.DEV, k), f(X.NEW, k), f(X.NEW, b); a = a[a.d >= "2000"]; slip = lambda z: z.assign(r=np.where(z.r < 0, z.r - .003, z.r)); print("##", l, k, f"보유 {a.n.mean():.1f}일 손절폭(3배) {a.risk.median()*100:.1f}%"); q = [a[(a.d >= u) & (a.d < v)] for u, v in X.PER]
            print("    00~12", g(q[0]), "| 13~24", g(q[1]), "| 최근2년", g(q[2]), "| 새 14개", g(c), "(아무 날", g(cb) + ")"); print("    손절 밀림 넣으면: 13~24", g(slip(q[1])), "| 최근2년", g(slip(q[2])), "| 새 14개", g(slip(c)))
            for t, n in (("SOXX", "속슬"), ("QQQ", "티큐")): h = a[a.t == t]; print("    ", n, f"1년 {len(h)/27:.0f}번", g(h), "밀림", g(slip(h)), "| 최근2년", g(h[h.d >= X.PER[2][0]]), f"최악 {h.r.min()*100:.0f}%", "연속 손절 최장", max(len(s) for s in "".join("0" if r <= 0 else "1" for r in h.sort_values("d").r).split("1")))
