import sys, pandas as pd, numpy as np
SP = sys.argv[1]; x = pd.concat([pd.read_pickle(f"{SP}/sf/three_{k}.pkl") for k in ("IXIC", "GSPC", "DJI", "RUT", "SOX")])
def nolap(y):
    o = []
    for k, z in y.sort_values("d").groupby("k"):
        last = -1
        for r in z.itertuples():
            if r.j > last: o.append(r.Index); last = r.e고점
    return y.loc[o]
x = x.reset_index(drop=True)
def f(y):
    y = nolap(y)
    if len(y) < 5: return f"{len(y)}번"
    s = f"{len(y)}번"
    for t in ("고점", "10%"): g = (y.sort_values("d").d.diff().dt.days > 14).cumsum().values; q = y.sort_values("d"); c = (q[t] - q["r" + t]).groupby(g).mean(); s += f" | {t} {(y[t]>0).mean():.0%} {y[t].mean()*100:+.1f} ({y['w'+t].mean():.0%} {y['r'+t].mean()*100:+.1f}) t {c.mean()/c.std()*len(c)**.5:.1f}"
    return s
for tf in ("일봉", "주봉"):
    for sd, nm in ((1, "롱"), (-1, "숏")):
        z = x[(x.tf == tf) & (x.sd == sd)]; cap = .4 if tf == "일봉" else .5
        for pl in ("ov", "bk"):
            y = z[z[pl]]; P = {"겹침": 1}; lab = f"[{tf} {nm} {'겹침' if pl=='ov' else '저항(지지) 돌파'}]"
            print(lab, "조건 없음", f(y)); print("    같은 색 3개", f(y[y.three])); print("    같은 색 아님", f(y[~y.three])); print("    추세 맞음", f(y[y.trend])); print("    3개+추세", f(y[y.three & y.trend])); print("    3개+추세 2013~", f(y[y.three & y.trend & (y.d >= "2013")])); print("    1/3", f(y[y.side <= cap])); print("    1/3+3개", f(y[(y.side <= cap) & y.three])); print("    1/3+3개+추세", f(y[(y.side <= cap) & y.three & y.trend]))
