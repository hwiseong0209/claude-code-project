"""현대에도 있었던 '천천히 빠지는 하락장'(나스닥 2000~02)과 패권국 버블 붕괴(일본 1990~)에서 v21 vs 뼈대."""
import sys, warnings, time, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB
def run(tgt):
    _c = {}
    def loader(t):
        tt = tgt if t == "%5EIXIC" else t
        if tt not in _c: _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
        return _c[tt]
    E.LOADER = loader; m = E.market("IXIC"); idx = m["idx"]; P = pd.Series(m["P"], idx)
    r1, r3 = pd.Series(m["r1"], idx), pd.Series(m["r3"], idx); cash = E.cash_series(idx)
    on = (P > P.rolling(250).mean()).shift(1).fillna(False).astype(bool); sw = on.astype(int).diff().abs().fillna(0)
    R = {"1배 보유": (1 + r1).cumprod(), "뼈대 250선": pd.Series((1 + np.where(on, r3, cash) - sw * 0.001).cumprod(), idx),
         "v21": E.run(m, **NB.PARAMS)[0], "v21 RSI 끔": E.run(m, **dict(NB.PARAMS, rsi=False))[0]}
    return idx, R
def seg(e, a, b):
    x = e[a:b]; return f"{(x.iloc[-1] / x.iloc[0] - 1) * 100:+6.0f}% (MDD {(x / x.cummax() - 1).min() * 100:4.0f})"
idx, R = run("%5ENDX")
print("[나스닥100]  구간 누적 수익")
for a, b, lab in (("2000-03-10", "2002-10-09", "닷컴 붕괴 00.3~02.10"), ("2000-03-10", "2006-12-31", "닷컴 붕괴~06"), ("2007-10-31", "2009-03-09", "금융위기"), ("2021-11-19", "2022-12-28", "2022 긴축")):
    print(f"  {lab:16s} " + " | ".join(f"{nm} {seg(e, a, b)}" for nm, e in R.items()), flush=True)
idx, R = run("%5EN225")
print(f"\n[일본 닛케이225] 데이터 {idx[0].date()}~  (3배는 합성, 금리는 미국 단기금리로 근사)")
def cg(e, a, b):
    x = e[a:b]; y = (x.index[-1] - x.index[0]).days / 365.25; return f"{((x.iloc[-1] / x.iloc[0]) ** (1 / y) - 1) * 100:+5.1f}%/{(x / x.cummax() - 1).min() * 100:4.0f}"
for a, b, lab in (("1966", "1989-12-29", "상승기 66~89"), ("1989-12-29", "2012-12-31", "버블 붕괴 90~2012"), ("2013", "2026", "13~26")):
    print(f"  {lab:16s} 연/MDD " + " | ".join(f"{nm} {cg(e, a, b)}" for nm, e in R.items()), flush=True)
