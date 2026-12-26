"""전략 2에 맞는 종목 고르기(12/26). 성적이 아니라 성격으로만 고른다(결과 보기 전 고정): 최근 20일 하루 거래대금 10억 달러 이상, 최근 60일 하루 평균 움직임 4% 이상, 최근 250일 속슬과 상관 0.5 아래, 1년 이상 거래. 후보: 야후 거래 많은 종목 + 레버리지 상품. 그다음 전략 1을 그대로 돌려 '묶음 전체' 평균만 본다(제일 좋은 것 고르지 않음)."""
import sys; sys.path[:0] = ["/home/user/claude-code-project/research/strategy2", "/home/user/claude-code-project/research/rsi/validate"]; from trend6 import *; from early_tp import g3, P, dl
H = {"User-Agent": "Mozilla/5.0"}; get = lambda u: json.load(U.urlopen(U.Request(u, headers=H), timeout=15)); N = {}
for k in ("most_actives", "day_gainers", "day_losers", "growth_technology_stocks", "most_shorted_stocks"):
    try:
        for q in get(f"https://query1.finance.yahoo.com/v1/finance/screener/predefined/saved?scrIds={k}&count=250")["finance"]["result"][0]["quotes"]: N[q["symbol"]] = q.get("shortName") or ""
    except Exception as e: print("목록 실패", k, str(e)[:60])
for s in "TSLL NVDL TQQQ SQQQ SOXS SPXL TNA UVXY UVIX SVIX BITX ETHU MSTU MSTX CONL NUGT JNUG GDXU AGQ UCO BOIL KOLD LABU YINN KORU FNGU TECL PLTU NVDX AMDL TSLA PLTR MSTR COIN HOOD CRCL BMNR SBET IREN CIFR MARA RIOT SMCI MU AMD RKLB IONQ RGTI QBTS OKLO SMR APP CVNA NBIS CRWV ASTS SNDK WDC LITE TEM HIMS GME IBIT ETHA GLD SLV".split(): N.setdefault(s, "")
def one(s):
    try:
        j = get(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&range=2y")["chart"]["result"][0]; q = j["indicators"]["quote"][0]; d = pd.DataFrame({"c": q["close"], "v": q["volume"]}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna(); return s, d[~d.index.duplicated(keep="last")], j["meta"].get("longName") or N.get(s)
    except Exception: return s, None, None
with X(16) as p: Z = {s: (d, n) for s, d, n in p.map(one, ["SOXL"] + [s for s in N if s != "SOXL" and "." not in s]) if d is not None and len(d) > 60}
r0 = Z["SOXL"][0].c.pct_change(); T = []
for s, (d, n) in Z.items(): r = d.c.pct_change(); T.append((s, (d.c * d.v)[-20:].mean() / 1e9, r.abs()[-60:].mean(), r[-250:].corr(r0), len(d), (n or "")[:38]))
T = pd.DataFrame(T, columns="s dv mv cor n name".split()).set_index("s"); big = T[(T.dv >= 1) & (T.mv >= .04)]; ok = big[(big.cor < .5) & (big.n >= 250)].sort_values("dv", ascending=False); print("훑은 종목", len(T), "| 거래대금·움직임 통과", len(big), "| 속슬과 따로까지 통과", len(ok)); print(ok.round(3).to_string()); print("거래대금·움직임은 되지만 속슬과 비슷하거나 새 종목:", {s: (round(a, 1), round(c, 2), n) for s, a, c, n in zip(big.index, big.dv, big.cor, big.n) if s not in ok.index})
def go(s):
    try: g = g3(P(dl(s)[1]), 40, None, 999, 30); return s, g
    except Exception as e: return s, None
with X(6) as p: G = {s: g for s, g in p.map(go, list(ok.index[:16])) if g is not None and len(g)}
print("== 전략 1 그대로(2년)"); [print("  ", s, f"{len(g)}번 승 {(g.r > 0).mean():.0%} 평균 {g.r.mean():+.2%} 손절 {(g.why == '손절').sum()}") for s, g in G.items()]
if G: m = np.array([g.r.mean() for g in G.values()]); print("묶음: 종목", len(m), "플러스", int((m > 0).sum()), "종목 평균", f"{m.mean():+.2%}", "거래 전체 평균", f"{pd.concat(G.values()).r.mean():+.2%}")
