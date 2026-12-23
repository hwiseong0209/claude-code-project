import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.argv = ["x", SP, "5min", "dev"]; sys.path.insert(0, f"{SP}/pf"); import intra as I, orb as B
def trades(t, sd, N=6, R=3, rvm=1.5, gp=.003):
    O, H, L, C, V, days = B.mat(t, sd); n = len(C); dh, dl, dc, do = H.max(1), L.min(1), C[:, -1], O[:, 0]; ma = pd.Series(dc).rolling(20).mean().shift().values; pc = np.r_[np.nan, dc[:-1]]; rv = V[:, 0] / pd.Series(V[:, 0]).rolling(14).mean().shift().values; out = []; fee = .002 / (3 if t in I.X3 else 1)
    for i in range(20, n):
        if not (pc[i] > ma[i] and do[i] / pc[i] - 1 > gp and rv[i] > rvm): continue
        hi, lo = H[i, :N].max(), L[i, :N].min(); e = None
        for j in range(N, 78):
            if e is None:
                if j >= 66: break
                if H[i, j] <= hi: continue
                e = max(O[i, j], hi); j0 = j; T = e + R * (e - lo); x = None
                if L[i, j] <= lo: x = lo
                elif H[i, j] >= T: x = T
            else: x = min(O[i, j], lo) if L[i, j] <= lo else max(O[i, j], T) if H[i, j] >= T else None
            if x: break
        if e is None: continue
        x = x or C[i, 77]; out.append((t, days[i], sd, j0, j, x / e - 1 - fee, e / lo - 1))
    return out
def g(a): r = a.r.values; w = r[r > 0]; l = r[r <= 0]; return f"{len(r)}번 {len(w)/max(1,len(r)):.0%} 손익비 {w.mean()/-l.mean():.2f} 평균 {r.mean()*100:+.2f}% (이길때 {w.mean()*100:+.1f} 질때 {l.mean()*100:+.1f}) 날짜 {a.d.nunique()}일" if len(w) and len(l) else f"{len(r)}번"
if __name__ == "__main__":
    mk = lambda T, sd, **k: pd.DataFrame([z for t in T for z in trades(t, sd, **k)], columns=["t", "d", "sd", "j0", "j1", "r", "risk"])
    a = mk(I.DEV, "숏"); a["y"] = a.d.astype(str) >= I.CUT; print("원래 종목 숏 앞해", g(a[~a.y])); print("              뒷해", g(a[a.y])); print("  종목별", {t: f"{len(z)}번 {(z.r>0).mean():.0%} {z.r.mean()*100:+.1f}" for t, z in a.groupby("t")}); u = a.groupby("d").r.agg(["size", "mean"]); print("  날짜로 묶으면", len(u), "일, 플러스인 날", f"{(u['mean']>0).mean():.0%}", f"평균 {u['mean'].mean()*100:+.2f} t {u['mean'].mean()/(u['mean'].std()/np.sqrt(len(u))):.1f}"); print("  많이 겹친 날", u.sort_values("size").tail(6).round(3).to_dict("index")); a.to_pickle(f"{SP}/pf/cand_dev.pkl")
    if len(sys.argv) and __import__("os").environ.get("OPEN") == "1":
        b = mk(I.NEW, "숏"); b.to_pickle(f"{SP}/pf/cand_new.pkl"); print("★ 새 8종목 숏", g(b)); b["y"] = b.d.astype(str) >= I.CUT; print("   앞해", g(b[~b.y])); print("   뒷해", g(b[b.y])); print("  ", {t: f"{len(z)}번 {(z.r>0).mean():.0%} {z.r.mean()*100:+.1f}" for t, z in b.groupby("t")}); print("참고 롱 원래", g(mk(I.DEV, "롱")), "| 새 종목", g(mk(I.NEW, "롱")))
