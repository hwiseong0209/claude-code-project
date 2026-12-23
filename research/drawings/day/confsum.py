import sys, itertools, numpy as np, pandas as pd; SP = sys.argv[1]; mode = sys.argv[2]; CUT = "2025-12-22"; X3 = ["SOXX", "QQQ", "SPY"]
def prep(n): y = pd.read_pickle(f"{SP}/day/conf_{n}.pkl"); y = y[y["F_할인 구간"].notna()].copy(); k = np.where(y.tk.isin(X3), 3, 1); [y.__setitem__(a, (y[b] * k - .002) * 100) for a, b in (("R2", "r2"), ("B2", "br2"), ("RT", "r"), ("BT", "br"))]; return y
def g(z, c="2"):
    if c == "T": z = z[z.rr >= 1]
    r, b = z["R" + c].dropna(), z["B" + c].dropna()
    if len(r) < 8: return f"{len(r):4d}번" + " " * 32
    w, l = r[r > 0], r[r <= 0]; return f"{len(r):4d}번 {len(w)/len(r):3.0%} {w.mean()/-l.mean() if len(l) and len(w) else np.nan:.2f}:1 {r.mean():+.2f}(아무날 {b.mean():+.2f})"
Y = prep("all19"); N = prep("new8") if mode == "new" else None; F = [c for c in Y.columns if c.startswith("F_")]; Y[F] = Y[F].astype(bool)
if N is not None: N[F] = N[F].astype(bool)
S7 = ["F_일봉 방향(20일선)", "F_1시간봉 방향", "F_10~11시", "F_할인 구간", "F_SMT(짝은 안 털림)", "F_1시간봉 FVG 자리", "F_장대봉 2배", "F_오더블럭 있음"]
def show(l, f):
    a = Y[f(Y)]; print(f"{l:20s} 앞해 {g(a[a.d < CUT])} | 뒷해 {g(a[a.d >= CUT])}" + (f" | 새8 {g(N[f(N)])}" if N is not None else ""))
if __name__ == "__main__":
    for kd in ("시간 제한 없음", "털기 없이"):
        print("##", "털기 있음" if kd[0] == "시" else "털기 없음", "/ 익절 = 손절폭 2배"); show("그냥", lambda z: z.kind == kd)
        for c in F: show(c[2:], lambda z: (z.kind == kd) & z[c])
        print("  -- 8가지 중 겹친 개수")
        for a, b in ((0, 2), (3, 3), (4, 4), (5, 5), (6, 8)): show(f"{a}~{b}개", lambda z: (z.kind == kd) & z[S7].sum(axis=1).between(a, b))
    if mode == "pick":
        C = []; base = Y[Y.kind == "시간 제한 없음"]; a0, a1 = base[base.d < CUT], base[base.d >= CUT]
        for n in (2, 3, 4):
            for s in itertools.combinations(F, n):
                z = a0[a0[list(s)].all(axis=1)]
                if len(z) >= 40: C.append((s, z.R2.mean(), (z.R2 > 0).mean(), len(z)))
        C.sort(key=lambda q: -q[1]); print("조합", len(C), "개 (앞해 40번 이상), 앞해 상위 8개 → 뒷해"); 
        for s, *_ in C[:8]: print("  ", " + ".join(q[2:] for q in s), "|", g(a0[a0[list(s)].all(axis=1)]), "→", g(a1[a1[list(s)].all(axis=1)]))
        top = [a1[a1[list(s)].all(axis=1)].R2.mean() for s, *_ in C[:50]]; print("앞해 상위 50개의 뒷해 평균", round(np.nanmean(top), 2), "플러스", f"{np.mean(np.array(top) > 0):.0%}"); pd.to_pickle([c[0] for c in C[:3]], f"{SP}/day/conf_pick.pkl")
    else:
        for s in pd.read_pickle(f"{SP}/day/conf_pick.pkl"): show("조합 " + "+".join(q[2:] for q in s), lambda z: (z.kind == "시간 제한 없음") & z[list(s)].all(axis=1))
