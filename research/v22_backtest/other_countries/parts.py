import sys, warnings, time, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
SP, tgt, nm, hrs, lag, real3 = sys.argv[1], sys.argv[2], sys.argv[3], float(sys.argv[4]), int(sys.argv[5]), (sys.argv[6] if len(sys.argv) > 6 else "")
sys.path[:0] = [f"{SP}/cn/eng", "/home/user/claude-code-project/bot"]; import final_engine as E, nasdaq_bot as NB
_c = {}
def loader(t):
    tt = tgt if t == "%5EIXIC" else t
    if tt not in _c:
        _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
        if tt == tgt and hrs: r = _c[tt]["chart"]["result"][0]; r["timestamp"] = [x + int(hrs * 3600) for x in r["timestamp"]]   # 현지 날짜로 맞춤
    return _c[tt]
E.LOADER = loader; m = E.market("IXIC"); idx = m["idx"]; cash = E.cash_series(idx)
if real3: m["r3"] = E.lev_real(real3, idx, m["r1"], 3, cash).fillna(0)
if lag:
    for k in ("vix", "vix3m", "tnx", "smh", "qqq"): m[k] = m[k].shift(lag)
sys.path.insert(0, "/home/user/claude-code-project/src"); import importlib.util as U; sp_ = U.spec_from_file_location("orig", "/home/user/claude-code-project/src/final_engine.py"); O_ = U.module_from_spec(sp_); sp_.loader.exec_module(O_)
Q = dict(NB.PARAMS); O = dict(Q["ovl"]); A = E.run(m, **Q)[0]; print(nm, "원본 엔진과 차이", float((A - O_.run(m, **Q)[0]).abs().max()))
V = {"v22": Q, "반도체 필터 빼기": {k: v for k, v in Q.items() if k != "semi"}, "미국 달력도 빼기": dict({k: v for k, v in Q.items() if k != "semi"}, ovl=dict(O, floor=0.0, santa=False)), "숏 빼기": dict(Q, short=False)}
for k, p in V.items():
    e = E.run(m, **p)[0]; e = e[e.index >= idx[250]]; y = (e.index[-1] - e.index[0]).days / 365.25; print(f"  {k:12s} 연 {((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100:+.1f}% 낙폭 {(e / e.cummax() - 1).min() * 100:.0f}%")
