"""볼린저 평균회귀 4시간봉(12/28). 규칙·합격 기준은 boll_rev.py와 같음(20봉, 2표준편차, 평균 닿으면 매도, 손절 3 x ATR14, 비용 0.2%). 봉 = 뉴욕 4·8·12·16시부터 4시간(프리·정규·애프터, 토스와 같은 자리), 야후 60분봉 약 2.9년.
종목은 일봉으로 그날 전날까지 거래대금 20일 평균 3억 달러 이상, 60일 하루 평균 움직임 3% 이상일 때만. 200일선도 일봉(전날) 기준. 상장 3년 안 된 종목은 야후가 range=730d를 거절해 빠졌음 -> boll_fill.py에서 채움.
결과: 불합격. 2표준편차 이탈은 A 1,169번 +0.56%, B 1,116번 +0.74%, 보유 4.2일(아무 때 -0.02%·+0.10%)."""
import json, time, urllib.request as U; from concurrent.futures import ThreadPoolExecutor as TX; from boll_rev import *
def dl(s):
    for i in range(3):
        try:
            r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=730d&interval=60m&includePrePost=true", headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
            d = pd.DataFrame({a[0]: q[a] for a in ("open", "high", "low", "close", "volume")}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").tz_localize(None)).dropna(); d = d[~d.index.duplicated()].sort_index()
            m = d.c.rolling(5, center=True, min_periods=3).median(); d = d[(d.c / m - 1).abs() < .15]; d["l"] = np.maximum(d.l, np.minimum(d.o, d.c) * .95); d["h"] = np.minimum(d.h, np.maximum(d.o, d.c) * 1.05); return s, d
        except Exception: time.sleep(1.5 * (i + 1))
    return s, None
def bars(z, H=4): g = z.groupby(z.index.floor(f"{H}h")); return pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last(), "v": g.v.sum()})
def prep(d, b):
    """일봉 조건을 전날 값으로 4시간봉에 붙임"""
    I = ind(d); f = pd.DataFrame({"dv": I["dv"], "mv": I["mv"], "ma": I["ma200"], "n": np.arange(len(d))}, index=d.index).shift(1); return f.reindex(b.index.normalize(), method="ffill")
def job4(a):
    s, d, z, H, n, k, stop, mv = a; b = bars(z, H); f = prep(d, b); I = ind(b, n, k); c = b.c.values; below = c < I["lo"]; pb = np.r_[False, below[:-1]]; ok = ((f.dv >= 3e8) & (f.mv >= mv) & (f.n >= 250)).values & (c >= 5); up = c > f.ma.values; R = []; tm = b.index.hour < 20
    back = ~below & pb & (c < I["mid"])
    for key, sig, o in ((("이탈", ""), below & ~pb, ok), (("복귀", ""), back, ok), (("이탈", "200일선 위"), below & ~pb, ok & up), (("복귀", "200일선 위"), back, ok & up)): R += [(s, *key, *t) for t in trades(b, I, sig, o & tm, stop, old=60)]
    g = np.random.default_rng(sum(map(ord, s)))
    for fl, o in (("", ok), ("200일선 위", ok & up)): q = np.flatnonzero(o & (c < I["mid"])); w = np.zeros(len(c), bool); w[g.permutation(q)[:max(1, len(q) // 8)]] = True; R += [(s, "아무날", fl, *t) for t in trades(b, I, w, o & tm, stop, old=60)]
    return R
def frame4(L): x = frame(L); x["day"] = (x.e - x.d).dt.total_seconds() / 86400; return x
if __name__ == "__main__":
    D = load(); p4 = f"{SP}/bb/h1.pkl"; cut = pd.Timestamp("2024-01-25")
    if not os.path.exists(p4):
        def hit(d): I = ind(d); return ((I["dv"] >= 3e8) & (I["mv"] >= .03) & (d.index >= cut)).sum() >= 20
        L = [s for s, d in D.items() if hit(d)]; t = time.time()
        with TX(8) as p: Z = {s: z for s, z in p.map(dl, L) if z is not None and len(z) > 500}
        pd.to_pickle(Z, p4); print("4시간봉 종목", len(L), "받음", len(Z), round(time.time() - t), "초"); sys.exit()
    Z = pd.read_pickle(p4); L = sorted(Z); A = set(L[::2])
    with Pool(4) as p: X = frame4(p.map(job4, [(s, D[s], Z[s], 4, 20, 2., 3., .03) for s in L], chunksize=8))
    X.to_pickle(f"{SP}/bb/X4.pkl"); print("종목", len(L))
    for e, f in (("이탈", ""), ("복귀", ""), ("이탈", "200일선 위"), ("복귀", "200일선 위")):
        x = X[(X.ent == e) & (X.flt == f)]; y = X[(X.ent == "아무날") & (X.flt == f)]; print(f"\n## 4시간봉 {e} {f}")
        for n, g in (("A(고르기)", lambda q: q.s.isin(A)), ("B(안 봄)", lambda q: ~q.s.isin(A))): z = x[g(x)]; print(f"  {n}: {desc(z)}\n      아무 때 {desc(y[g(y)])}\n      해마다", {int(k): f"{v:+.1%}" for k, v in z.groupby(z.d.dt.year).r.mean().items()})
