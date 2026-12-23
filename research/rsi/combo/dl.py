import sys; exec(open(sys.argv[1] + "/combo/lacore.py").read()); D = dets("D"); B0 = la(None, "rsi")
def shift(x, mins, need_touch=False):
    f = []
    for q in x.itertuples():
        a = np.searchsorted(ZT, np.datetime64(q.t + pd.Timedelta(minutes=mins))); z = np.searchsorted(ZT, np.datetime64(q.t + pd.Timedelta(minutes=q.m * WAIT[q.m]))); w = np.where(ZL[a:z] <= q.px)[0]; f.append(a + w[0] if len(w) and ZO[a + w[0]] > q.st else -1)
    y = x.assign(f=f); return y[y.f >= 0].sort_values("f").reset_index(drop=True)
print("지금", s(B0))
for m in (0, 5, 15, 30, 60): t = la(shift(D, m), "zone rsi"); print(f"알림 {m}분 뒤 지정가 걸면", s(t), "추매", (t.n == 2).sum())
F = fills(D); k = pd.DatetimeIndex(F.t).tz_localize("America/New_York", ambiguous="NaT", nonexistent="NaT").tz_convert("Asia/Seoul").hour; t = la(F[~((k >= 1) & (k < 8))].reset_index(drop=True), "zone rsi"); print("한국 1~8시 알림은 못 봄", s(t), "추매", (t.n == 2).sum())
g = la(F, "zone rsi"); a = g[g.n == 2]; q = []
for d in B0.d:
    i = b.index.get_loc(d); x = F[(F.t.values >= en[i]) & (F.px < c[i])]; 
    if len(x) and d in set(la(F, "zone").query("n == 2").d): x = x.iloc[0]; q.append((d, x.m, (ZT[int(x.f)] - np.datetime64(x.t)) / np.timedelta64(1, "m"), x.px / c[i] - 1))
q = pd.DataFrame(q, columns="d m wait disc".split()); print("알림~닿기까지 분", q.wait.describe().round(0).to_dict(), "1차보다", f"{q.disc.mean():+.1%}", q.m.value_counts().to_dict())
