import sys, pandas as pd
SP = sys.argv[1]; src = open(f"{SP}/set2/fix2.py").read(); src = src[:src.index("q = P[5]")]; g = {"__name__": "x"}; exec(src, g); q = pd.read_pickle(f"{SP}/set3/sent.pkl")[4]; D = pd.read_pickle(f"{SP}/set3/idx.pkl")[q["t"]]; g["W"] = D.resample("W-FRI").agg(dict(o="first", h="max", l="min", c="last")).dropna()
import matplotlib.pyplot as plt
z = [z for z in q["ls"] if z[0] == "깨진"][0]; f = lambda i: z[1][0] + z[1][1] * (i - z[1][2]); W = g["W"]; wk = lambda s: W.index.get_loc(pd.Timestamp(s)) - (q["e"] - 260)
g["go"](q, 170, 17, [(f, z[1][2], "#1f5fbf", (z[1][3],)), (lambda i: 1891.0, 246, "#b3261e", ()), (lambda i: 1695.0, 183, "#6b3fa0", (183,))],
        [(wk("2016-04-22"), 1852, "숏 1,852", -95, 40), (wk("2016-05-20"), 1769, "한때 +13%", 5, -48), (wk("2016-06-03"), 1891, "손절 1,891", -40, 66)], "4번 결과: 미국 중소형주 지수(러셀 2000), 2016년 4월부터", f"{SP}/set3/result_4.png", (1520, 2130), [(f(276.5), "깨진 지지선"), (1880, "손절선 1,891"), (1695, "익절 목표 1,695")])
