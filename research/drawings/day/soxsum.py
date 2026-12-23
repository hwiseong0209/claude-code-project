"""SOXX 자리를 SOXL 실제 가격으로 매매. SOXX가 선에 닿은 5분봉에서 SOXL 가격 = 그 봉 SOXL 종가를 3배로 보정"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import lev, cgap as G, pipe as P, tri5 as T3, part as Pt
y = pd.read_pickle(f"{SP}/day/pipe_soxx.pkl"); X = pd.read_pickle(f"{SP}/day/pipeX_soxx.pkl"); D5 = X[("SOXX", "5m")]; L5 = P.frames("SOXL", "A", pd.read_pickle(f"{SP}/day/bars4.pkl"))[0][("SOXL", "5m")]; j = D5.join(L5, how="inner", rsuffix="l"); rr = pd.DataFrame(dict(a=j.c.pct_change(), b=j.cl.pct_change())).iloc[1:]; reg = (j.index[1:].hour * 60 + j.index[1:].minute >= 575) & (j.index[1:].hour < 16); print("배수(정규장)", round(np.polyfit(rr.a[reg], rr.b[reg], 1)[0], 2), "상관", round(rr[reg].corr().iloc[0, 1], 3))
z = lev.lev(y, 3)
for l, a in (("전체", z), ("진짜 갭", z[z.real]), ("캔들갭", z[~z.real]), ("캔들갭+4봉", z[~z.real & (z.gap <= 4)])):
    for n in ("깊닿", "깊반", "깊끝"): print(l, n, G.g(a, n))
print(z[["iv", "sd", "d", "hm", "gap", "real", "cnt", "px", "zb", "z1", "tp", "깊닿", "깊반", "깊끝"]].assign(d=z.d.dt.strftime("%y-%m-%d %H:%M")).round(4).to_string())
