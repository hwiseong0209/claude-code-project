import sys, io, json, time, contextlib, warnings, urllib.request, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import win55 as W
SO, Z = W.SO, W.Z; I = W.ind(SO); f = W.f; N = ["RSI2<10 (추세 안 봄)", "RSI2<10, 5일선 위에서 매도"]
for nm in N:
    sig, ex = I[nm]; t = W.run(SO, sig, ex); t = t[t.d >= "2000"]; print("==", nm); print("  종가 매매", f(t), "보유 중 최저", f"{t.low.min()*100:.0f}%")
    S = Z["SOXL"].c; q = t[t.d >= S.index[0]].copy(); q["real"] = [S.get(e, np.nan) / S.get(d, np.nan) - 1.002 for d, e in zip(q.d, q.e)]; print("  실제 속슬 2010~", f"{len(q)}번 {(q.real>0).mean():.0%} {q.real.mean()*100:+.2f}% (합성 {q.r.mean()*100:+.2f}%)", "차이 최대", f"{(q.real-q.r).abs().max()*100:.1f}%p", "최악", f"{q.real.min()*100:.0f}%")
    d = W.run(SO, sig, ex, delay=True); d = d[d.d >= "2000"]; print("  다음 날 시가 매매", f(d), "| 00~12", f(d[d.d < "2013"]), "| 13~24", f(d[(d.d >= "2013") & (d.d < "2024-12-22")]), "| 최근2년", f(d[d.d >= "2024-12-22"]))
    for st in (.02, .05, .10): z = W.run(SO, sig, ex, stop=st); z = z[z.d >= "2000"]; print(f"  본주 -{st:.0%} 손절", f(z), f"최악 {z.r.min()*100:.0f}%")
    print("  가장 크게 잃은 다섯", [(str(a.date()), f"{b*100:.0f}%", n) for a, b, n in t.sort_values("r").head(5)[["d", "r", "n"]].itertuples(index=False)]); y = t.groupby(t.d.dt.year).r.agg(["size", lambda v: (v > 0).mean(), "sum"]); print("  해마다 합계", {k: f"{v['sum']*100:+.0f}" for k, v in y.iterrows()}, "플러스 해", int((y["sum"] > 0).sum()), "/", len(y))
    for k in ("QQQ", "SPY"): D = Z[k]; a = W.run(D, *W.ind(D)[nm]); a = a[a.d >= "2000"]; b = W.rnd(D, a, up="안 봄" not in nm); print("  ", k, f(a), f"아무 날 {b[0]*100:+.1f}% t{(a.r.mean()-b[0])/(a.r.std()/np.sqrt(len(a))):.1f}")
def get(t):
    r = json.load(urllib.request.urlopen(urllib.request.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=800000000&period2={int(time.time())}&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame(dict(o=q["open"], h=q["high"], l=q["low"], c=q["close"]), index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").normalize().tz_localize(None)).dropna(); return d[~d.index.duplicated(keep="last")]
print("== 처음 보는 다른 미국 ETF (3배로 계산)"); A = {n: [] for n in N}
for t in ("DIA", "IWM", "MDY", "XLK", "XLF", "XLE", "XLV", "XLY", "XLI", "XLB", "XLP", "XLU"):
    D = get(t); J = W.ind(D); L = []
    for n in N: a = W.run(D, *J[n]); a = a[a.d >= "2000"]; A[n].append(a); L.append(f(a))
    print("  ", t, D.index[0].year, " | ".join(L))
for n in N: a = pd.concat(A[n]); print("  합계", n, f(a), "| 최근2년", f(a[a.d >= "2024-12-22"]))
print("지금 RSI2", SO.c.index[-1].date(), "신호", bool(I[N[0]][0].iloc[-1]), "추세 위", bool((SO.c > SO.c.rolling(200).mean()).iloc[-1]))
