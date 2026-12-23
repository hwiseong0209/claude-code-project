import sys, numpy as np, pandas as pd; SP = sys.argv[1]; src = open(f"{SP}/koru/t4.py").read().split("sets = (")[0]; exec(src); G = pd.read_pickle(f"{SP}/koru/G1d.pkl")
E = pd.read_pickle(f"{SP}/koru/EWYUSDT.pkl"); S, H = (pd.read_pickle(f"{SP}/koru/{s}.pkl") for s in ("SAMSUNGUSDT", "SKHYNIXUSDT")); yk = Y["KORU", "1m"]
def day(x, W, m=1):
    w = W[T(x, "09:00"):T(x, "10:00")][["o", "h", "l", "c"]]
    return None if len(w) < 20 else (w / w.o.iloc[0] - 1) * m + 1
def one(x, w):
    p0, p2 = px(w, x, "09:00"), px(w, x, "09:02"); r = dict(d=x, lo=min(G.삼[x], G.닉[x]), hi=max(G.삼[x], G.닉[x]), k2=p2 / p0 - 1)
    for a in ("09:02", "09:03", "09:05"):
        q = px(w, x, a); r["f" + a] = px(w, x, "09:12") / q - 1; r["m" + a] = w[T(x, a):T(x, "09:29")].h.max() / q - 1; r["n" + a] = w[T(x, a):T(x, "09:29")].l.min() / q - 1
        for k, tp, sl, tr in (("익2손1.5", .02, .015, None), ("익1손1", .01, .01, None), ("익3손2", .03, .02, None), ("따라-1", None, .015, .01)): r[k + a] = ex(w, x, a, tp, sl, tr=tr); r["숏" + k + a] = ex(w, x, a, tp, sl, side=-1, tr=tr)
    return r
days = [x for x in G.index if x >= pd.Timestamp("2026-04-01").date()]; ov = []; R = []
for x in days:
    e = day(x, E, 3); k = day(x, B) if x >= B.index[0].date() else None
    if k is None and x >= pd.Timestamp("2026-12-22").date(): k = day(x, yk)
    if k is not None and e is not None: ov.append((one(x, k), one(x, e)))
    w = k if k is not None else e
    if w is not None: R.append({**one(x, w), "src": "코루" if k is not None else "EWY3"})
A, Bb = pd.DataFrame([a for a, b in ov]), pd.DataFrame([b for a, b in ov]); print("겹치는 날", len(A), "9:00→9:02 상관", round(A.k2.corr(Bb.k2), 2), "| 9:02→9:12 상관", round(A["f09:02"].corr(Bb["f09:02"]), 2), "| 익2손1.5 평균 진짜", f"{A['익2손1.509:02'].mean():+.2%}", "대신", f"{Bb['익2손1.509:02'].mean():+.2%}", "같은 쪽(이김/짐)", f"{((A['익2손1.509:02']>0)==(Bb['익2손1.509:02']>0)).mean():.0%}")
ca = (A.lo >= .01) & (A.k2 >= .002); cb = (Bb.lo >= .01) & (Bb.k2 >= .002); print("  조건 맞는 날 진짜", g(A["익2손1.509:02"][ca]), "| 대신 쓴 값", g(Bb["익2손1.509:02"][cb]), "| 둘 다 잡힌 날", int((ca & cb).sum()))
R = pd.DataFrame(R); R["월"] = [f"{x:%y-%m}" for x in R.d]; R.to_pickle(f"{SP}/koru/fix/R5.pkl"); print("4월~", len(R), "일", R.src.value_counts().to_dict(), R.d.iloc[-1])
C = {"아무 날": R.lo > -9, "둘 다 플러스": R.lo > 0, "둘 다 +1%": R.lo >= .01, "둘 다 +2%": R.lo >= .02, "둘 다 +1% + 코루 따라오름": (R.lo >= .01) & (R.k2 >= .002), "둘 다 플러스 + 코루 따라오름": (R.lo > 0) & (R.k2 >= .002), "둘 다 +1% 인데 코루 안오름": (R.lo >= .01) & (R.k2 < .002)}
for per, mk in (("4월~12월", R.lo > -9), ("4~6월 21일(EWY3)", R.src == "EWY3"), ("6월 22일~(코루)", R.src == "코루")):
    print("==", per)
    for n, c in C.items():
        q = R[c & mk]; print(f"  {n:20s} {len(q):3d}일", " | ".join(f"{a[-2:]}분 익2손1.5 {g(q['익2손1.5'+a])}" for a in ("09:02", "09:03", "09:05")), "|| 02분 익1손1", g(q["익1손109:02"]), "익3손2", g(q["익3손209:02"]), "따라 -1%", g(q["따라-109:02"]), f"| 최고 {q['m09:02'].median():+.1%} 최저 {q['n09:02'].median():+.1%}")
for n in ("둘 다 +1%", "둘 다 +1% + 코루 따라오름"): q = R[C[n]]; print("월별", n, {k: g(v) for k, v in q.groupby("월")["익2손1.509:02"]})
c = (R.hi <= -.01) & (R.k2 <= -.002); print("숏 둘 다 -1%+코루 하락 | 전체", g(R["숏익2손1.509:02"][c]), "4~6월", g(R["숏익2손1.509:02"][c & (R.src == "EWY3")]), "월별", {k: g(v) for k, v in R[c].groupby("월")["숏익2손1.509:02"]})
z = R[C["둘 다 +1% + 코루 따라오름"]]; v = z["익2손1.509:02"].dropna(); print("t", round(v.mean() / v.std() * len(v) ** .5, 2)); print(z[["d", "src", "lo", "k2", "m09:02", "n09:02", "익2손1.509:02"]].assign(**{k: (z[k] * 100).round(1) for k in ("lo", "k2", "m09:02", "n09:02", "익2손1.509:02")}).to_string(index=False)); print("오늘·어제", R.tail(2)[["d", "lo", "k2", "익2손1.509:02", "m09:02"]].round(4).to_string(index=False))
