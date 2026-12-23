"""속스 자리 고르기(결과 안 보고): 캔들갭, 오더블럭<=FVG, 매수~끝이 미국 04~20시 하루 안, 빈 5분봉 없음, 다듬은 봉 없음(원본 = 정리본). 미래 정보는 '끝' 위치에만 쓰임"""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; ny = "America/New_York"; LIM = {"5m": 100, "10m": 80, "15m": 60, "30m": 45, "60mx": 30}
y = pd.read_pickle(f"{SP}/day/ext_SOXX.pkl"); X = pd.read_pickle(f"{SP}/day/extX_SOXX.pkl"); r5 = pd.read_parquet("/home/user/quant/data/stock_SOXX_5m.parquet"); r5.index = r5.index.tz_convert(ny); r5 = r5.rename(columns=dict(open="o", high="h", low="l", close="c"))[list("ohlc")]; C5 = X["5m"][list("ohlc")]
j_ = r5.join(C5, rsuffix="c", how="left"); bad = (sum(((j_[k] - j_[k + "c"]).abs() > 1e-6) | j_[k + "c"].isna() for k in "ohlc") > 0); h = r5.index.hour; bad = bad[(h >= 4) & (h < 20)]; print("다듬은 5분봉 비율", f"{bad.mean():.2%}", "2026-04 이후", f"{bad['2026-04':].mean():.2%}")
rows = []
for r in y.itertuples():
    D = X[r.iv]; j, k, sd = int(r.j), int(r.k), int(r.sd); m = pd.Timedelta(minutes=60 if r.iv == "60mx" else int(r.iv[:-1])); ex, why = None, "시간 끝"
    for z in range(j, min(len(D), j + LIM[r.iv])):
        if sd * ((D.l.iloc[z] if sd > 0 else D.h.iloc[z]) - r.z1) <= 0: ex, why = z, "손절"; break
        if z > j and sd * ((D.h.iloc[z] if sd > 0 else D.l.iloc[z]) - r.tp) >= 0: ex, why = z, "익절"; break
    if ex is None: ex = min(len(D), j + LIM[r.iv]) - 1
    a, b = D.index[max(0, k - 3)], D.index[ex] + m; g = pd.date_range(a, b, freq="5min", inclusive="left"); w = r5.loc[a:b - pd.Timedelta("1s")]
    rows.append(dict(ex=ex, why=why, same=D.index[k].date() == D.index[ex].date(), miss=len(g.difference(w.index)) if D.index[k].date() == D.index[ex].date() else 999, trim=int(bad.reindex(w.index).fillna(True).sum())))
y = pd.concat([y, pd.DataFrame(rows, index=y.index)], axis=1); y["real"] = y.n | (y.cover < .95)
q = y[~y.real & (y["size"] <= 1)]; print("캔들갭+크기", len(q), "하루 안", q.same.sum(), "+빈 봉 없음", (q.same & (q.miss == 0)).sum(), "+다듬은 봉 없음", (q.same & (q.miss == 0) & (q.trim == 0)).sum()); q = q[q.same & (q.miss == 0) & (q.trim == 0)].sort_values("d"); K = []
for r in q.itertuples():
    w = {"15m": 0, "10m": 1, "5m": 2, "30m": 3, "60mx": 4}[r.iv]; o = next((z for z in K if z[1] == r.sd and abs(z[2] - r.sig) <= pd.Timedelta("40min") and abs(z[3] - r.d) <= pd.Timedelta("60min")), None)
    if o is None: K.append([r.Index, r.sd, r.sig, r.d, w])
    elif w < o[4]: o[0], o[4] = r.Index, w
q = q.loc[[z[0] for z in K]]; q["ok"] = q.trend & (q.cnt >= 3); q.to_pickle(f"{SP}/day/more.pkl"); print("같은 자리 합친 뒤", len(q), "추세+지지까지", int(q.ok.sum()), "겹침", int(q.strict.sum()))
print(q.assign(sig=q.sig.dt.tz_convert("Asia/Seoul").dt.strftime("%y-%m-%d %H:%M"))[["iv", "sd", "sig", "strict", "trend", "cnt", "gapb", "ok"]].to_string())
