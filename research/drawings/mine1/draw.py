import sys, numpy as np, pandas as pd, matplotlib; matplotlib.use("Agg"); import matplotlib.pyplot as plt, matplotlib.font_manager as fm
SP = sys.argv[1]; x = pd.read_pickle(f"{SP}/mine/x.pkl"); n = len(x); H, L, C = x.h.values, x.l.values, x.c.values
for f in ("R", "B"): fm.fontManager.addfont(f"/usr/share/fonts/truetype/nanum/NanumSquareRound{f}.ttf")
plt.rcParams["font.family"] = "NanumSquareRound"; INK = "#191919"; RED, BLUE, GOLD, PUR = "#b3261e", "#1f5fbf", "#8a6100", "#6b3fa0"
ln = lambda v, a, b: (lambda i: v[a] + (v[b] - v[a]) / (b - a) * (i - a))
top = int(np.argmax(H[:60])); hi2 = 100 + int(np.argmax(H[100:140])); lo = 40 + int(np.argmin(L[40:60])); l2 = 115 + int(np.argmin(L[115:125])); l3 = 140 + int(np.argmin(L[140:150]))
dn, bk, sp = ln(H, top, hi2), ln(L, lo, l2), ln(L, lo, l3)
print("꼭지", top, H[top], "둘째", hi2, H[hi2], "바닥", lo, L[lo], "저점2", l2, L[l2], "저점3", l3, L[l3])
i = np.arange(n); print("하락선: 고점이 선보다 가장 높은 정도(둘째 고점까지)", ((H / dn(i) - 1)[top:hi2+1]).max(), "근처 고점", [(k, round(H[k]), f"{H[k]/dn(k)-1:+.1%}") for k in range(top + 1, hi2 + 1) if H[k] / dn(k) - 1 > -.009])
print("깨진 지지선: 저점 여유 최소", ((L / bk(i) - 1)[lo:l2+1]).min(), "첫 이탈(종가)", next(k for k in range(l2, n) if C[k] < bk(k)), "이탈 뒤:"); 
for k in range(143, 160): print(k, f"고 {H[k]:.1f} 종 {C[k]:.1f} | 깨진선 {bk(k):.1f} 고{H[k]/bk(k)-1:+.2%} 종{C[k]/bk(k)-1:+.2%} | 하락선 {dn(k):.1f} 고{H[k]/dn(k)-1:+.2%} 종{C[k]/dn(k)-1:+.2%}")
e = n - 1; print("지금", C[e], H[e], "가로", H[top], "깨진선", bk(e), "하락선", dn(e), "지지", sp(e), "지지선 저점 여유", ((L / sp(i) - 1)[lo:]).min()); print("가로 두드림", [(k, round(H[k], 1), f"{H[k]/H[top]-1:+.1%}") for k in range(n) if H[k] >= H[top] * .985 and H[k] == H[max(0, k-4):k+5].max()], "사이 저점", L[top:22].min() / H[top] - 1, L[22:e].min() / H[top] - 1)
fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200)
for k in range(n):
    r = x.iloc[k]; c = "#00b894" if r.c >= r.o else "#ec4647"; ax.vlines(k, r.l, r.h, color=c, lw=1); ax.add_patch(plt.Rectangle((k-.36, min(r.o, r.c)), .72, max(abs(r.c-r.o), .6), color=c))
R = n + 6
for f, a, col, pts in ((lambda k: H[top] + 0 * np.asarray(k, float), top, RED, []), (dn, top, GOLD, [(top, H[top]), (hi2, H[hi2])]), (bk, lo, BLUE, [(l2, L[l2])]), (sp, lo, PUR, [(lo, L[lo]), (l3, L[l3])])):
    ax.plot([a, R], [float(f(a)), float(f(R))], color=col, lw=2, zorder=3)
    for p, v in pts: ax.plot(p, v, "o", ms=9, mfc="white", mec=col, mew=2, zorder=5)
for y, s in ((H[top], "① 가로 저항 (전고점)"), (bk(R), "② 깨진 지지선"), (dn(R), "③ 꼭지에서 내려오는 선"), (sp(R), "④ 지금 지지선")): ax.text(R + 1, float(y), s, fontsize=11.5, color=INK, va="center")
ax.set_xlim(-2, n + 42); ax.set_ylim(1185, 1510); ax.set_xticks([]); ax.grid(axis="y", color="#e6e6e6", lw=.8); ax.set_axisbelow(True)
for z in ("top", "right"): ax.spines[z].set_visible(False)
for z in ("left", "bottom"): ax.spines[z].set_color("#cccccc")
ax.tick_params(colors="#666666", labelsize=11); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}"))
ax.set_title("제가 그은 선: 나스닥 일봉 170개 (날짜와 가격은 바꿔서 가림)", loc="left", fontsize=14, fontweight="bold", color=INK)
fig.tight_layout(); fig.savefig(f"{SP}/mine/my_lines.png", facecolor="white")
