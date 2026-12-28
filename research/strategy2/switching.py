"""12/28 사용자가 준 영상(천호, 12/18 엔키화이트햇 → 다비오 스위칭)의 주장 두 가지 시험. 기준은 결과 보기 전.
T1 "앞 신규주가 잘 가면 다음 신규주도 잘 간다": 국내 신규 상장(스팩 뺌, 가격제한폭이 바뀐 2023-06-26부터). 앞 신규주가 첫날 종가 → 새 신규주 상장 전날 종가로 +20% 이상 = '잘 감'. 새 신규주를 첫날 시가에 사서 종가에 팖(비용 0.23%). 합격 = 잘 감 묶음 평균이 플러스이고 나머지보다 높으며 차이 t 2 이상, 해마다 같은 방향.
T2 "반도체가 밀리면 돈이 다른 강한 곳으로 간다"(미국): SOXX가 전일 종가 → 10:30에 -1.5% 이하인 날, 반도체 아닌 종목 중 그때까지 제일 강한 3개를 10:30에 사서 16:00에 팖(비용 0.2%). 합격 = 평균 플러스, t 2 이상, 해마다 플러스.
T3 "먼저 간 1등이 꺾이면 다음 후보로 옮겨간다"(미국): T2 날 중 1등이 10:30 → 11:30에 -1% 이하로 꺾이면 11:30에 2·3등을 사서 16:00에 팖. 합격 기준은 T2와 같고 안 꺾인 날보다 나아야 함.
결과: 셋 다 불합격. T1 잘 감 24번 +2.76%(중간 -0.32%), 나머지 152번 -5.56%, 차이 t 1.5, 2026년은 반대. 신규주 전체 176번 -4.43%, 승 30%. T2 144번 -0.26%(t -2.2), 세 해 모두 마이너스. T3 21번 -0.62%, 안 꺾인 날 -0.38%보다 나쁨."""
import sys, os, glob, json, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor; SP = sys.argv[1]; K = f"{SP}/kr"
t_ = lambda x: x.mean() / x.std(ddof=1) * len(x) ** .5 if len(x) > 2 else float("nan"); f = lambda x: f"{len(x)}번 평균 {x.mean():+.2%} 중간 {x.median():+.2%} 승 {(x > 0).mean():.0%} t {t_(x):.1f}"
def kr():
    N = json.load(open(f"{K}/names.json")); A = {}; [A.update(pd.read_pickle(p)) for p in glob.glob(f"{K}/d[0-9].pkl")]; bad = ("Special Purpose", "Acquisition", "스팩", "기업인수", "SPAC", "Spac", "REIT", "리츠"); L = sorted((d.index[0], c) for c, (m, d) in A.items() if d.index[0] >= pd.Timestamp("2023-06-26") and len(d) >= 2 and not any(b in N.get(c, "") for b in bad)); R = []
    for i, (d0, c) in enumerate(L):
        q = [x for x in L[:i] if x[0] < d0]
        if not q: continue
        e = A[q[-1][1]][1]; e = e[e.index < d0]; x = A[c][1]; prev = [A[k][1] for t, k in q if (d0 - t).days <= 30]
        if len(e) >= 2: R.append((d0, N.get(c, c), N.get(q[-1][1], ""), e.c.iloc[-1] / e.c.iloc[0] - 1, x.c.iloc[0] / x.o.iloc[0] - 1.0023, x.h.iloc[0] / x.o.iloc[0] - 1, x.c.iloc[1] / x.c.iloc[0] - 1.0023, x.c.iloc[min(5, len(x) - 1)] / x.c.iloc[0] - 1.0023))
    R = pd.DataFrame(R, columns="d n prev p oc oh c1 c5".split()); g = R.p >= .2; print("## T1 신규 상장", len(R), "앞 신규주가 +20% 넘게 간 경우", int(g.sum())); print("  잘 감: 첫날 시가→종가", f(R.oc[g])); print("  나머지:              ", f(R.oc[~g])); a, b = R.oc[g], R.oc[~g]; print("  차이 t", f"{(a.mean() - b.mean()) / (a.var(ddof=1) / len(a) + b.var(ddof=1) / len(b)) ** .5:.1f}", "| 해마다 차이", {int(y): f"{z.oc[z.p >= .2].mean() - z.oc[z.p < .2].mean():+.1%} ({(z.p >= .2).sum()}번)" for y, z in R.groupby(R.d.dt.year)})
    print("  앞 신규주 성적과 상관(순위)", round(R.p.rank().corr(R.oc.rank()), 3)); print("  이웃 +0/10/30/50%:", [f"{k:.0%}: {R.oc[R.p >= k].mean():+.1%} ({(R.p >= k).sum()}번)" for k in (0, .1, .3, .5)]); print("  신규주 전체: 첫날 시가→종가", f(R.oc)); print("  시가→고가 중간", f"{R.oh.median():+.1%}", "| 첫날 종가→다음 날", f(R.c1)); print("  첫날 종가→5일 뒤", f(R.c5))
def us():
    D = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); sys.argv = ["x", SP]; NS = "AAPL MSFT META AMZN GOOGL PLTR NFLX COIN MSTR ORCL CRM ADBE UBER BA JPM XOM LLY TSLA".split()
    def dl(s):
        r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{s}?range=730d&interval=60m", headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; return s, pd.DataFrame({"o": q["open"], "c": q["close"]}, index=pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York")).dropna()
    with ThreadPoolExecutor(4) as e: D.update(dict(e.map(dl, "CRWD PANW ZS FTNT NET".split()))); 
    NS += "CRWD PANW ZS FTNT NET".split()
    def day(d): c = d.c[(d.index.strftime("%H:%M") >= "09:30") & (d.index.strftime("%H:%M") < "16:00")]; g = c.groupby([c.index.date, c.index.strftime("%H:%M")]).last().unstack(); return pd.DataFrame({"a": g.get("09:30"), "b": g.get("10:30"), "z": g.ffill(axis=1).iloc[:, -1]}, index=g.index)
    P = {s: day(D[s]) for s in NS + ["SOXX"]}; s = P["SOXX"]; m = s.a / s.z.shift() - 1; E = pd.DataFrame({k: P[k].a / P[k].z.shift() - 1 for k in NS}).reindex(s.index); F = pd.DataFrame({k: P[k].z / P[k].a - 1 for k in NS}).reindex(s.index); H = pd.DataFrame({k: P[k].b / P[k].a - 1 for k in NS}).reindex(s.index); W = pd.DataFrame({k: P[k].z / P[k].b - 1 for k in NS}).reindex(s.index); R = []
    for d in s.index[1:]:
        e = E.loc[d].dropna()
        if len(e) < 15 or not np.isfinite(m[d]): continue
        o = e.sort_values(ascending=False).index; R.append((d, m[d], F.loc[d, o[:3]].mean() - .002, F.loc[d].mean() - .002, H.loc[d, o[0]], W.loc[d, o[1:3]].mean() - .002, s.z[d] / s.a[d] - 1))
    R = pd.DataFrame(R, columns="d m top all crack sw sx".split()); R["y"] = [x.year for x in R.d]; k = R.m <= -.015; yr = lambda x, c: {int(y): f"{z[c].mean():+.2%}({len(z)})" for y, z in x.groupby("y")}
    print("\n## T2 미국", R.d.iloc[0], "~", R.d.iloc[-1], "반도체 밀린 날", int(k.sum()), "/", len(R)); print("  밀린 날 강한 3개 10:30→마감", f(R.top[k]), yr(R[k], "top")); print("  밀린 날 반도체 아닌 종목 전체", f(R["all"][k])); print("  안 밀린 날 강한 3개       ", f(R.top[~k])); print("  밀린 날 SOXX 자체 10:30→마감", f(R.sx[k])); print("  이웃 -1/-2/-3%", [f"{x:.0%}: {R.top[R.m <= x].mean():+.2%} ({(R.m <= x).sum()}번)" for x in (-.01, -.02, -.03)])
    q = k & (R.crack <= -.01); print("## T3 1등이 꺾인 날 2·3등으로 11:30→마감", f(R.sw[q]), yr(R[q], "sw")); print("  안 꺾인 날", f(R.sw[k & ~q])); print("  반도체 상관없이 꺾인 날 전체", f(R.sw[R.crack <= -.01]))
if __name__ == "__main__": kr(); us()
