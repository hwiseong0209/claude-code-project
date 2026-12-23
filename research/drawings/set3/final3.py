import sys, pandas as pd
SP = sys.argv[1]; src = open(f"{SP}/set1/gen.py").read().replace("f\"{'①②③④⑤'[i]} {NAME[t[2]]} {t[1]:,.0f}\", fontsize=11.5", "f\"{NAME[t[2]]} {t[1]:,.0f}\", fontsize=12.5").replace("n + 48", "n + 70").replace("for p in (r[2], r[3]): ax.plot(p, f(p),", "for p in (z[2] if len(z) > 2 else (r[2], r[3])): ax.plot(p, H[p] if z[0] == '하락' else L[p],")
g = {"__name__": "x"}; exec(src, g); P = pd.read_pickle(f"{SP}/set3/pool.pkl"); pick = dict(zip((4, 5, 6), (2, 5, 6))); out = {n: P[k] for n, k in pick.items()}
six = pd.Timedelta(weeks=26); fiv = pd.Timedelta(weeks=260)
for a, x in out.items():
    for b, y in out.items():
        if a != b and y["d"] - fiv < x["d"] + six and x["d"] < y["d"]: print(f"{a}번의 뒤 기간이 {b}번 화면과 겹침 (같은 지수? {x['t'] == y['t']})")
for n, q in out.items(): print(n, round(q["x"].c.iloc[-1]), g["draw"](q["x"], q["ls"], f"{n}번 (주봉 5년, 지수 이름과 날짜, 가격은 가림)", f"{SP}/set3/week_{n}.png"), q["ls"][0][2] if len(q["ls"][0]) > 2 else "")
pd.to_pickle(out, f"{SP}/set3/sent.pkl")
from PIL import Image
ims = [Image.open(f"{SP}/set3/week_{i}.png").resize((1000, 562)) for i in out]; M = Image.new("RGB", (1000, 1686), "white"); [M.paste(im, (0, 562 * i)) for i, im in enumerate(ims)]; M.save(f"{SP}/set3/check.png")
