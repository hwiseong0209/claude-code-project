import sys, pickle, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore"); sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce")
import strat, final_engine as E
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
V = pickle.load(open(f"{D}/v15eng.pkl", "rb")); m = E.market("NDX"); P = m["P"]; ma = P.rolling(250).mean()
R = dict(eq=V["NDX"]["eq"], P=P, r3=m["r3"], ri=m["ri"], cv=m["cash"], ma=ma)
u, N, g, hold, lag = [float(x) if i < 3 else (int(x) if x.isdigit() else x) for i, x in enumerate(sys.argv[1:6])]
s = strat.signals(P, ma, u, int(N), g, 0, 0, hold, lag)
on = ~np.isnan(s); idx = P.index; rv = R["eq"].pct_change().fillna(0).to_numpy(); r3 = m["r3"].to_numpy()
starts = np.where(on & ~np.r_[False, on[:-1]])[0]; rows = []
for a in starts:
    b = a
    while b + 1 < len(on) and on[b + 1]: b += 1
    rule = np.prod(1 + r3[a + 1:b + 2]) - 1; v15 = np.prod(1 + rv[a + 1:b + 2]) - 1
    lo_i = a - int(N) + 1 + int(np.argmin(P.to_numpy()[a - int(N) + 1:a + 1]))
    rows.append(dict(신호일=idx[a].date(), 바닥이격=round((P.iloc[lo_i] / ma.iloc[lo_i] - 1) * 100, 1), 보유일=b - a + 1, 규칙_TQQQ=round(rule * 100, 1), v15=round(v15 * 100, 1), 차이=round((rule - v15) * 100, 1)))
df = pd.DataFrame(rows); print(df.to_string(index=False)); print(f"{len(df)}번 · 차이>0 {int((df.차이 > 0).sum())}번 · 평균 차이 {df.차이.mean():.1f}%p · 중앙 {df.차이.median():.1f}%p")
