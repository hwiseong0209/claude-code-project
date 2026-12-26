"""비트마인(BMNR)이 전략 2 종목으로 맞나(12/26). 결과 보기 전 기준: (1) 하루 거래대금 10억 달러 이상, 하루 움직임 4% 이상 (2) 속슬과 하루 수익 상관 0.5 아래 (3) 전략을 고르지 않고 그대로 돌려 거래 20번 이상, 한 번 평균 플러스, 비슷한 코인 주식 5개(MSTR COIN SBET MARA RIOT) 중 4개 이상도 플러스. 정식 상장(2025-06) 뒤만."""
import sys; sys.path[:0] = ["/home/user/claude-code-project/research/strategy2", "/home/user/claude-code-project/research/rsi/validate"]; from trend6 import *; from early_tp import g3, P, dl, L, dd as dd1; import urllib.request as U, json
def dv(s): j = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?interval=1d&range=2y", headers={"User-Agent": "Mozilla/5.0"}), timeout=20))["chart"]["result"][0]; q = j["indicators"]["quote"][0]; return s, pd.DataFrame({"c": q["close"], "v": q["volume"]}, index=pd.to_datetime(j["timestamp"], unit="s").normalize()).dropna(), j["meta"].get("longName")
C = ["BMNR", "MSTR", "COIN", "SBET", "MARA", "RIOT"]; A = "2025-07-01"
with X(6) as p: Z = {s: (d, n) for s, d, n in p.map(dv, C + ["BMNU", "SOXL", "ETH-USD", "BTC-USD"])}
R = pd.DataFrame({s: d.c for s, (d, _) in Z.items()}).dropna(subset=["SOXL"]).pct_change(fill_method=None)[A:]
for s in ("BMNR", "BMNU", "SOXL"): d, n = Z[s]; c = d.c[A:]; w = (d.c * d.v)[-20:].mean() / 1e9; print(f"{s} {n} {d.index[0].date()}~{d.index[-1].date()} 종가 {c.iloc[-1]:.2f} 거래대금 20일 {w:.2f}십억$ 하루 움직임 {R[s].abs().tail(60).mean():.1%} | {str(c.index[0])[:7]}부터 {c.iloc[-1] / c.iloc[0] - 1:+.0%} 낙폭 {dd(c):.0%} 고점 {c.max():.1f}({c.idxmax().date()})")
print("BMNR과 상관:", R.corr()["BMNR"].round(2).to_dict()); print("해마다/분기", {str(k): f"{v:+.0%}" for k, v in Z["BMNR"][0].c[A:].resample("QE").last().pct_change().items()})
def hr(s):
    try: return s, P(dl(s)[1])
    except Exception as e: return s, None
with X(4) as p: H = {s: x for s, x in p.map(hr, C + ["BMNU"]) if x is not None}
nz = lambda t: t.tz_localize(None) if getattr(t, "tzinfo", None) else t; f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%} 최악 {v.min():+.0%} 전액 {np.prod(1 + v) - 1:+.0%}" if len(v) else "0번"
print("== 전략 1(2차 열어둠) 그대로, 2025-07~")
for s, x in H.items(): g = g3(x, 40, None, 999, 30); g = g[[nz(t) >= pd.Timestamp(A) for t in g.d]]; print("  ", s, f(g.r), "손절", int((g.why == "손절").sum()), "2차", int(g["add"].sum()), "| 앞 절반", f"{g.r[:len(g) // 2].mean():+.1%}", "뒤 절반", f"{g.r[len(g) // 2:].mean():+.1%}")
print("== 오를 때 타기(일봉), 2025-07~")
with X(6) as p: D = dict(p.map(day, C))
for n in ("20일 신고가 돌파", "MACD 골든크로스", "볼린저 상단 돌파"): print("  ", n, {s: (lambda t: f"{len(t)}번 {t.r.mean():+.1%}")((lambda t: t[t.d >= A])(run(D[s], *sigs(D[s])[n])[0])) for s in C})
