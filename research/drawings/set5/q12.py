import sys, numpy as np, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sf"); import draw11 as g
c = pd.read_pickle(f"{SP}/sf/cand12.pkl"); z = c[(c.end >= "2024-08-01") | ((c.end >= "2023-06-01") & c.t.isin(["RUT", "IXIC", "SOX"]))]; S = pd.read_pickle(f"{SP}/sf/sent.pkl"); q = S[11]; z = z[(z.end - q["end"]).abs().dt.days > 45]; print("고를 수 있는 것", len(z)); j = z.sample(1).iloc[0]; e = j.i + 1; W = g.R.load(SP, j.t)[1]; s = 1000 * np.random.default_rng().uniform(1.2, 3) / W.c.iloc[e]
g.draw(j.t, e, s, j.top, j.bot, j["sup"], "12번 (주봉 2년, 미국 지수, 이름과 날짜, 가격은 가림)", f"{SP}/sf/week_12.png"); k = W.iloc[j.i-1:j.i+2] * s
print("12 지금", round(W.c.iloc[e] * s), "FVG", round(j.bot * s), round(j.top * s), j["sup"][0], round(j["sup"][1] * s), "첫저점", round(j.st * s), "몸통", (k.c - k.o).abs().round(1).tolist()); S[12] = dict(r=j.to_dict(), s=s, end=j.end); pd.to_pickle(S, f"{SP}/sf/sent.pkl")
