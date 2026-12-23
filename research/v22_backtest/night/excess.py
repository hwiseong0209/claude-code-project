"""'의미 있는' 후보 거르기: 같은 MDD에서 'D+RSI 비중만 줄인 것(나머지 현금)'보다 연수익이 얼마나 높은가(초과).
선택기간(00~12) 초과 > 0 이고, 확인기간(13~) 초과 > 0, 옛 시대 ≥ D+RSI 인 것만."""
import sys, glob, pickle, warnings; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"; sys.path.insert(0, f"{SP}/night")
import numpy as np, pandas as pd
BF = f"{SP}/night/bench_curve.pkl"
try: B = pd.read_pickle(BF)
except Exception:
    import lib2; lib2.init(); E = lib2.E
    r = E.run(lib2.MK["NDX"], **lib2.params(lib2.D0))[0].pct_change().fillna(0); c = lib2.MK["NDX"]["cash"].reindex(r.index).fillna(0)
    def ste(x, a, b=None):
        e = (1 + x[a:b]).cumprod(); y = (e.index[-1] - e.index[0]).days / 365.25
        return ((e.iloc[-1]) ** (1 / y) - 1) * 100, (e / e.cummax() - 1).min() * 100
    rows = []
    for f in np.arange(0.2, 1.31, 0.01):
        x = f * r + (1 - f) * c; a, b = ste(x, "2000-01-03", "2012-12-31"), ste(x, "2013-01-01")
        rows.append(dict(f=f, c0012=a[0], m0012=a[1], c13=b[0], m13=b[1]))
    B = pd.DataFrame(rows); B.to_pickle(BF)
def bench(m, which):
    z = B.sort_values(f"m{which}"); return np.interp(m, z[f"m{which}"], z[f"c{which}"])
d = pd.concat([pd.read_csv(f) for f in glob.glob(f"{SP}/night/evo5*.csv")], ignore_index=True)
d = d[d["err"].isna()] if "err" in d else d
d = d.drop_duplicates(subset=["c00", "m00", "c13", "m13", "sleeve", "w"])
d["x0012"] = d.c0012 - bench(d.m0012, "0012"); d["x13"] = d.c13 - bench(d.m13, "13")
print("평가 행", len(d), "설정", d.i.nunique())
g = d[(d.oldsc >= -6.5) & (d.IXIC_m >= -55) & (d.m00 >= -45)]
cols = ["i", "sleeve", "w", "c00", "m00", "c0012", "m0012", "x0012", "c13", "m13", "x13", "IXIC_c", "IXIC_m", "SPX_c", "SPX_m", "oldsc"]
pd.set_option("display.width", 260)
for nm, z in (("섞기 없음", g[g.w == 1.0]), ("금·채권 섞기", g[g.w < 1.0])):
    z = z[(z.x0012 > 0)].assign(both=lambda q: np.minimum(q.x0012, q.x13)).sort_values("both", ascending=False)
    print(f"== {nm}: 두 기간 모두 '비중만 줄이기'보다 나은 순 (상위 12)"); print(z[cols].head(12).round(1).to_string(index=False))
