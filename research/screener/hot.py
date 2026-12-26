"""속슬만큼 돈이 몰리는 레버리지 상품 찾기. 20일 평균 거래대금(종가×거래량)을 속슬과 비교. 목록 = 아는 레버리지 ETF + 야후 거래량 상위 ETF 자동(이름에 2X/3X/Ultra/Bull/Bear 등)."""
import sys, re, json, time, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor as X; SP = sys.argv[1]; H = {"User-Agent": "Mozilla/5.0"}
KNOWN = "SOXL SOXS TQQQ SQQQ UPRO SPXU SPXL SPXS TNA TZA FAS FAZ LABU LABD TECL TECS YINN YANG FNGU FNGD KORU BULZ BERZ NAIL DFEN CURE DRN DPST WEBL WEBS UDOW SDOW URTY SRTY TMF TMV EDC EDZ BRZU MIDU UTSL RETL HIBL HIBS GUSH DRIP ERX ERY NUGT DUST JNUG JDST BOIL KOLD UCO SCO UVXY SVXY UVIX SVIX AGQ ZSL UGL GLL QLD QID SSO SDS USD SSG ROM NVDL NVDX NVDU NVDQ NVD TSLL TSLT TSLR TSLQ TSLZ TSLS MSTU MSTX MSTZ CONL AMDL AMUU PLTU PLTR2 METU AAPU GGLL AMZU MSFU SMCX SMCL AVL AVGX MUU ARMG COIN2 BITX BITU ETHU ETHT SOLT IONX RGTX QBTX HOOX RKLX OKLL CRWU ORCX TSMX TSMU ASMU BABX INTW LINT SNXX SNDU".split()
PAT = re.compile(r"\b[23](\.0)?x\b|ultra|leverag|daily .*(bull|bear)|bull .*[23]x|bear .*[23]x", re.I)
def get(u):
    for k in range(3):
        try: return json.load(U.urlopen(U.Request(u, headers=H), timeout=20))
        except Exception as e: err = e; time.sleep(1 + k)
    raise err
def auto():
    S = {}
    for s in ("most_actives_etfs", "day_gainers_etfs", "day_losers_etfs", "top_etfs_us", "top_performing_etfs", "most_traded_etfs"):
        try: q = get(f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={s}&count=250")["finance"]["result"][0]["quotes"]; S.update({x["symbol"]: x.get("longName") or x.get("shortName") or "" for x in q}); print("목록", s, len(q))
        except Exception as e: print("목록", s, "없음", repr(e)[:50])
    return S
def day(s, rng="6y"):
    try: j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&range={rng}")["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({"c": q["close"], "v": q["volume"]}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna(); return s, d[~d.index.duplicated(keep="last")], j["meta"].get("longName", "")
    except Exception: return s, None, ""
if __name__ == "__main__":
    A = auto(); lev = {s: n for s, n in A.items() if PAT.search(n)}; new = [s for s in lev if s not in KNOWN]; print("자동으로 찾은 레버리지", len(lev), "아는 목록에 없던 것", new[:40]); L = list(dict.fromkeys(KNOWN + new))
    with X(10) as p: R = [x for x in p.map(day, L) if x[1] is not None and len(x[1]) > 25]
    N = {s: n for s, _, n in R}; V = pd.DataFrame({s: (d.c * d.v) for s, d, _ in R}); C = pd.DataFrame({s: d.c for s, d, _ in R}); pd.to_pickle((V, C, N), f"{SP}/hot/v.pkl"); W = V.rolling(20, min_periods=10).mean(); m = C.pct_change(fill_method=None).abs().rolling(20, min_periods=10).mean(); z = W.iloc[-1].sort_values(ascending=False); print("기준일", W.index[-1].date(), "종목", len(z))
    for s in z.index[:22]: print(f"  {s:5s} {z[s] / 1e9:6.2f}십억$ 속슬의 {z[s] / z.SOXL:5.0%} 하루 움직임 {m[s].iloc[-1]:.1%} 어제 {V[s].iloc[-2] / 1e9:.2f} | {N[s][:48]}")
    Q = W.div(W.SOXL, axis=0); print("5년 동안 속슬을 넘었던 것(20일 평균)")
    for s in Q.columns:
        if s == "SOXL": continue
        for t in (1.0, .5):
            on = Q[s]["2021-12-24":] >= t; st = on[on & ~on.shift(1, fill_value=False)]
            if len(st) and (t == 1 or Q[s]["2024-12-24":].max() >= .5 and Q[s]["2021-12-24":].max() < 1): print(f"  {s:5s} {t:.0%} 넘은 날 {int(on.sum())}일, 시작 {[str(d.date()) for d in st.index[:3]]} 마지막 {on[on].index[-1].date()}")
