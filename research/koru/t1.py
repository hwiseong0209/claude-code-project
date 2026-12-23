import sys, numpy as np, pandas as pd; SP = sys.argv[1]; Y = pd.read_pickle(f"{SP}/koru/y.pkl"); K, S, H = (pd.read_pickle(f"{SP}/koru/{s}.pkl") for s in ("KORUUSDT", "SAMSUNGUSDT", "SKHYNIXUSDT"))
days = sorted(set(Y["005930.KS", "60m"].index.date) & set(K.index.date)); FEE = .002; rs = []
def at(d, x, hm, c="o"):
    t = pd.Timestamp(f"{x} {hm}", tz="Asia/Seoul"); return d[c].get(t, np.nan)
def ex(x, t0, tp, sl, end):
    w = K[pd.Timestamp(f"{x} {t0}", tz="Asia/Seoul"):pd.Timestamp(f"{x} {end}", tz="Asia/Seoul")]
    if len(w) < 5: return np.nan
    P = w.o.iloc[0]
    for o, h, l, c in w[["o", "h", "l", "c"]].values:
        if l <= P * (1 - sl): return min(o, P * (1 - sl)) / P - 1 - FEE
        if h >= P * (1 + tp): return max(o, P * (1 + tp)) / P - 1 - FEE
    return w.c.iloc[-1] / P - 1 - FEE
for x in days:
    r = dict(d=x)
    for m in (5, 10, 15):
        a = f"09:{m:02d}"; r[f"s{m}"] = (at(S, x, a) / at(S, x, "09:00") + at(H, x, a) / at(H, x, "09:00")) / 2 - 1; r[f"k{m}"] = at(K, x, a) / at(K, x, "09:00") - 1; r[f"pre{m}"] = at(K, x, "09:00") / at(K, x, "08:30") - 1
        for e in ("09:30", "10:00", "15:20"): r[f"f{m}_{e}"] = at(K, x, e) / at(K, x, a) - 1
        for tp in (.02, .03):
            for sl in (.015, .02):
                for e in ("09:30", "10:00", "15:20"): r[f"x{m}_{tp}_{sl}_{e}"] = ex(x, a, tp, sl, e)
    rs.append(r)
R = pd.DataFrame(rs).set_index("d"); R.to_pickle(f"{SP}/koru/R1.pkl"); print("날", len(R), R.index[0], R.index[-1])
def g(v): v = v.dropna(); return f"{len(v):3d}번 승 {(v>0).mean():.0%} 평균 {v.mean():+.2%} 손익비 {v[v>0].mean()/max(-v[v<=0].mean(),1e-9):.2f}"
for m in (5, 10, 15):
    print(f"\n== 9:{m:02d} 삼전닉스 vs 코루 같은 구간 상관 {R[f's{m}'].corr(R[f'k{m}']):.2f} | 이후 상관 9:30까지 {R[f's{m}'].corr(R[f'f{m}_09:30']):+.2f} 10:00 {R[f's{m}'].corr(R[f'f{m}_10:00']):+.2f} 장마감 {R[f's{m}'].corr(R[f'f{m}_15:20']):+.2f}")
    for th in (-9, .005, .01, .02):
        q = R[R[f"s{m}"] >= th]; print(f"  {'아무 날' if th < 0 else f'+{th:.1%} 이상'} {len(q)}일 코루 이미 {q[f'k{m}'].mean():+.2%} | 그 뒤 9:30 {q[f'f{m}_09:30'].mean():+.2%}({(q[f'f{m}_09:30']>0).mean():.0%}) 10시 {q[f'f{m}_10:00'].mean():+.2%}({(q[f'f{m}_10:00']>0).mean():.0%}) 장끝 {q[f'f{m}_15:20'].mean():+.2%}({(q[f'f{m}_15:20']>0).mean():.0%})")
        for e in ("09:30", "10:00", "15:20"): print("      ", e, "익2손1.5", g(q[f"x{m}_0.02_0.015_{e}"]), "| 익2손2", g(q[f"x{m}_0.02_0.02_{e}"]), "| 익3손2", g(q[f"x{m}_0.03_0.02_{e}"]))
q = R[R.s5 >= .005]; print("\n월별(9:05 +0.5%, 익2손2, 10시)", {str(k): (len(v), f"{v.mean():+.2%}") for k, v in q["x5_0.02_0.02_10:00"].dropna().groupby([str(i)[:7] for i in q.index[q["x5_0.02_0.02_10:00"].notna()]])}); print(R.tail(12)[["s5", "k5", "f5_09:30", "f5_10:00", "x5_0.02_0.02_10:00"]].mul(100).round(2).to_string())
