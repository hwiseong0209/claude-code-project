import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.argv = ["x"]
exec(open(f"{sys.path[0] if False else '/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce'}/fake.py").read().split("def st(")[0])
ma = P.rolling(250).mean(); gap = (P / ma - 1)
pk = gap.rolling(250).max().to_numpy()                              # 지난 1년 중 250선 대비 최고 이격
s = pd.Series(sig(v, BASE), idx); grp = (s != s.shift()).cumsum()[s]
print("v20 사건별 '지난 1년 250선 대비 최고 이격':", " ".join(f"{d.index[0].date()}:{pk[idx.get_loc(d.index[0]) - 1]*100:+.0f}%" for _, d in s[s].groupby(grp)))
