import sys; exec(open(sys.argv[1] + "/combo/lacore.py").read()); X = pd.read_pickle(f"{SP}/combo/X.pkl")["D"]
for l, t in (("지금", la(None, "rsi")), ("오더블럭 추가", la(X, "zone rsi"))):
    m = t.groupby(t.d.dt.to_period("M")).size().reindex(pd.period_range("2024-12", "2026-12", freq="M"), fill_value=0); w = (J.index[-1] - J.index[0]).days / 7
    print(l, len(t), "추매", (t.n == 2).sum(), "주당", round(len(t) / w, 2), "월평균", round(len(t) / (w / 4.345), 1), "0번인 달", int((m == 0).sum()), "/", len(m), "가장 많은 달", m.idxmax(), m.max(), "해별", t.groupby(t.d.dt.year).size().to_dict(), "최장 공백(일)", round(t.d.diff().dt.total_seconds().max() / 86400, 0), "최근 6달", m[-6:].to_dict())
