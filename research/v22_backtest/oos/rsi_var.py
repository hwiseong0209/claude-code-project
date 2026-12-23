"""v21에서 하락장 부품을 하나씩 뺐을 때, 설계에 안 쓴 시대 성적."""
import sys, warnings, time, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB
B = dict(NB.PARAMS)
V = {"v21": B, "RSI 상승장만": dict(B, rsi_bull_only=True), "RSI 한번에100% 끔": dict(B, bear_full=False), "RSI 제한 복원": dict(B, gate_off=False),
     "RSI v13식": dict(B, bear_full=False, gate_off=False), "RSI≤25": dict(B, rsi_thr=25.0), "RSI≤20": dict(B, rsi_thr=20.0), "RSI 손절 20%": dict(B, rsi_stop=0.2),
     "RSI 손절 15%": dict(B, rsi_stop=0.15), "RSI 비중 50%": dict(B, alloc=0.5), "RSI 끔": dict(B, rsi=False)}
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
