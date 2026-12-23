import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/pro"); sys.path.insert(0, f"{SP}/pf")
src = open(f"{SP}/pro/lev.py").read().split("for nm, ts in")[0].replace('res[L] = "청산" if dead else', 'CUR[L] = s; res[L] = "청산" if dead else'); CUR = {}; exec(src)
V = pd.read_pickle(f"{SP}/v22/exec2000_D_RSI.pkl")["eq"]; B = {}
z = tr(["QQQ"], K); curve(z, E, (1, 2, 3, 5), days); B.update({f"볼린저 QQQ {k}배": v for k, v in CUR.items()}); CUR.clear()
A = pd.read_pickle(f"{SP}/pro/luk_stk.pkl"); D = pd.read_pickle(f"{SP}/pro/stk.pkl"); zz = [(t, d, D[t].index[min(D[t].index.get_loc(d) + m, len(D[t]) - 1)], r + .002) for t, d, r, m in zip(A.t, A.d, A.r, A.m)]; curve(zz, D, (.33,), days); B["룩 1/3"] = CUR[.33]
B["QQQ 그냥 보유"] = E["QQQ"].c; B["v22"] = V
F = pd.DataFrame({k: v.reindex(V.index).ffill() for k, v in B.items()}).dropna(); f = lambda s: f"{((s.iloc[-1]/s.iloc[0])**(365.25/(s.index[-1]-s.index[0]).days)-1)*100:6.1f}%/{(s/s.cummax()-1).min()*100:4.0f}%"
P = [("2000", "2030"), ("2000", "2010"), ("2010", "2030"), ("2024-12", "2030")]; print("끝", F.index[-1].date())
for c in F: print(f"{c:14s}", " | ".join(f"{a}~ {f(F[c][(F.index >= a) & (F.index < b)])}" for a, b in P))
y = F.v22.resample("YE").last().pct_change() * 100; y.iloc[0] = (F.v22[F.index < "2001"].iloc[-1] / F.v22.iloc[0] - 1) * 100; print("v22 해별", {t.year: round(v) for t, v in y.items()}); print("마이너스 해", (y < 0).sum(), "/", len(y))
R = F.pct_change().fillna(0); print("일별 상관", R.corr().v22.round(2).to_dict())
for nm in ("볼린저 QQQ 3배", "룩 1/3"):
    for w in (.8, .7): m = (1 + w * R.v22 + (1 - w) * R[nm]).cumprod(); print(f"v22 {w:.0%} + {nm} {1-w:.0%}", " | ".join(f(m[(m.index >= a) & (m.index < b)]) for a, b in P))
for w in (.8, .7): m = (1 + w * R.v22).cumprod(); print(f"v22 {w:.0%} + 현금", " | ".join(f(m[(m.index >= a) & (m.index < b)]) for a, b in P))
u = F.v22; dd = u / u.cummax() - 1; print("가장 긴 회복", max((g.index[-1] - g.index[0]).days for _, g in u.groupby((dd == 0).cumsum())), "일")
