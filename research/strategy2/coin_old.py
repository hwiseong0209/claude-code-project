"""전략 2 끼워맞추기 검사 B(12/26): 만들 때 안 본 2019~2024년. 1시간봉이 없어 일봉으로 흉내(하루 값차이 2배 → 다음 날 시가 매수, 차이가 0 되면 다음 날 시가 매도, 손절 -20%). 먼저 2025~26년에서 흉내가 진짜와 비슷한지 본다.
결과 보기 전 기준: 2019~2024 합계가 (1) 평균 플러스 (2) 아무 때나보다 좋고 주 묶음 t 2 이상 (3) 종목 60% 이상 플러스 (4) 여섯 해 중 4해 이상 플러스. 지금 살아 있는 종목만이라 조금 좋게 나올 수 있음."""
import sys, io, json, zipfile, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X; SP = sys.argv[1]; H = {"User-Agent": "Mozilla/5.0"}; FEE = .002; t_ = lambda v: v.mean() / v.std() * len(v) ** .5; rng = np.random.default_rng(0)
def cz(u):
    for k in range(3):
        try: z = zipfile.ZipFile(io.BytesIO(U.urlopen(U.Request(u, headers=H), timeout=20).read())); return pd.read_csv(z.open(z.namelist()[0]), header=None).iloc[:, [0, 4]]
        except Exception: pass
with X(12) as p: B = pd.concat([x for x in p.map(cz, [f"https://data.binance.vision/data/spot/monthly/klines/BTCUSDT/1h/BTCUSDT-1h-{m}.zip" for m in pd.period_range("2018-10", "2024-12", freq="M")]) if x is not None])
t = pd.to_numeric(B[0], errors="coerce"); B = B[t.notna()]; B = pd.Series(B[4].astype(float).values, pd.to_datetime(t.dropna().astype("int64"), unit="ms") + pd.Timedelta(hours=1)); N = pd.read_pickle(f"{SP}/coin/BTCUSDT.pkl").c; N.index = N.index + pd.Timedelta(minutes=5); B = pd.concat([B, N[N.index > B.index[-1]]]).sort_index(); B = B[~B.index.duplicated()]
def day(s):
    for k in range(3):
        try: j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&period1=1538352000&period2=1798300000", headers=H), timeout=20))["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({n[0]: q[n] for n in ("open", "high", "low", "close")}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna(); return s, d[~d.index.duplicated()]
        except Exception: pass
    return s, None
ST = {"MSTR": "2020-09-01", "COIN": "2021-05-01", "MARA": "2019-01-01", "RIOT": "2019-01-01", "HUT": "2021-07-01", "CLSK": "2021-01-01", "CIFR": "2021-10-01", "WULF": "2022-01-01", "IREN": "2021-12-01", "BTDR": "2023-05-01", "HIVE": "2021-07-01", "BTBT": "2020-10-01", "CORZ": "2024-02-01", "HOOD": "2021-08-15"}
with X(8) as p: D = {s: d for s, d in p.map(day, ST) if d is not None}
def run(s):
    d = D[s][ST[s]:].copy(); cl = (d.index + pd.Timedelta(hours=16)).tz_localize("America/New_York").tz_convert("UTC").tz_localize(None); lb, le = np.log(d.c), np.log(pd.Series(B.reindex(cl, method="ffill").values, d.index)); x, y = le.diff(), lb.diff(); be = (x.rolling(20).cov(y) / x.rolling(20).var()).shift(1); g = be * x - y; z = (g / g.rolling(20).std().shift(1)).values; o, l, c = d.o.values, d.l.values, d.c.values; T = []; i = 42; n = len(d)
    while i < n - 1:
        if not z[i] >= 2: i += 1; continue
        k = i + 1; p = o[k]; j = k; q = None; G = g.values[i]
        while j < n:
            if l[j] <= p * .8: q = p * .8 if j == k else min(o[j], p * .8); break
            if z[j] <= 0 and j + 1 < n: q = o[j + 1]; j += 1; break
            j += 1
        q = c[-1] if q is None else q; T.append((d.index[k], q / p - 1 - FEE, max(j - k, 1))); i = max(j, i + 1)
    T = pd.DataFrame(T, columns=["d", "r", "n"]); yr = d.index.year.values
    T["x"] = [r - np.mean([o[min(k + h, n - 1)] / o[k] - 1 - FEE for k in rng.choice(np.where((yr == a.year)[:-1])[0], 60)]) for a, r, h in zip(T.d, T.r, T.n)]; return T.assign(s=s)
Z = pd.concat([run(s) for s in D])
def sh(n, v): w = v.d.dt.strftime("%G-%V"); print(f"{n:16s} {len(v)}번 승 {(v.r > 0).mean():.0%} 평균 {v.r.mean():+.2%} 아무 때보다 {v.x.mean():+.2%} | 주 묶음 t {t_(v.r.groupby(w).mean()):.1f} / {t_(v.x.groupby(w).mean()):.1f} | 이길 때 {v.r[v.r > 0].mean():+.1%} 질 때 {v.r[v.r <= 0].mean():+.1%} | 플러스 종목 {(v.groupby('s').r.mean() > 0).sum()}/{v.s.nunique()}")
sh("흉내 2025~26", Z[Z.d >= "2025-01-01"]); O = Z[Z.d < "2025-01-01"]; sh("안 본 2019~24", O); [sh(f"  {y}년", O[O.d.dt.year == y]) for y in range(2019, 2025) if (O.d.dt.year == y).sum() > 2]; print({s: f"{len(v)}번 {v.r.mean():+.1%}" for s, v in O.groupby("s")}); print("보유 중간", O.n.median(), "일 | 제일 번 5번 빼면", f"{O.r.sort_values()[:-5].mean():+.2%}")
