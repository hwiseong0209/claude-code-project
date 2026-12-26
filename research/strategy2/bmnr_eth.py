"""비트마인 전용 전략 만들기 1차(12/26). 재료: 이더리움(24시간, 비트마인이 쌓아둔 자산)이 먼저 움직이고 주가가 덜 따라왔을 때 산다. 결과 보기 전 고정한 것:
 배수(beta) = 지난 20일 1시간 변화로 계산, 값차이 = 배수×이더 변화 − 주가 변화.
 ㉮ 5일 값차이가 평소의 2배(2σ) 이상 벌어지면 사고 0이 되면 팔기  ㉯ 1일 값차이로 같은 것  ㉰ 이더가 2시간에 +2% 이상인데 주가가 덜 따라왔으면 사고, 따라잡으면 팔기(이더가 산 때보다 -2%면 포기)  ㉱ 밤사이(전날 16시→9:30) 이더 +3% 이상인데 시가가 덜 뛰었으면 시가에 사고 ㉰처럼 팔기. 모두 손절 -20%, 신호 다음 봉 시가 매매, 정규장만, 수수료 0.2%.
합격(전부): 20번 이상 / 앞(~2026-03)·뒤(2026-04~) 둘 다 평균 플러스 / 아무 때나 사서 같은 시간 든 것보다 좋음 / 비슷한 짝 5개(SBET-이더, MSTR·COIN·MARA·RIOT-비트) 중 4개 이상 플러스."""
import sys, json, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X; SP = sys.argv[1]; FEE = .002; CUT = pd.Timestamp("2026-04-01")
def h1(s):
    for k in range(3):
        try: j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1h&range=729d&includePrePost=false", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; break
        except Exception as e: err = e
    else: raise err
    q = j["indicators"]["quote"][0]; d = pd.DataFrame({k[0]: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(j["timestamp"], unit="s")).dropna(); return s, d[~d.index.duplicated()]
def prep(d, C, a):
    d = d[d.index >= a].copy(); et = d.index.tz_localize("UTC").tz_convert("America/New_York"); d["day"] = et.date; first = pd.Series(d.day.values != np.r_[None, d.day.values[:-1]], d.index); end = d.index + pd.Timedelta(hours=1); last = np.r_[first.values[1:], True]; end = pd.DatetimeIndex(np.where(last, d.index + pd.Timedelta(minutes=30), end)); cc = C.c.copy(); cc.index = cc.index + pd.Timedelta(minutes=5); asof = lambda t: cc.reindex(t, method="ffill").values
    d["ec"] = asof(end); d["eo"] = asof(d.index); d["first"] = first.values; lb, le = np.log(d.c), np.log(d.ec); x, y = le.diff(), lb.diff(); d["beta"] = (x.rolling(140).cov(y) / x.rolling(140).var()).shift(1); d["Lb"], d["Le"] = lb, le
    for n, W in (("z5", 35), ("z1", 7)): g = d.beta * (le - le.shift(W)) - (lb - lb.shift(W)); d[n] = g / g.rolling(140).std().shift(1)
    d["e2"], d["b2"] = le - le.shift(2), lb - lb.shift(2); pe, pc = d.ec.shift(1), d.c.shift(1); d["en"] = np.where(d["first"], np.log(d.eo / pe), np.nan); d["bn"] = np.where(d["first"], np.log(d.o / pc), np.nan); d["pe"], d["pc"] = pe, pc; return d
def run(d, m):
    o, l, c, ec = d.o.values, d.l.values, d.c.values, d.ec.values; n = len(d); T = []; i = 150; z = d["z5" if m == "가" else "z1"].values if m in "가나" else None; be = d.beta.values
    while i < n - 1:
        if m in "가나": sig, k = z[i] >= 2, i + 1
        elif m == "다": sig, k, rb, re = d.e2.values[i] >= np.log(1.02) and d.b2.values[i] < be[i] * d.e2.values[i], i + 1, c[i - 2], ec[i - 2]
        else: sig, k, rb, re = d.en.values[i] >= np.log(1.03) and d.bn.values[i] < be[i] * d.en.values[i], i, d.pc.values[i], d.pe.values[i]
        if not sig: i += 1; continue
        p, e0, j, x, why = o[k], (ec[i] if m != "라" else d.eo.values[i]), k, None, "매도"
        while j < n:
            if l[j] <= p * .8: x = p * .8 if j == k else min(o[j], p * .8); why = "손절"; break
            done = z[j] <= 0 if m in "가나" else (np.log(c[j] / rb) >= be[i] * np.log(ec[j] / re) or ec[j] <= e0 * .98)
            if done and j + 1 < n: x = o[j + 1]; j += 1; break
            j += 1
        if x is None: x, why = c[-1], "보유"
        T.append((d.index[k], x / p - 1 - FEE, why, j - k)); i = max(j, i + 1)
    return pd.DataFrame(T, columns="d r why n".split())
if __name__ == "__main__":
    C = {k: pd.read_pickle(f"{SP}/coin/{k}USDT.pkl") for k in ("ETH", "BTC")}; PR = (("BMNR", "ETH", "2025-06-10"), ("SBET", "ETH", "2025-06-10"), ("MSTR", "BTC", "2025-01-02"), ("COIN", "BTC", "2025-01-02"), ("MARA", "BTC", "2025-01-02"), ("RIOT", "BTC", "2025-01-02"))
    with X(6) as p: H = dict(p.map(h1, [s for s, _, _ in PR]))
    D = {s: prep(H[s], C[k], a) for s, k, a in PR}; f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%}" if len(v) else "0번"
    print("== 이더(비트)가 먼저 움직이나: 1시간 변화 상관(같은 시간 / 코인이 1시간 먼저 / 2시간 먼저), 장중만")
    for s, d in D.items(): x, y = d.Le.diff().where(~d["first"]), d.Lb.diff().where(~d["first"]); print("  ", s, round(y.corr(x), 2), round(y.corr(d.Le.diff().shift(1).where(~d["first"])), 3), round(y.corr(d.Le.diff().shift(2)), 3), "배수", round(d.beta.iloc[-1], 2), "| 밤사이 코인→시가 뜀", round(d.en.corr(d.bn), 2), "→ 시가 뒤 첫 1시간", round(d.en.corr(np.log(d.c / d.o).where(d["first"])), 3))
    rng = np.random.default_rng(0)
    for m in "가나다라":
        t = {s: run(d, m) for s, d in D.items()}; b = t["BMNR"]; d = D["BMNR"]; o, c = d.o.values, d.c.values; rnd = np.mean([np.mean([o[min(k + h, len(o) - 1)] / o[k] - 1 - FEE for k, h in zip(rng.integers(150, len(o) - 2, len(b)), np.maximum(b.n.values, 1))]) for _ in range(500)]) if len(b) else np.nan
        A, B = b[b.d < CUT].r, b[b.d >= CUT].r; oth = {s: round(v.r.mean() * 100, 2) for s, v in t.items() if s != "BMNR"}; ok = (len(b) >= 20, bool(A.mean() > 0 and B.mean() > 0), bool(b.r.mean() > rnd), sum(v > 0 for v in oth.values()) >= 4)
        print(f"\n### {m} {'합격' if all(ok) else '불합격'} {ok}\n   비트마인 {f(b.r)} 손절 {(b.why == '손절').sum()} 보유 {b.n.median():.0f}시간(장중) 전액 {np.prod(1 + b.r) - 1:+.0%} | 앞 {f(A)} | 뒤 {f(B)} | 아무 때나 {rnd:+.2%}\n   비슷한 짝 {oth} 횟수 { {s: len(v) for s, v in t.items() if s != 'BMNR'} }")
