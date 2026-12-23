"""v21에서 하락장 부품을 하나씩 뺐을 때, 설계에 안 쓴 시대 성적."""
import sys, warnings, time, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB
B = dict(NB.PARAMS)
V = {"v21": B,
     "−하락장 눌림목 매수": dict(B, floor=-1e9),
     "−눌림목·숏": dict(B, floor=-1e9, short=False),
     "−눌림목·숏·RSI": dict(B, floor=-1e9, short=False, rsi=False),
     "−하락장 전부(반등 포함)": dict({k: v for k, v in B.items() if k != "bounce"}, floor=-1e9, short=False, rsi=False),
     "−하락장 전부·8주선": dict({k: v for k, v in B.items() if k not in ("bounce", "bm")}, floor=-1e9, short=False, rsi=False)}
def st(e, a, b):
    x = e[a:b]; y = (x.index[-1] - x.index[0]).days / 365.25
    return f"{((x.iloc[-1] / x.iloc[0]) ** (1 / y) - 1) * 100:+5.1f}/{(x / x.cummax() - 1).min() * 100:4.0f}"
for tgt, eras in (("%5EGSPC", (("1950", "1975"), ("1976", "1999"), ("2000", "2026"))), ("%5EIXIC", (("1972", "1989"), ("1990", "1999"), ("2000", "2026"))), ("%5ENDX", (("1986", "1999"), ("2000", "2026")))):
    _c = {}
    def loader(t, tgt=tgt, _c=_c):
        tt = tgt if t == "%5EIXIC" else t
        if tt not in _c: _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
        return _c[tt]
    E.LOADER = loader; m = E.market("IXIC")
    print(f"\n[{tgt}] 연수익/MDD  " + "  ".join(f"{a}~{b[-2:]:>2s}     " for a, b in eras), flush=True)
    for nm, p in V.items():
        e = E.run(m, **p)[0]; print(f"  {nm:22s} " + "  ".join(st(e, a, b) for a, b in eras), flush=True)
