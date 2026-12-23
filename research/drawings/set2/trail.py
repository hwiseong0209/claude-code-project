"""길게 잡고 끌어내리면 바로 손절: 산 뒤 지수 고점에서 X% 밀리면 전량 매도(장중). 선 -2% 손절은 그대로. 3분할, 수수료 뺌"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; s = open(f"{SP}/tp/lab5_0.98.py").read(); s = s[:s.index("S = setups()")].replace("w * (q / p - 1)", "w * (q * .999 / (p * 1.001) - 1)"); g = {"__name__": "x"}; exec(s, g)
D, LV, O, H, L, C, P, TQ = g["D"], g["LV"], g["O"], g["Hh"], g["Lw"], g["Cc"], g["P"], g["TQc"]; fd = g["fill_dn"]
def tr(i0, X, arm=0.0):                                        # arm: 산 값보다 지수로 이만큼 오른 뒤부터 추적
    pos, done, pk, px0 = [], set(), 0, []
    for i in range(i0, min(len(D), i0 + 260)):
        lv = LV[i] if not np.isnan(LV[i]) else LV[i-1]
        if np.isnan(lv): break
        S = lv * .98; T = pk * (1 - X) if pos and pk >= np.mean(px0) * (1 + arm) else 0
        if T == 0 or not pos:
            for k, f in enumerate((1.03, 1.015, 1.0)):
                if k not in done and L[i] <= lv * f and len(done) == k: done.add(k); pos.append(fd(i, lv * f)); px0.append(min(O[i], lv * f)); pk = max(pk, C[i])
        S = max(S, T)
        if L[i] <= S and i > i0 or L[i] <= lv * .98: q = fd(i, S); return sum((q * .999 / (p * 1.001) - 1) / 3 for p in pos), i - i0
        pk = max(pk, H[i] if i > i0 else C[i])
    return sum((TQ[i] * .999 / (p * 1.001) - 1) / 3 for p in pos), i - i0
S = g["setups"](); d = D.index[S]; res = {"지금 규칙(급락이면 1~2일, 아니면 보유)": [(g["trade"](i, "혼합-보유")[0], 0) for i in S], "끝까지 보유": [(g["trade"](i, "보유")[0], 0) for i in S], "전고점 익절": [(g["trade"](i, "전고점")[0], 0) for i in S]}
for X in (.03, .05, .07, .10): res[f"고점에서 -{X:.0%}"] = [tr(i, X) for i in S]
for X in (.03, .05): res[f"+5% 오른 뒤부터 고점 -{X:.0%}"] = [tr(i, X, .05) for i in S]
for k, v in res.items():
    v = pd.Series([a for a, _ in v], index=d); o = []
    for nm, a, b in (("2000~", "2000", "2099"), ("2013~", "2013", "2099"), ("86~99", "1986", "1999-12-31")): x = v[(v.index >= a) & (v.index <= b)]; o.append(f"{nm} {len(x)}번 {(x>0).mean():.0%} {x.mean()*100:+.1f} (최고2 {x.sort_values()[:-2].mean()*100:+.1f}, 익 {x[x>0].mean()*100:+.0f} 손 {x[x<=0].mean()*100:+.0f})")
    print(k, "|", " | ".join(o))
j = [i for i in S if "2008-07-01" <= str(D.index[i].date()) <= "2008-07-20"]; print("2008-07 자리", [(D.index[i].date(), [round(tr(i, X)[0]*100, 1) for X in (.03, .05, .07, .10)]) for i in j])
