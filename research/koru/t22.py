import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); R = pd.read_pickle(f"{SP}/koru/R17.pkl"); q0 = R[(R.av >= .013) & (R.mn > 0)].drop_duplicates("d").reset_index(drop=True); cut = pd.Timestamp("2026-10-01").date(); rows = []; WW = {}
for d, h, av, mn, kk in zip(q0.d, q0.h, q0.av, q0.mn, q0.kk):
    k = day(d, B) if d >= B.index[0].date() else day(d, E, 3); k = day(d, yk) if k is None else k; w = k.reindex(pd.date_range(T(d, "09:00"), T(d, "09:59"), freq="1min")).ffill()[["o", "h", "l", "c"]].values; i = int(h[-2:]); p = w[i, 0]; q = sh(d); a = ((q[0].c + q[1].c) / 2).values; ao = ((q[0].o + q[1].o) / 2).values; on = False; j = i
    while j < 15 or (on and j < 30):
        if w[j, 1] >= p * 1.01: on = True
        j += 1
        if on and w[j - 1, 3] < w[j - 1, 0]: break
    r = w[j, 0] / p - 1 - FEE; WW[d] = (w, i, j, a, r, av)
    rows.append(dict(d=d, h=h, av=av, up=mn, 코루이미=kk, 산날=r, 판분=j, 최고=w[i:j, 1].max() / p - 1, 최저=w[i:j, 2].min() / p - 1, **{f"{n}분째": w[i + n, 0] / p - 1 for n in (1, 2, 3, 5)}, 삼닉3분=a[min(i + 2, 30)] / ao[i] - 1, 삼닉끝=a[min(j - 1, 30)] / ao[i] - 1, src="코루" if d >= B.index[0].date() else "EWY3"))
F = pd.DataFrame(rows); pd.to_pickle((F, WW), f"{SP}/koru/R22.pkl"); win = F.산날 > 0; print("전체", g(F.산날), "진 날", (~win).sum()); print((F[~win].set_index(["d", "h", "src"]) .assign(판분=lambda z: z.판분 / 100) * 100).round(1).to_string()); num = ["av", "up", "코루이미", "최고", "최저", "1분째", "2분째", "3분째", "5분째", "삼닉3분", "삼닉끝"]; print("중간값 이긴 날/진 날"); print((pd.DataFrame({"이긴": F[win][num].median(), "진": F[~win][num].median()}) * 100).round(2).T.to_string())
for n in (2, 3, 5):
    for t in (0, -.003, -.005):
        o = []
        for d, (w, i, j, a, r, av) in WW.items():
            p = w[i, 0]; o.append(w[i + n, 0] / p - 1 - FEE if (i + n < j and w[i + n, 0] / p - 1 <= t and w[i:i + n, 1].max() < p * 1.01) else r)
        o = pd.Series(o); L = np.array(list(WW)) >= cut; print(f"산 뒤 {n}분째 {t:+.1%} 이하면 정리: {g(o)} 질때 {o[o<=0].mean():+.2%} 최악 {o.min():+.1%} | 10~12월 {g(o[L])} 6~9월 {g(o[~L])}")
for n in (2, 3, 5): b = F[f"{n}분째"] < 0; print(f"{n}분째 산 값 아래인 날 {b.sum()}번 → 결국 이김 {win[b].mean():.0%} 평균 {F.산날[b].mean():+.2%} | 위인 날 {(~b).sum()}번 → {win[~b].mean():.0%} {F.산날[~b].mean():+.2%}")
