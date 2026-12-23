import sys, pandas as pd
SP = sys.argv[1]; sys.path.insert(0, f"{SP}/sf"); import draw11 as g
q = pd.read_pickle(f"{SP}/sf/sent.pkl")[10]; r = q["r"]; s = q["s"]; e = r["i"] + 1; w = g.R.load(SP, r["t"])[1].iloc[e+1:e+27]; p = lambda d: 104 + w.index.get_loc(w.index[w.index >= d][0])
g.draw(r["t"], e, s, r["top"], r["bot"], r["sup"], "10번 결과: 다우, 2022년 7월 (회색이 그 뒤 6개월)", f"{SP}/sf/result_10.png", 26, [(p("2022-08-30"), r["top"] * s, "여기서 샀으면", 130), (p("2022-09-22"), r["st"] * s, "첫 캔들 저점 1,543\n손절 -13.6%", -125)])
