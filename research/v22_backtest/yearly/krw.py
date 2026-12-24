"""v22 해별 수익률과 2,000만 원 기준 수익금. 엔진 계산(수수료 0.1%씩), QQQ·TQQQ 실제 + 상장 전 합성. 인자: 시작 금액(만 원)"""
import sys, time, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); A = float(sys.argv[1]) if len(sys.argv) > 1 else 2000.
R = __file__.split("/research/")[0]; sys.path[:0] = [f"{R}/src", f"{R}/bot"]; import final_engine as E, nasdaq_bot as NB
_c = {}
def L(t):
    if t not in _c: _c[t] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=-1420070400&period2={int(time.time())}&interval=1d")
    return _c[t]
E.LOADER = L; m = E.market("NDX"); idx = m["idx"]; P = pd.Series(m["P"], idx); r1, r3 = pd.Series(m["r1"], idx), pd.Series(m["r3"], idx); cash = E.cash_series(idx)
on = (P > P.rolling(250).mean()).shift(1).fillna(False).astype(bool); sw = on.astype(int).diff().abs().fillna(0)
X = pd.DataFrame({"v22": E.run(m, **NB.PARAMS)[0], "단순": (1 + np.where(on, r3, cash) - sw * .001).cumprod(), "보유": (1 + r1).cumprod()}); X = X[(X.index >= "1999-12-31") & (X.index <= "2026-12-23")]
def st(s): y = (s.index[-1] - s.index[0]).days / 365.25; return f"연 {((s.iloc[-1] / s.iloc[0]) ** (1 / y) - 1) * 100:.1f}% 낙폭 {(s / s.cummax() - 1).min() * 100:.1f}%"
print("규칙 확인", {k: NB.PARAMS["ovl"].get(k) for k in ("rate", "vol", "vol_k", "er", "ext_k")}, NB.PARAMS["bear_full"], NB.PARAMS["gate_off"], "| 기간", X.index[0].date(), X.index[-1].date())
for a in ("2000", "2010", "2016-12-30"): print(a, {c: st(X[c][X.index >= a]) for c in X})
Y = X.resample("YE").last().pct_change().dropna(); M = {t.year: (g.v22 / g.v22.cummax() - 1).min() for t, g in X.groupby(pd.Grouper(freq="YE"))}; b = A; print("해  v22%  새로2000이면  | 단순% 보유% | 그해 낙폭 | (2017~ 복리) 번돈 잔고")
for t, y in Y.iterrows():
    s = ""
    if t.year >= 2017: g = b * y.v22; b += g; s = f"{g:+,.0f} {b:,.0f}"
    print(t.year, f"{y.v22:+.0%} {A * y.v22:+,.0f} | {y.단순:+.0%} {A * y.단순:+,.0f} {y.보유:+.0%} {A * y.보유:+,.0f} | {M[t.year]:.0%} | {s}")
Z = X[X.index >= "2016-12-30"]; print("2017~ 마지막 잔고", {c: f"{A * Z[c].iloc[-1] / Z[c].iloc[0]:,.0f}" for c in Z}, "마이너스 해", int((Y.v22 < 0).sum()), "중앙값", f"{Y.v22.median():.0%}")

def won(x): return f"{x:,.0f}만" if x < 10000 else f"{x / 10000:,.1f}억" if x < 1e8 else f"{x / 1e8:,.1f}조"
for a, n in (("2016-12-30", "2017년 시작"), ("1999-12-31", "2000년 시작")):
    Z = X[X.index >= a]; B = (Z / Z.iloc[0] * A).resample("YE").last(); lo = Z / Z.iloc[0] * A; print(f"\n[{n}] 연말 보유 금액  v22 | QQQ 보유 | 단순 250일선")
    for t, y in B.iterrows():
        if t.year >= Z.index[0].year + 1 or a == "1999-12-31" and t.year >= 2000: print(t.year, won(y.v22), "|", won(y.보유), "|", won(y.단순))
    print("중간 최저", {c: (won(lo[c].min()), str(lo[c].idxmin().date())) for c in lo})
