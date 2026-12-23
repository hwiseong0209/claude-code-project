import sys, pandas as pd
SP = sys.argv[1]; sys.argv = ["x", SP]; g = {"__name__": "x"}; exec(open(f"{SP}/set2/wgen.py").read(), g); P = pd.read_pickle(f"{SP}/set2/pool.pkl"); out = {}
for num, k in enumerate((6, 5, 8), 1):
    q = P[k]; out[num] = q; print(num, round(q["x"].c.iloc[-1]), g["draw"](q["x"], q["ls"], f"{num}번 (나스닥 주봉 5년, 날짜와 가격은 바꿔서 가림)", f"{SP}/set2/week_{num}.png"))
pd.to_pickle(out, f"{SP}/set2/sent.pkl")
from PIL import Image
ims = [Image.open(f"{SP}/set2/week_{i}.png").resize((1000, 562)) for i in (1, 2, 3)]; M = Image.new("RGB", (1000, 1686), "white")
for i, im in enumerate(ims): M.paste(im, (0, 562 * i))
M.save(f"{SP}/set2/check.png")
