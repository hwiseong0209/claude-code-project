import sys, json, warnings; warnings.filterwarnings("ignore"); sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot"]
import numpy as np, pandas as pd, final_engine as E, nasdaq_bot as NB
def ld(p, adj=False):
    r = json.load(open(p))["chart"]["result"][0]
    v = r["indicators"]["adjclose"][0]["adjclose"] if adj else r["indicators"]["quote"][0]["close"]
    s = pd.Series(v, pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna(); return s[~s.index.duplicated(keep="last")]
IX = ld("/home/user/quant/data/raw/yahoo/%5EIXIC.json")
a = ld("/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22/data/IRX_long.json"); b = ld("/home/user/quant/data/raw/yahoo/%5EIRX.json")
irx = pd.concat([a[a.index < b.index[0]], b]); irx = irx[~irx.index.duplicated(keep="last")]
print("나스닥 종합", IX.index[0].date(), "~", IX.index[-1].date(), "| IRX", irx.index[0].date())
cfg = NB.PARAMS["bounce"]; P = IX.to_numpy(); bon = E.bounce_signal(P, cfg)
ma = IX.rolling(250).mean(); r = IX.pct_change().fillna(0)
st = np.where(np.diff(np.r_[0, bon.astype(int)]) == 1)[0]
rows = []
for i in st:
    j = i; 
    while j + 1 < len(bon) and bon[j + 1]: j += 1
    d_sig = IX.index[i - 1]                       # 신호(종가 >= 최저x1.10) 난 날, i = 보유 첫날
    lo = IX.iloc[i - cfg["N"]:i].min(); depth = lo / ma.iloc[i - 1] - 1
    seg = r.iloc[i:j + 1]                          # 보유일 수익 (첫날 종가에 사므로 첫날 수익은 제외)
    seg = r.iloc[i + 1:j + 1]
    x3 = float(np.prod(1 + 3 * seg) - 1); x1 = float(np.prod(1 + seg) - 1)
    ir = irx.reindex(IX.index, method="ffill"); di = float(ir.iloc[i - 1] - ir.iloc[i - 1 - 63]) if i > 64 else np.nan
    # 처음 3일(보유 1~3일) 흐름: 3일째 종가가 신호일 종가보다 낮았나 (지금: 12/4 종가 < 12/1 종가?)
    d3 = float(IX.iloc[i + 2] / IX.iloc[i - 1] - 1) if i + 2 < len(IX) else np.nan
    rows.append(dict(신호=d_sig.date(), 보유일=j - i + 1, 바닥이격=round(depth * 100, 1), 금리3m=round(di, 2), 첫3일=round(d3 * 100, 1), 지수=round(x1 * 100, 1), 세배=round(x3 * 100, 1)))
t = pd.DataFrame(rows); print(t.to_string(index=False))
def s(x, nm):
    if len(x) == 0: print(nm, "없음"); return
    print(f"{nm}: {len(x)}번, 이긴 {int((x.세배 > 0).sum())}번({(x.세배 > 0).mean():.0%}), 중간 {x.세배.median():+.1f}%, 최악 {x.세배.min():+.1f}%, 최고 {x.세배.max():+.1f}%")
s(t, "전체 1971~"); s(t[t.신호.astype(str) >= "1999"], "1999~"); s(t[t.신호.astype(str) >= "2024-12"], "최근 2년")
s(t[t.금리3m >= 0.30], "금리 3개월 +0.30%p 이상(지금 +0.46)"); s(t[t.금리3m < 0.30], "금리 그 외")
s(t[(t.바닥이격 > -15)], "바닥이 250선 −15% 이내(지금 −9%)"); s(t[t.첫3일 < 0], "첫 3일 뒤 신호일보다 낮음")
