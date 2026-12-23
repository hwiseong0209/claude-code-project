import sys, runpy, pandas as pd
SP = sys.argv[1]; g = runpy.run_path(f"{SP}/set1/gen.py", run_name="x"); P = pd.read_pickle(f"{SP}/set1/pool.pkl"); out = {}
for num, k in enumerate((5, 2, 3), 1):
    q = P[k]; H = q["x"].h.values; ls = []
    for z in q["ls"]:
        if z[0] == "가로": m = max(z[2], key=lambda i: H[i]); z = ("가로", (H[m], 0.0, z[2][0], z[2][0]), z[2])
        ls.append(z)
    q["ls"] = ls; out[num] = q; print(num, "종가", round(q["x"].c.iloc[-1]), g["draw"](q["x"], ls, f"{num}번 (나스닥 일봉, 날짜와 가격은 바꿔서 가림)", f"{SP}/set1/chart_{num}.png"))
pd.to_pickle(out, f"{SP}/set1/sent.pkl")
