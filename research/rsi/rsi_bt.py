"""SOXL RSI(14) 되돌림. 봉 = 뉴욕 시각 0시부터 H시간(토스와 같음), 주간거래 자리는 거래 없으면 그대로 둔 봉."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; FEE = .002; NY = "America/New_York"
def bars(z, H):
    k = z.index.tz_localize(None).floor(f"{H}h"); b = z.groupby(k).agg(o=("o", "first"), h=("h", "max"), l=("l", "min"), c=("c", "last"), v=("v", "sum")); full = pd.date_range(k[0], k[-1], freq=f"{H}h"); wd, h = full.weekday, full.hour; day = (wd < 5) & (h >= 4) & (h < 20); ov = ((h >= 20) & np.isin(wd, (6, 0, 1, 2, 3))) | ((h < 4) & (wd < 5)); b = b.reindex(full); trd = b.c.notna(); hol = pd.Series(trd.values, full).groupby(full.date).transform("any").values
    keep = trd.values | (ov & True); b = b.assign(trd=trd)[keep]; b = b.assign(c=b.c.ffill()); return b.assign(**{q: b[q].fillna(b.c) for q in "ohl"})
def rsi(c, n=14):
    x = c.diff(); u, w = x.clip(lower=0).values, (-x).clip(lower=0).values; out = np.full(len(c), np.nan); U, W = u[1:n + 1].mean(), w[1:n + 1].mean(); out[n] = 100 * U / (U + W)
    for i in range(n + 1, len(c)): U, W = (U * (n - 1) + u[i]) / n, (W * (n - 1) + w[i]) / n; out[i] = 100 * U / (U + W) if U + W else 50
    return pd.Series(out, c.index)
def run(b, buy=30, sell=45, stop=None, sig=None, delay=0):
    r = (b.r if sig is None else sig).values; c, l, o, h = b.c.values, b.l.values, b.o.values, b.trd.values; T_, i, n = [], 15, len(b); armed = True
    while i < n:
        if r[i] > buy: armed = True
        if armed and r[i] <= buy and h[i]:
            p = c[i]; j = i + 1; out = None; lo = p; st = False
            while j < n:
                if stop and l[j] <= p * (1 - stop): out = min(o[j], p * (1 - stop)); lo = min(lo, out); st = True; break
                lo = min(lo, l[j])
                if r[j] >= sell and h[j]: out = c[j]; break
                j += 1
            jj = min(j, n - 1); T_.append(dict(i=i, j=jj, d=b.index[i], e=b.index[jj], p=p, x=out if out else c[-1], open=out is None, r=(out if out else c[-1]) / p - 1 - FEE, lo=lo / p - 1, rsi=r[i])); armed = not st; i = j + 1; continue
        i += 1
    return pd.DataFrame(T_)
def g(t):
    v = t.r; e = np.cumprod(1 + v); hd = (t.e - t.d).dt.total_seconds() / 86400; return f"{len(t):3d}번 {(v > 0).mean():4.0%} 평균 {v.mean():+.1%} 이길때 {v[v > 0].mean():+.1%} 질때 {v[v <= 0].mean():+.1%} 최악 {v.min():+.0%} 산뒤최저 중앙 {t.lo.median():+.0%}/최악 {t.lo.min():+.0%} 보유 {hd.median():.1f}일/최장 {hd.max():.0f} 전부복리 {e.iloc[-1] - 1:+.0%} 복리낙폭 {(e / np.maximum(1, np.maximum.accumulate(e)) - 1).min():+.0%}"
if __name__ == "__main__":
    z = pd.read_pickle(f"{SP}/rsi/soxl1m.pkl"); x = pd.read_parquet("/home/user/claude-code-project/data/stock_SOXX_5m.parquet"); x.columns = [c[0] for c in x.columns]; x.index = pd.to_datetime(x.index, utc=True).tz_convert(NY); rng = np.random.default_rng(2)
    for H in (4, 2):
        b = bars(z, H); b["r"] = rsi(b.c); q = b.c[:"2026-12-22 19:59"].copy(); q[pd.Timestamp("2026-12-22 20:00")] = 36.98; rr = rsi(q); print(f"##### {H * 60}분", len(b), "지금 RSI", round(rr.iloc[-1], 2), "9평균", round(rr.rolling(9).mean().iloc[-1], 2), "여름 봉 시작 시각", sorted(set(b["2026-07-06":"2026-07-10"].index.hour)))
        t = run(b); t.to_pickle(f"{SP}/rsi/t{H}.pkl"); b.to_pickle(f"{SP}/rsi/b{H}.pkl"); print("기본 30/45", g(t)); print("  끝난 거래만", g(t[~t.open])) if t.open.any() else None; ym = t.d.dt.strftime("%Y-%m")
        for a, e in (("2024-12", "2025-06"), ("2025-07", "2025-12"), ("2026-01", "2026-06"), ("2026-07", "2026-12")): m = (ym >= a) & (ym <= e); print("   ", a, "~", e, g(t[m]))
        print(" 매도"); [print("  ", s, g(run(b, 30, s))) for s in (35, 40, 45, 50, 55, 60, 70)]; print(" 매수"); [print("  ", s, g(run(b, s, 45))) for s in (20, 25, 28, 30, 32, 35)]; print(" 손절"); [print(f"   -{s:.0%}", g(run(b, 30, 45, s))) for s in (.05, .1, .15, .2, .3)]
        bx = bars(x, H); rx = rsi(bx.c).reindex(b.index).ffill(); m = b.index >= bx.index[20]; print(" 속스 신호", g(run(b[m], sig=rx[m]))); c = b.c.values; ok = np.where(b.trd.values)[0]; ok = ok[(ok > 15) & (ok < len(c) - 60)]; K = (t.j - t.i).values; sim = np.array([np.mean([c[min(s + k, len(c) - 1)] / c[s] - 1 - FEE for s, k in zip(rng.choice(ok, len(K)), K)]) for _ in range(4000)]); print(" 아무 때나 같은 시간", f"{sim.mean():+.1%} 이보다 좋은 경우 {(sim >= t.r.mean()).mean():.0%}", "| 제일 번 3번 빼면", f"{t.r.drop(t.r.nlargest(3).index).mean():+.1%}", "| 그냥 보유", f"{c[-1] / c[15] - 1:+.0%}")
        kt = lambda s: (s + pd.Timedelta(hours=H)).dt.tz_localize(NY).dt.tz_convert("Asia/Seoul"); w = t.assign(산때=kt(t.d).dt.strftime("%y-%m-%d %H시"), 판때=kt(t.e).dt.strftime("%y-%m-%d %H시")); w[["r", "lo"]] = (w[["r", "lo"]] * 100).round(1); print((w if H == 4 else w[(w.r.abs() > 10) | (w.i >= w.i.iloc[-6])])[["산때", "판때", "p", "x", "r", "lo", "rsi", "open"]].round(2).to_string()); hh = kt(t.d).dt.hour; print(" 산 시각(한국)", hh.value_counts().sort_index().to_dict())
