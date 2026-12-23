"""24시간 캔들(2026-12-07 한국 시간부터). 자리 찾기 + 결과"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; sys.path.insert(0, f"{SP}/day"); import pipe as P, tri7 as T3, stp as S, part as Pt, ext as Ex
def frame(t):
    d = pd.read_parquet(f"/home/user/quant/data/stock_{t}_5m.parquet"); d.index = d.index.tz_convert("America/New_York"); d = d.rename(columns=dict(open="o", high="h", low="l", close="c", volume="v"))[list("ohlcv")]; d = d["2026-11-20":]; h = d.index.hour; return d
def job(a): t, iv, D, D5 = a; x = Ex.job(a); return x if not len(x) else x[x.sig >= pd.Timestamp("2026-12-06 21:00", tz="America/New_York")]
if __name__ == "__main__":
    from multiprocessing import Pool
    X = {t: frame(t) for t in sys.argv[2].split(",")}; J = [(t, iv, D if iv == "5m" else D.resample("60min" if iv == "60mx" else iv[:-1] + "min").agg(P.ag).dropna(), D) for t, D in X.items() for iv in ("5m", "10m", "15m", "30m")]
    with Pool(4) as p: y = pd.concat(p.map(job, J, chunksize=1)).reset_index(drop=True)
    y["real"] = y.cover < .95; y.to_pickle(f"{SP}/day/h24.pkl"); pd.to_pickle({(a[0], a[1]): a[2] for a in J}, f"{SP}/day/h24X.pkl")
    for l, b in (("규칙 전부", y[~y.real & y.strict & (y["size"] <= 1) & y.trend & (y.cnt >= 3)]), ("추세·지지 안 봄", y[~y.real & y.strict & (y["size"] <= 1)]), ("오더블럭 2배까지", y[~y.real & y.strict & (y["size"] <= 2)]), ("붙기만", y[~y.real & (y["size"] <= 1)])):
        print("==", l, len(b), "속스", int((b.tk == "SOXX").sum()), f"승 {(b['깊닿']>0).mean():.0%} 평균 {b['깊닿'].mean()*100:+.2f} ({b['r깊닿'].mean()*100:+.2f})" if len(b) else "")
    b = y[(y.tk == "SOXX") & ~y.real & (y["size"] <= 2)].sort_values("d"); print(b.assign(sig=b.sig.dt.tz_convert("Asia/Seoul").dt.strftime("%m/%d %H:%M"), d=b.d.dt.tz_convert("Asia/Seoul").dt.strftime("%m/%d %H:%M"), r=b["깊닿"] * 300 + .4)[["iv", "sd", "sig", "d", "strict", "size", "trend", "cnt", "gapb", "px", "z1", "tp", "r"]].round(2).to_string())
