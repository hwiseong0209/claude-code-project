import sys, pandas as pd
SP = sys.argv[1]; s = open(f"{SP}/set1/gen.py").read().replace("f\"{'①②③④⑤'[i]} {NAME[t[2]]} {t[1]:,.0f}\", fontsize=11.5", "f\"{NAME[t[2]]} {t[1]:,.0f}\", fontsize=12.5")
g = {"__name__": "x"}; exec(s, g); P = pd.read_pickle(f"{SP}/set1/sent.pkl"); keep = {1: ("하락", "지지"), 2: ("가로", "지지"), 3: ("가로", "지지")}
for n, q in P.items(): q["ls"] = [z for z in q["ls"] if z[0] in keep[n]]; print(n, g["draw"](q["x"], q["ls"], f"{n}번 (나스닥 일봉, 날짜와 가격은 바꿔서 가림)", f"{SP}/set1/simple_{n}.png"))
from PIL import Image
ims = [Image.open(f"{SP}/set1/simple_{n}.png").resize((1000, 562)) for n in P]; M = Image.new("RGB", (1000, 1686), "white")
for i, im in enumerate(ims): M.paste(im, (0, 562 * i))
M.save(f"{SP}/set1/check.png")
