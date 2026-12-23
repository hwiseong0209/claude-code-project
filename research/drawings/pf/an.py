import sys, numpy as np, pandas as pd; SP, f, Y = sys.argv[1], sys.argv[2], [float(x) for x in sys.argv[3].split(",")]; nm, CFG, R = pd.read_pickle(f"{SP}/pf/{f}.pkl"); rows = []
for sd, s in R.items():
    n, w, a, b = (s[:, k] for k in range(4)); l = n - w
    with np.errstate(all="ignore"): wr = w / n; pf = (a / w) / (-b / l); mu = (a + b) / n
    for c in range(n.shape[1]):
        for g in range(n.shape[2]): rows.append((sd, *nm[g], *CFG[c], *[z for p in range(n.shape[0]) for z in (n[p, c, g], wr[p, c, g], pf[p, c, g], mu[p, c, g] * 100)]))
P = len(Y); col = ["방향", "신호", "추세", "진입", "손절", "청산"] + [f"{k}{p}" for p in range(P) for k in ("n", "승", "비", "평")]; T = pd.DataFrame(rows, columns=col); T.to_pickle(f"{SP}/pf/{f}_T.pkl"); print("조합", len(T))
for m in (50, 20, 5): z = T[(T.n0 >= m * Y[0])]; k = z[(z["승0"] > .5) & (z["비0"] >= 2)]; print(f"1년 {m}번 이상 {len(z)}개 중 고르는 기간 통과 {len(k)}", "→ 다음 기간도", [int(((k[f'승{p}'] > .5) & (k[f'비{p}'] >= 2)).sum()) for p in range(1, P)], "→ 모두", int(np.all([(k[f'승{p}'] > .5) & (k[f'비{p}'] >= 2) for p in range(1, P)], axis=0).sum()) if len(k) else 0)
pd.set_option("display.width", 250); pd.set_option("display.max_columns", 50); z = T[T.n0 >= 50 * Y[0]].copy(); print("승률별 최고 손익비 (고르는 기간, 1년 50번 이상)"); z["칸"] = (z["승0"] * 20).round() / 20; print(z.loc[z.groupby("칸")["비0"].idxmax()].round(2).to_string(index=False))
z["손익합"] = z["승0"] * z["비0"] / (1 - z["승0"]); print("벌고 잃는 비율 최고"); print(z.sort_values("손익합", ascending=False).head(12).round(2).to_string(index=False))
z = T[T.n0 >= 5 * Y[0]].copy(); k = z[(z["승0"] > .5) & (z["비0"] >= 1.8)]; print("드문 것까지 가까운 조합"); print(k.sort_values("평0", ascending=False).head(12).round(2).to_string(index=False))
