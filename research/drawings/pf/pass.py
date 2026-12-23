import sys, numpy as np, pandas as pd; SP = sys.argv[1]; pd.set_option("display.width", 250); pd.set_option("display.max_columns", 40)
def tab(f):
    nm, CFG, R = pd.read_pickle(f"{SP}/pf/{f}.pkl"); out = {}
    for sd, s in R.items():
        n, w, a, b = (s.sum(axis=0)[k] if False else s[:, k].sum(axis=0) for k in range(4)); out[sd] = (n, w / np.maximum(n, 1), (a / np.maximum(w, 1)) / np.maximum(-b / np.maximum(n - w, 1), 1e-9), (a + b) / np.maximum(n, 1) * 100)
    return nm, CFG, out
for iv in ("60min", "120min", "30min"):
    T = pd.read_pickle(f"{SP}/pf/dev_{iv}_f8_T.pkl"); k = T[(T.n0 >= 20) & (T.승0 > .5) & (T.비0 >= 2) & (T.승1 > .5) & (T.비1 >= 2)]; nm, CFG, N = tab(f"new_{iv}_f8"); ix = {q: i for i, q in enumerate(nm)}; cx = {q: i for i, q in enumerate(CFG)}; v = [[z[cx[(r.진입, r.손절, r.청산)], ix[(r.신호, r.추세)]] for z in N[r.방향]] for r in k.itertuples()]
    print("##", iv); print(k.drop(columns=["손익합"], errors="ignore").assign(새n=[q[0] for q in v], 새승=[q[1] for q in v], 새비=[q[2] for q in v], 새평=[q[3] for q in v]).round(2).to_string(index=False))
