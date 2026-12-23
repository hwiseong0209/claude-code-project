import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); cut = pd.Timestamp("2026-10-01").date(); rows = []
def sell(w, i, mode):
    p, on, j = w[i, 0], False, i
    while j < 15 or (on and j < 30):
        if mode == "2%" and w[j, 1] >= p * 1.02: return max(w[j, 0] / p - 1, .02) - FEE
        if mode == "음봉" and w[j, 1] >= p * 1.01: on = True
        j += 1
        if on and w[j - 1, 3] < w[j - 1, 0]: break
    return w[j, 0] / p - 1 - FEE
for x in [x for x in G.index if x >= pd.Timestamp("2026-06-02").date()]:
    k = day(x, B) if x >= B.index[0].date() else day(x, E, 3); k = day(x, yk) if k is None else k; q = sh(x)
    if k is None or q is None: continue
    w = k.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill()[["o", "h", "l", "c"]].values; b = [(z.c - z.o).values for z in q]; o = [z.o.values for z in q]; gp = np.array([G.삼[x], G.닉[x]]); a = (q[0].c + q[1].c).values / 2; r = dict(d=x)
    for i in (2, 3, 4, 5): r[f"av{i}"] = ((1 + gp) * np.array([o[0][i], o[1][i]]) - 1).mean(); r[f"up{i}"] = min(o[0][i], o[1][i]) - 1; r[f"ku{i}"] = w[i, 0] / w[0, 0] - 1; [r.__setitem__(f"{m}{i}", sell(w, i, m)) for m in ("음봉", "2%")]; p = w[i, 0]; r[f"hi{i}"] = w[i:15, 1].max() / p - 1; r[f"lo{i}"] = w[i:15, 2].min() / p - 1
    for j in range(5): r[f"s{j}"], r[f"h{j}"], r[f"k{j}"] = b[0][j] > 0, b[1][j] > 0, w[j, 3] > w[j, 0]
    r["뒤"] = a[9] / ((o[0][3] + o[1][3]) / 2) - 1; r["양봉수"] = sum((q[0].c + q[1].c).values[3:10] > (q[0].o + q[1].o).values[3:10]); rows.append(r)
R = pd.DataFrame(rows); R.to_pickle(f"{SP}/koru/R23.pkl"); two = R.s1 & R.s2 & R.h1 & R.h2 & (R.up3 > 0); ka = R.k1 & R.k2
C = (("아무 날 9:03", R.up3 > -9, 3), ("㉮둘 다 양봉 2개", two, 3), ("㉯삼전만 양봉 2개", R.s1 & R.s2 & (R.up3 > 0), 3), ("㉰둘 다 양봉 3개", two & R.s3 & R.h3, 4), ("㉱㉮+평균 1.3%↑", two & (R.av3 >= .013), 3), ("㉲㉮+코루도 양봉 2개", two & ka, 3), ("㉮+평균 1.3% 미만", two & (R.av3 < .013), 3), ("㉱+코루도 양봉", two & ka & (R.av3 >= .013), 3), ("앞 규칙인데 ㉮ 아님", (R.av3 >= .013) & (R.up3 > 0) & ~two, 3), ("2분 매수: 9:01봉 둘 다 양봉", R.s1 & R.h1 & (R.up2 > 0), 2))
for n, c, i in C:
    q = R[c]; print(f"{n:20s} {len(q)}번 월 {len(q)/6.7:.1f} | 음봉매도 {g(q[f'음봉{i}'])} 10~12월 {g(q[f'음봉{i}'][q.d>=cut])} 6~9월 {g(q[f'음봉{i}'][q.d<cut])} | 2% {g(q[f'2%{i}'])} 10~12월 {g(q[f'2%{i}'][q.d>=cut])} | 살 때 코루 {q[f'ku{i}'].mean():+.1%} 최고 {q[f'hi{i}'].median():+.1%} 최저 {q[f'lo{i}'].median():+.1%} t {q[f'음봉{i}'].mean()/q[f'음봉{i}'].std()*len(q)**.5:.2f}")
q = R[two]; print("9:03 그 모양 → 9:10까지 더 오름", f"{(q.뒤>0).mean():.0%}", "+0.5%↑ 더 오름", f"{(q.뒤>=.005).mean():.0%}", "| 7봉 중 양봉 5개↑", f"{(q.양봉수>=5).mean():.0%}"); z = q[["d", "av3", "up3", "ku3", "뒤", "음봉3", "2%3", "hi3", "lo3"]].copy(); z[z.columns[1:]] = (z[z.columns[1:]] * 100).round(1); print(z.to_string(index=False))
m = Y["005930.KS", "1m"]; m = m[T("2026-12-23", "09:00"):T("2026-12-23", "09:12")]; print("오늘 삼전 실제 1분봉", [(f"{i:%H:%M}", "양" if c > o else "음" if c < o else "-") for i, o, c in zip(m.index, m.o, m.c)]); m = Y["000660.KS", "1m"]; m = m[T("2026-12-23", "09:00"):T("2026-12-23", "09:12")]; print("닉스", [(f"{i:%H:%M}", "양" if c > o else "음" if c < o else "-") for i, o, c in zip(m.index, m.o, m.c)])
