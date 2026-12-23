import sys; SP = sys.argv[1]
s = open(f"{SP}/mine/draw.py").read(); s = s[:s.index("top = int(")].replace('pd.read_pickle(f"{SP}/mine/x.pkl")', 'pd.read_pickle(f"{SP}/mine/after.pkl")["x"].iloc[:235]'); exec(s)
idx = x.index; ps = lambda t: idx.get_loc(pd.Timestamp(t)); top = 4; dn, bk = ln(H, 4, 131), ln(L, 52, 120); S = 95
fig, ax = plt.subplots(figsize=(12, 6.75), dpi=200); ax.axvspan(169.5, n, color="#f1f1ee", zorder=0)
for k in range(S, n):
    r = x.iloc[k]; c = "#00b894" if r.c >= r.o else "#ec4647"; ax.vlines(k, r.l, r.h, color=c, lw=1.2); ax.add_patch(plt.Rectangle((k-.36, min(r.o, r.c)), .72, max(abs(r.c-r.o), .6), color=c))
R_ = n + 1
for f, col, s_ in ((lambda k: H[4], RED, "① 가로 저항"), (bk, BLUE, "②"), (dn, GOLD, "③")): ax.plot([S, R_], [f(S), f(R_)], color=col, lw=2, zorder=3); ax.text(R_ + 1, f(R_), s_, fontsize=12, color=INK, va="center")
nt = lambda s_, xy, xt, ha="center": ax.annotate(s_, xy=xy, xytext=xt, fontsize=12, color=INK, ha=ha, arrowprops=dict(arrowstyle="-", color=INK, lw=1))
nt("8/1 ① 돌파\n숏 손절 -1%", (ps("2016-08-01"), H[ps("2016-08-01")]), (ps("2016-08-01") - 12, 1530)); nt("9/9 ② 닿음\n롱 전환", (ps("2016-09-09"), bk(ps("2016-09-09"))), (ps("2016-09-09") - 6, 1545)); nt("9/21 직전 고점\nTQQQ +4.7%", (ps("2016-09-21"), 1510.7), (ps("2016-09-21") + 5, 1575)); nt("9/12 최저 1,456\n③까지 안 옴", (ps("2016-09-12"), L[ps("2016-09-12")]), (ps("2016-09-12") + 8, 1425))
ax.text(173, 1312, "그 뒤 13주", fontsize=12, color="#555555"); ax.set_xlim(S - 1, n + 14); ax.set_ylim(1300, 1600); t = ["2016-05-02", "2016-06-01", "2016-07-01", "2016-08-01", "2016-09-01", "2016-10-03"]; ax.set_xticks([ps(k) for k in t]); ax.set_xticklabels([f"{k[:4]}.{int(k[5:7])}" for k in t]); ax.grid(axis="y", color="#e6e6e6", lw=.8); ax.set_axisbelow(True)
for z in ("top", "right"): ax.spines[z].set_visible(False)
for z in ("left", "bottom"): ax.spines[z].set_color("#cccccc")
ax.tick_params(colors="#666666", labelsize=11); ax.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{v:,.0f}")); ax.set_title("결과: 숏은 하루 만에 손절, ② 롱은 성공", loc="left", fontsize=14, fontweight="bold", color=INK); fig.tight_layout(); fig.savefig(f"{SP}/mine/result.png", facecolor="white")
