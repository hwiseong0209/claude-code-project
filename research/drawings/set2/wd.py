"""주봉 선 vs 일봉 선: 같은 매매 규칙(지지선 롱 3분할, 선 -2% 손절, 급락이면 1~2일 반등 아니면 보유), 수수료 뺌. 일봉은 같은 작도기를 일봉 막대에 적용."""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; mode = sys.argv[2]; sys.path.insert(0, f"{SP}/tp"); import drawer as dr
s = open(f"{SP}/tp/lab5_0.98.py").read(); s = s[:s.index("S = setups()")].replace("w * (q / p - 1)", "w * (q * .999 / (p * 1.001) - 1)"); g = {"__name__": "x"}; exec(s, g); D = g["D"]; n = len(D)
if mode != "주봉":
    dr.DD = float(mode); L = dr.lines(D.rename(columns=str)); g["LV"][:] = [np.nan if r is None else r[0] * i + r[1] for i, r in enumerate(L)]
LV, O, H, Lo, C = g["LV"], g["O"], g["Hh"], g["Lw"], g["Cc"]; S = g["setups"]()
R = pd.DataFrame([(D.index[i],) + g["trade"](i, "혼합-보유")[:3] for i in S], columns=["d0", "pnl", "used", "fast"])
def first(e, i, up=.05, dn=.02):                              # i일 이후(당일은 손절만 확인) +5%가 먼저냐 -2%가 먼저냐
    if Lo[i] <= e * (1 - dn): return 0
    for j in range(i + 1, min(n, i + 130)):
        if Lo[j] <= e * (1 - dn): return 0
        if H[j] >= e * (1 + up): return 1
    return np.nan
T, armed = [], False                                          # 선에 실제로 닿은 날, 선 가격에 샀다고 치고
for i in range(1, n):
    if np.isnan(LV[i]): armed = False; continue
    if C[i-1] >= LV[i-1] * 1.03 if not np.isnan(LV[i-1]) else False: armed = True
    if armed and Lo[i] <= LV[i]: e = min(O[i], LV[i]); T.append((D.index[i], first(e, i))); armed = False
T = pd.DataFrame(T, columns=["d", "ok"]).dropna(); B = pd.Series([first(C[i], i + 1) if i + 1 < n else np.nan for i in range(n)], index=D.index)
for nm, a, b in (("2000~", "2000", "2099"), ("2013~", "2013", "2099"), ("86~99", "1986", "1999-12-31")):
    x = R[(R.d0 >= a) & (R.d0 <= b)]; t = T[(T.d >= a) & (T.d <= b)]; w, l = x[x.pnl > 0].pnl, x[x.pnl <= 0].pnl; y = x.pnl.sort_values()
    print(f"[{mode} {nm}] 매매 {len(x)}번 승 {(x.pnl>0).mean():.0%} 평균 {x.pnl.mean()*100:+.1f} 최고2제외 {y[:-2].mean()*100:+.1f} (익 {w.mean()*100:+.1f} 손 {l.mean()*100:+.1f}) 중앙 {x.pnl.median()*100:+.1f} | 선 닿음 {len(t)}번 -2%보다 +5% 먼저 {t.ok.mean():.0%} (아무 날 {B[a:b].mean():.0%}) | 선 있는 날 {np.mean(~np.isnan(LV[(D.index>=a)&(D.index<=b)])):.0%}")
