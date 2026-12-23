import sys, glob, pandas as pd
SP = sys.argv[1]
d = pd.concat([pd.read_pickle(f) for f in sorted(glob.glob(f"{SP}/oos/decomp22_*.pkl"))])
d["k"] = d.idx.str.replace("%5E", "").map({"GSPC": "S&P", "IXIC": "종합", "NDX": "NDX"}) + " " + d.era
base = d[d.cfg == "D+RSI(지금)"].set_index("k")
cols = ["NDX 2000~26", "종합 2000~26", "S&P 2000~26", "S&P 1950~75", "S&P 1976~99", "종합 1972~89", "종합 1990~99", "NDX 1986~99"]
print("기준 D+RSI:", " | ".join(f"{c} {base.loc[c,'cagr']:.1f}/{base.loc[c,'mdd']:.0f}" for c in cols))
print("\n규칙을 뺐을 때 잃는 것 (= 그 규칙의 기여, 연수익 %p / MDD %p; +면 그 규칙이 도움)")
print("규칙".ljust(20) + " | ".join(c for c in cols) + " | 옛시대 평균")
for cfg in d.cfg.unique():
    if cfg == "D+RSI(지금)": continue
    x = d[d.cfg == cfg].set_index("k")
    dc = base.cagr - x.cagr; dm = base.mdd - x.mdd
    old = [c for c in cols if not c.endswith("2000~26")]
    print(cfg.ljust(20) + " | ".join(f"{dc[c]:+5.1f}/{dm[c]:+4.0f}" for c in cols) + f" | {dc[old].mean():+5.1f}/{dm[old].mean():+4.0f}")
