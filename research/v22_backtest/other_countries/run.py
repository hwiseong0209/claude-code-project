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
P = pd.Series(m["P"], idx); e, info = E.run(m, **NB.PARAMS); pos = np.array(E.POS); r1, r3 = pd.Series(m["r1"], idx), pd.Series(m["r3"], idx)
on = (P > P.rolling(250).mean()).shift(1).fillna(False).astype(bool); sw = on.astype(int).diff().abs().fillna(0)
X = pd.DataFrame({"v22": e, "단순": pd.Series((1 + np.where(on, r3, cash) - sw * .001).cumprod(), idx), "보유": (1 + r1).cumprod(), "3배보유": (1 + r3).cumprod()})
X = X[X.index >= idx[250]]; pos = pos[250:]
def st(s): y = (s.index[-1] - s.index[0]).days / 365.25; return f"{((s.iloc[-1] / s.iloc[0]) ** (1 / y) - 1) * 100:+.1f}%/{(s / s.cummax() - 1).min() * 100:.0f}%"
def ep(sd, e):
    O = []; i = 0; n = len(sd)
    while i < n:
        if sd[i] == 0: i += 1; continue
        j = i
        while j + 1 < n and sd[j + 1] == sd[i]: j += 1
        x = min(j + 1, n - 1); O.append((sd[i], e[x] / e[i] - 1)); i = j + 1
    return np.array(O)
def tr(r): g, l = r[r > 0].mean(), -r[r <= 0].mean(); return f"{len(r)}번 승 {(r > 0).mean():.0%} 손익비 {g / l:.2f} 본전 {1 / (1 + g / l):.0%} 평균 {r.mean():+.1%}"
T = ep(np.sign(pos), X.v22.values); print(f"\n[{nm}] {X.index[0].date()}~{X.index[-1].date()} 요일 {sorted(set(X.index.dayofweek))} 한해거래일 {len(X) / ((X.index[-1] - X.index[0]).days / 365.25):.0f}")
print("  전체", {c: st(X[c]) for c in X}, "| 거래", tr(T[:, 1]), "| 롱", tr(T[T[:, 0] > 0, 1]), "| 숏", tr(T[T[:, 0] < 0, 1]) if (T[:, 0] < 0).any() else "")
for a, b in (("1997", "2008"), ("2008", "2016"), ("2016", "2027"), ("2024-12", "2027")):
    q = X[(X.index >= a) & (X.index < b)]
    if len(q) > 200: print(f"  {a}~{b}", {c: st(q[c]) for c in q})
if nm in ("상해종합", "나스닥종합"): y = X.v22.resample("YE").last().pct_change().dropna(); print("  v22 해별", {t.year: f"{v:+.0%}" for t, v in y.items()})
X.assign(pos=pos).to_pickle(f"{SP}/cn/{nm}.pkl")
