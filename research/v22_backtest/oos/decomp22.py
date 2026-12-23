"""D+RSI(v22)에서 규칙을 하나씩 뺐을 때: 설계 시대(2000~) vs 설계에 안 쓴 옛 시대."""
import sys, warnings, time, pandas as pd; warnings.filterwarnings("ignore")
sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB
tgt = sys.argv[1]
P = dict(NB.PARAMS); O = dict(P["ovl"])
def wo(*ks, **kw): return dict({k: v for k, v in P.items() if k not in ks}, **kw)
V = {"D+RSI(지금)": P,
     "-보호장치 배수": dict(P, ovl=dict(O, ext_k=1.0, vol_k=1.0, vts_k=1.0, rate_k=1.0)),
     "-달력(월말·FOMC·산타)": dict(P, ovl=dict(O, floor=0.0, santa=False)),
     "-효율지수": dict(P, ovl=dict(O, er=9.0)),
     "-급등신호": dict(P, ovl=dict(O, spike=tuple(O["spike"][:4]) + (1.0,))),
     "-하락장 눌림목": dict(P, floor=-1e9),
     "-숏(QID)": dict(P, short=False),
     "-RSI 매수": dict(P, rsi=False),
     "-바닥 반등": wo("bounce"),
     "-8주선 복귀": wo("bm"),
     "-반도체 필터": wo("semi"),
     "뼈대만": dict(wo("bounce", "bm", "semi"), floor=-1e9, short=False, rsi=False, ovl=False)}
eras = {"%5EGSPC": (("1950", "1975"), ("1976", "1999"), ("2000", "2026")), "%5EIXIC": (("1972", "1989"), ("1990", "1999"), ("2000", "2026")), "%5ENDX": (("1986", "1999"), ("2000", "2026"))}[tgt]
_c = {}
def loader(t):
    tt = tgt if t == "%5EIXIC" else t
    if tt not in _c: _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
    return _c[tt]
E.LOADER = loader; m = E.market("IXIC")
rows = []
for nm, p in V.items():
    e = E.run(m, **p)[0]
    for a, b in eras:
        x = e[a:b]; y = (x.index[-1] - x.index[0]).days / 365.25
        rows.append(dict(idx=tgt, cfg=nm, era=f"{a}~{b[-2:]}", cagr=((x.iloc[-1] / x.iloc[0]) ** (1 / y) - 1) * 100, mdd=(x / x.cummax() - 1).min() * 100))
    print(nm, flush=True)
pd.DataFrame(rows).to_pickle(f"{sys.argv[2]}/decomp22_{tgt.strip('%5E')}.pkl")
