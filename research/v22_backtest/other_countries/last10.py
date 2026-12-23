"""최근 10년(2016-12-23~) v22 vs 보유: 나라별. run.py가 만든 pkl을 읽는다."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; A = pd.Timestamp("2016-12-22")
def st(s): y = (s.index[-1] - s.index[0]).days / 365.25; return f"{((s.iloc[-1] / s.iloc[0]) ** (1 / y) - 1) * 100:+.1f}%/{(s / s.cummax() - 1).min() * 100:.0f}% 1000만→{1000 * s.iloc[-1] / s.iloc[0]:,.0f}만"
def ep(sd, e):
    O = []; i = 0; n = len(sd)
    while i < n:
        if sd[i] == 0: i += 1; continue
        j = i
        while j + 1 < n and sd[j + 1] == sd[i]: j += 1
        x = min(j + 1, n - 1); O.append(e[x] / e[i] - 1); i = j + 1
    return np.array(O)
def tr(r): g, l = r[r > 0].mean(), -r[r <= 0].mean(); return f"{len(r)}번 승 {(r > 0).mean():.0%} 손익비 {g / l:.2f} 본전 {1 / (1 + g / l):.0%} 평균 {r.mean():+.1%}"
for n in "상해종합 심천성분 CSI300ETF 항셍 FXI_YINN 닛케이 독일DAX 나스닥종합".split():
    x = pd.read_pickle(f"{SP}/cn/{n}.pkl"); x = x[x.index >= A]; y = x.v22.resample("YE").last().pct_change(); y.iloc[0] = np.nan; y = y.dropna()
    print(f"{n:9s} {x.index[0].date()}~{x.index[-1].date()} v22 {st(x.v22)} | 단순 {st(x.단순)} | 보유 {st(x.보유)} | {tr(ep(np.sign(x.pos.values), x.v22.values))} | 마이너스 해 {(y < 0).sum()}/{len(y)}")
    if n in ("상해종합", "나스닥종합"): print("    ", {t.year: f"{v:+.0%}" for t, v in y.items()})
V = pd.read_pickle(f"{SP}/v22/exec2000_D_RSI.pkl")["eq"]; print("실전 방식 v22(QQQ·TQQQ)", st(V[V.index >= A]), V.index[-1].date())
