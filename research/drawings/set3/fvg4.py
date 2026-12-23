import sys, numpy as np, pandas as pd
SP = sys.argv[1]; src = open(f"{SP}/set3/fvg3.py").read(); src = src[:src.index("for k in (")]; exec(src)
s2 = src.replace('np.mean([res[1] * .999 / (p * 1.001) - 1 for p in pp]) if pp', 'sum(res[1] * .999 / (p * 1.001) - 1 for p in pp) / len(lv) if pp')
one = s2.replace("lv = [top, (top + bot) / 2, bot]", "lv = [top]")
G = {}
for nm, code in (("3분할, 전체 돈 기준", s2), ("꼭대기에서 한 번에", one)):
    g = {"__name__": "x"}; exec(code, g); T = {k: g["go"](g["X"][k], .005) for k in ("IXIC", "RUT", "SOX", "N225", "KS11", "GDAXI", "HSI")}
    for lab, ks in (("나스닥", ["IXIC"]), ("다른 6개", ["RUT", "SOX", "N225", "KS11", "GDAXI", "HSI"])):
        for per, a, b in (("2000~", "2000", "2099"), ("2000~12", "2000", "2012-12-31"), ("2013~", "2013", "2099")):
            x = pd.concat([T[k] for k in ks]); x = x[(x.d >= a) & (x.d <= b)]; print(nm, lab, per, f"{len(x)}번 | 전고점익절 승 {(x['전고점손익']>0).mean():.0%} {x['전고점손익'].mean()*100:+.1f} (아무날 승 {x['아무날승'].mean():.0%} {x['아무날'].mean()*100:+.1f}) | 보유 승 {(x['보유손익']>0).mean():.0%} {x['보유손익'].mean()*100:+.1f} (아무날 {x['보유아무날'].mean()*100:+.1f})")
    print("  지수별 전고점익절-아무날:", {k: round((T[k]['전고점손익'].mean() - T[k]['아무날'].mean()) * 100, 1) for k in T}, "보유-아무날:", {k: round((T[k]['보유손익'].mean() - T[k]['보유아무날'].mean()) * 100, 1) for k in T})
