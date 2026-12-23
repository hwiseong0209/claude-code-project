import sys, numpy as np, pandas as pd; SP = sys.argv[1]; A = pd.read_pickle(f"{SP}/all/big3.pkl"); g = lambda r: f"{len(r)}번 {(r>0).mean():.0%} {r[r>0].mean()/-r[r<=0].mean():.2f}:1 {r.mean()*100:+.2f}%"
for ent in ("종가", "시가"):
    x = A[(A.k == "가 볼린저") & (A.rk <= 30) & (A.ent == ent)]; b = A[(A.k == "가아무") | (A.k == "가 아무")]; b = b[(b.rk <= 30) & (b.ent == ent)]; print("상위30", ent, g(x.r), "| 아무 날", g(b.r), "|", [g(x.r[(x.d >= u) & (x.d < v)]) for u, v in (("2000", "2013"), ("2013", "2024-12-22"), ("2024-12-22", "2030"))], "최악", f"{x.r.min():.0%}", "이길때", f"{x.r[x.r>0].mean():+.1%}", "질때", f"{x.r[x.r<=0].mean():+.1%}", "보유", round(x.n.mean(), 1), "손절폭", f"{x.risk.median():.1%}", "종목", x.t.nunique())
    for k in (15, 20, 40, 50): print("   상위", k, g(A[(A.k == "가 볼린저") & (A.rk <= k) & (A.ent == ent)].r))
cap = pd.read_pickle(f"{SP}/all/uni.pkl").set_index("T").cap / 1e9; Z = []
for k in range(4):
    for t, d in pd.read_pickle(f"{SP}/all/d{k}.pkl").items():
        if d.index[-1] == pd.Timestamp("2026-12-21") and len(d) > 200: d = d.astype(float); c = d.c; pc = c.shift(); tr = pd.concat([d.h - d.l, (d.h - pc).abs(), (d.l - pc).abs()], axis=1).max(axis=1); Z.append((t, (c * d.v).tail(20).mean() / 1e9, c.iloc[-1], c.tail(200).mean(), c.tail(20).mean() - 2 * c.tail(20).std(ddof=0), tr.tail(14).mean()))
Z = pd.DataFrame(Z, columns=["t", "dv", "c", "ma", "lo", "atr"]).sort_values("dv", ascending=False).head(30); Z["cap"] = Z.t.map(cap); Z["위"] = Z.c > Z.ma; Z["하단까지"] = Z.lo / Z.c - 1; print(Z[Z.위].sort_values("하단까지", ascending=False).round(3).to_string(index=False)); print("200일선 아래", Z[~Z.위].t.tolist())
