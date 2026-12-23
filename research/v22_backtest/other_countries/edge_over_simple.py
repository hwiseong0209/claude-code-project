"""v22 - 단순 250일선 3배, v22 - 보유: 만들 때 본 시장(나스닥 2000~) vs 안 본 시장. run.py(나라)와 같은 엔진."""
import sys, time, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); SP = sys.argv[1]
sys.path[:0] = [f"{SP}/cn/eng", "/home/user/claude-code-project/bot"]; import final_engine as E, nasdaq_bot as NB
def cg(s): y = (s.index[-1] - s.index[0]).days / 365.25; return ((s.iloc[-1] / s.iloc[0]) ** (1 / y) - 1) * 100
def dd(s): return (s / s.cummax() - 1).min() * 100
def mk(tgt):
    _c = {}
    def L(t):
        tt = tgt if t == "%5EIXIC" else t
        if tt not in _c: _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
        return _c[tt]
    E.LOADER = L; m = E.market("IXIC"); idx = m["idx"]; cash = E.cash_series(idx); P = pd.Series(m["P"], idx); r1, r3 = pd.Series(m["r1"], idx), pd.Series(m["r3"], idx)
    on = (P > P.rolling(250).mean()).shift(1).fillna(False).astype(bool); sw = on.astype(int).diff().abs().fillna(0)
    X = pd.DataFrame({"v22": E.run(m, **NB.PARAMS)[0], "단순": pd.Series((1 + np.where(on, r3, cash) - sw * .001).cumprod(), idx), "보유": (1 + r1).cumprod()}); return X[X.index >= idx[250]]
O = []
def add(g, n, x): O.append(dict(묶음=g, 시장=n, v22=cg(x.v22), 단순=cg(x.단순), 보유=cg(x.보유), 낙폭v22=dd(x.v22), 낙폭단순=dd(x.단순)))
N = mk("%5EIXIC"); Q = mk("%5ENDX"); S = mk("%5EGSPC")
add("본 것", "나스닥100 2000~", Q["2000":]); add("본 것", "나스닥종합 2000~", N["2000":])
for n, x in (("나스닥종합 72~89", N[:"1989"]), ("나스닥종합 90~99", N["1990":"1999"]), ("나스닥100 86~99", Q[:"1999"])): add("안 본 나스닥", n, x)
for n, x in (("S&P 50~75", S["1950":"1975"]), ("S&P 76~99", S["1976":"1999"]), ("S&P 2000~", S["2000":])): add("S&P", n, x)
for n in "상해종합 심천성분 CSI300ETF 항셍 FXI_YINN 닛케이 독일DAX".split(): add("다른 나라", n, pd.read_pickle(f"{SP}/cn/{n}.pkl"))
D = pd.DataFrame(O); D["v22-단순"] = D.v22 - D.단순; D["v22-보유"] = D.v22 - D.보유; print(D.round(1).to_string(index=False)); print(D.groupby("묶음", sort=False)[["v22", "단순", "보유", "v22-단순", "v22-보유"]].mean().round(1).to_string()); U = D[D.묶음 != "본 것"]; print("안 본 것 전체", len(U), "단순보다 나음", (U["v22-단순"] > 0).sum(), "보유보다 나음", (U["v22-보유"] > 0).sum(), "평균 차이", U[["v22-단순", "v22-보유"]].mean().round(1).to_dict())
