"""바이낸스 공개 자료: 1시간봉(시장가 매수량 포함) + 미결제약정(5분). 인자: 저장 폴더, 종목들"""
import sys, io, re, zipfile, time, urllib.request as U, urllib.error, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor
D, S = sys.argv[1], sys.argv[2:]; B = "https://s3-ap-northeast-1.amazonaws.com/data.binance.vision"
def raw(u):
    for i in range(4):
        try: return U.urlopen(u, timeout=20).read()
        except Exception: time.sleep(.5 * (i + 1))
    return None
def ls(p):
    o, m = [], ""
    while True:
        x = raw(f"{B}?prefix={p}&marker={m}").decode(); k = re.findall(r"<Key>([^<]+)</Key>", x); o += [z for z in k if z.endswith(".zip")]
        if "<IsTruncated>true" not in x: return o
        m = k[-1]
def rd(k):
    b = raw(f"{B}/{k}"); z = zipfile.ZipFile(io.BytesIO(b)); return pd.read_csv(z.open(z.namelist()[0]), header=None, dtype=str, low_memory=False)
def job(s):
    a = s + "USDT"; K = ls(f"data/futures/um/daily/klines/{a}/1h/"); M = ls(f"data/futures/um/daily/metrics/{a}/"); return s, K, M
with ThreadPoolExecutor(48) as e:
    L = list(e.map(job, S)); F = {k: e.submit(rd, k) for _, K, M in L for k in K + M}; bad = 0
    for s, K, M in L:
        P = []
        for k in K:
            try: P.append(F[k].result())
            except Exception: bad += 1
        k = pd.concat(P); k = k[k[0].str.isdigit()].iloc[:, [0, 1, 2, 3, 4, 5, 9]].astype(float); k.columns = "t o h l c v tb".split(); k.index = pd.to_datetime(k.t, unit="ms", utc=True); k = k[~k.index.duplicated()].sort_index()
        Q = []
        for m in M:
            try: Q.append(F[m].result())
            except Exception: bad += 1
        q = pd.concat(Q); q = q[q[0].str.match(r"^\d")]; oi = pd.Series(pd.to_numeric(q[2]).values, pd.to_datetime(q[0], utc=True)); oi = oi[~oi.index.duplicated()].sort_index()
        k["oi0"] = oi.reindex(k.index, method="ffill", tolerance=pd.Timedelta("15min")).values; k["oi1"] = oi.reindex(k.index + pd.Timedelta("1h"), method="ffill", tolerance=pd.Timedelta("15min")).values; k.drop(columns="t").to_pickle(f"{D}/{s}.pkl")
print(len(S), "종목 끝, 못 받은 파일", bad)
