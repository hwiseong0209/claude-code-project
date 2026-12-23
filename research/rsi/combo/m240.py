import sys; SP = sys.argv[1]; exec(open(f"{SP}/combo/lacore.py").read()); exec(open(f"{SP}/v2/core2.py").read()); WAIT.update({120: 30, 240: 30}); print("지금", s(la(None, "rsi")))
for m in (120, 240):
    q = J.index.tz_localize(None); D = J.groupby(q.floor(f"{m}min")).agg(AG); D.index = pd.DatetimeIndex(D.index).tz_localize("America/New_York", ambiguous=True, nonexistent="shift_forward")
    for pc in (False, True): x = setups2(D, m, 0., pc); n = len(x); x = fills(x); t = la(x, "zone rsi"); z = la(x, "zone"); print(f"{m}분봉 앞종가={pc}: 2년 오더블럭 {n} 되돌아온 것 {len(x)} | {s(t)} | 오더블럭으로 추매된 거래 {(z.n == 2).sum()}")
