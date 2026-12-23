"""설계에 안 쓴 시대에서: 1배 보유 / 3배 보유 / 뼈대(250선 위 3배·아래 현금) / v21 / D."""
import sys, warnings, time, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB
OD = dict(NB.PARAMS["ovl"], rate=0.9, vol=1.7, vol_k=0.675, er=0.39, ext_k=0.6); sp = list(OD["spike"]); sp[4] = 0.4; OD["spike"] = tuple(sp)
def st(e, a, b):
    x = e[a:b]; y = (x.index[-1] - x.index[0]).days / 365.25
    return f"{((x.iloc[-1] / x.iloc[0]) ** (1 / y) - 1) * 100:+5.1f}/{(x / x.cummax() - 1).min() * 100:5.0f}"
for tgt, eras in (("%5EGSPC", (("1950", "1975"), ("1976", "1999"), ("2000", "2026"))), ("%5EIXIC", (("1972", "1989"), ("1990", "1999"), ("2000", "2026"))), ("%5ENDX", (("1986", "1999"), ("2000", "2026")))):
    _c = {}
    def loader(t, tgt=tgt, _c=_c):
        tt = tgt if t == "%5EIXIC" else t
        if tt not in _c: _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
        return _c[tt]
    E.LOADER = loader; m = E.market("IXIC"); idx = m["idx"]; P = pd.Series(m["P"], idx)
    r1, r3 = pd.Series(m["r1"], idx), pd.Series(m["r3"], idx); cash = E.cash_series(idx)
    ma = P.rolling(250).mean(); on = (P > ma).shift(1).fillna(False).astype(bool)
    sw = on.astype(int).diff().abs().fillna(0)
    sk = (1 + np.where(on, r3, cash) - sw * 0.001).cumprod()
    R = {"1배 보유": (1 + r1).cumprod(), "3배 보유": (1 + r3).cumprod(), "뼈대 250선": pd.Series(sk, idx),
         "v21": E.run(m, **NB.PARAMS)[0], "D": E.run(m, **dict(NB.PARAMS, ovl=OD))[0]}
    print(f"\n[{tgt}] 연수익/MDD  " + "  ".join(f"{a}~{b[-2:]:>2s}" + " " * 6 for a, b in eras), flush=True)
    for nm, e in R.items():
        e = pd.Series(e, idx) if not isinstance(e, pd.Series) else e
        print(f"  {nm:8s} " + "  ".join(st(e, a, b) for a, b in eras), flush=True)
