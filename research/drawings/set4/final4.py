import sys, pandas as pd
SP = sys.argv[1]; src = open(f"{SP}/set1/gen.py").read().replace("f\"{'①②③④⑤'[i]} {NAME[t[2]]} {t[1]:,.0f}\", fontsize=11.5", "f\"{NAME[t[2]]} {t[1]:,.0f}\", fontsize=12.5").replace("n + 48", "n + 70").replace("for p in (r[2], r[3]): ax.plot(p, f(p),", "for p in (z[2] if len(z) > 2 else (r[2], r[3])): ax.plot(p, H[p] if z[0] == '하락' else L[p],")
g = {"__name__": "x"}; exec(src, g); P = pd.read_pickle(f"{SP}/set4/pool.pkl"); six, fiv = pd.Timedelta(weeks=26), pd.Timedelta(weeks=260); leak = lambda a, b: b["d"] - fiv < a["d"] + six and a["d"] < b["d"]
c = [k for k in range(len(P)) if k not in (2, 6) and not any(leak(P[k], P[j]) or leak(P[j], P[k]) for j in (2, 6))]; print("안 겹치는 후보", c, "2-6 겹침", leak(P[2], P[6]) or leak(P[6], P[2]))
def rel(q):                                                       # 이미 주중에 넘은 가로 저항이면 그 위 스윙 고점으로
    x = q["x"]; H, C = x.h.values, x.c.values; n = len(x); z = q["ls"][0]
    if z[0] == "가로" and H[z[1][2]+5:].max() > z[1][0]:
        hs = [i for i in range(n - 60, n - 4) if H[i] == H[i-4:i+5].max() and H[i] >= H[i+1:].max()]
        if hs: m = min(hs, key=lambda i: H[i]); q["ls"][0] = ("가로", (H[m], 0.0, m, m), [m]); print("  가로 저항 고침", round(z[1][0]), "→", round(H[m]))
    return q
if c:
    out = {7: rel(P[c[0]]), 8: P[6], 9: rel(P[2])}
    for n, q in out.items(): print(n, round(q["x"].c.iloc[-1]), g["draw"](q["x"], q["ls"], f"{n}번 (주봉 5년, 미국 지수, 이름과 날짜, 가격은 가림)", f"{SP}/set4/week_{n}.png"))
    pd.to_pickle(out, f"{SP}/set4/sent.pkl")
    from PIL import Image
    ims = [Image.open(f"{SP}/set4/week_{i}.png").resize((1000, 562)) for i in out]; M = Image.new("RGB", (1000, 1686), "white"); [M.paste(im, (0, 562 * i)) for i, im in enumerate(ims)]; M.save(f"{SP}/set4/check.png")
