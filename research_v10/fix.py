import sys, json, numpy as np, pandas as pd
sys.path.insert(0, "/home/user/quant/src")
import final_engine as E
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/macro"
PARAMS = dict(instr="tqqq_cash", exec_mode="loc_cash", dist_lag=1, rsi_exit="close")
orig = E.main_target
OPT = {}

def mt(ind, p):
    o = OPT
    bear, disp, rv = ind["bear"], ind["disp"], ind["rv"]
    up = (p["vt"] / rv).clip(upper=3)
    long_ = (3 * ((p["top"] - disp) / (p["top"] - p["floor"])).clip(0, 1)).where(bear, 0)
    if o.get("reb_cap"):
        long_ = long_.clip(upper=o["reb_cap"])
    if o.get("reb_vol"):
        long_ = np.minimum(long_, (o["reb_vol"] * p["vt"] / rv).clip(upper=3)).where(bear, 0)
    L = up.where(~bear, long_)
    if p["short"]:
        perm = (bear & ind["dist"]).to_numpy(); dd = disp.to_numpy(); s = np.zeros(len(dd))
        on, ei, armed = False, 0, True
        for i in range(len(dd)):
            if on and (not perm[i] or dd[i] < p["X"] or i - ei >= p["tstop"]):
                on, armed = False, not (i - ei >= p["tstop"])
            if not on:
                if not armed and (dd[i] < p["X"] or not perm[i]):
                    armed = True
                if perm[i] and armed and dd[i] >= p["E"]:
                    on, ei = True, i
            s[i] = -1.0 if on else 0.0
        sp = pd.Series(s, index=disp.index)
        L = L.where(~pd.Series(perm, index=disp.index), (sp + long_).clip(-3, 3))
    if o.get("guard"):
        drop, n, cap = o["guard"]
        r = ind["Pn"].pct_change()
        hit = (r <= -drop).astype(float).rolling(n, min_periods=1).max().fillna(0) > 0
        L = L.where(~hit, L.clip(upper=cap))
    return L.clip(-3, 3).fillna(0).round(1)

def mk_ixic():
    E.LOADER = lambda t: json.load(open(f"{D}/long_{t}.json"))
    m = E.market("IXIC"); E.LOADER = None
    k = int((m["idx"] <= "2026-11-27").sum())
    m = {kk: (v.iloc[:k] if isinstance(v, pd.Series) else v) for kk, v in m.items()}; m["idx"] = m["idx"][:k]
    return m
MI = mk_ixic(); MN = E.market("NDX")

def per(eq, a, b):
    e = eq[(eq.index >= a) & (eq.index <= b)]; e = e / e.iloc[0]
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    return (e.iloc[-1] ** (1 / yrs) - 1) * 100, (e / e.cummax() - 1).min() * 100

cases = [("현재 v9 규칙", {}, {}),
         ("반등 롱 최대 2배", dict(reb_cap=2.0), {}),
         ("반등 롱 최대 1.5배", dict(reb_cap=1.5), {}),
         ("반등 롱 변동성 조절(목표 120%)", dict(reb_vol=2.0), {}),
         ("반등 롱 변동성 조절(목표 60%)", dict(reb_vol=1.0), {}),
         ("급락 보호: -5% 날 후 5일 최대 1배", dict(guard=(0.05, 5, 1.0)), {}),
         ("RSI 매수 절반(계좌 50%)", {}, dict(alloc=0.5)),
         ("반등 2배 + 급락 보호", dict(reb_cap=2.0, guard=(0.05, 5, 1.0)), {}),
         ("반등 변동성(120%) + 급락 보호", dict(reb_vol=2.0, guard=(0.05, 5, 1.0)), {})]
rows = []
for lab, o, kw in cases:
    OPT.clear(); OPT.update(o); E.main_target = mt
    try:
        ei, _ = E.run(MI, **PARAMS, **kw); en, _ = E.run(MN, **PARAMS, **kw)
    finally:
        E.main_target = orig
    r = dict(규칙=lab)
    for a, b, nm in (("1986-01-01", "1993-12-31", "86~93"), ("1994-01-01", "1999-12-31", "94~99"), ("2000-01-01", "2009-12-31", "00~09")):
        c, d = per(ei, a, b); r[nm] = f"{c:.1f} / {d:.0f}"
    c, d = per(ei, "1986-01-01", "2026-11-27"); r["86~26 전체"] = f"{c:.1f} / {d:.0f}"
    c, d = per(en, "2010-02-11", "2026-11-27"); r["QQQ 2010~"] = f"{c:.1f} / {d:.0f}"
    c, d = per(en, "2001-01-01", "2026-11-27"); r["QQQ 2001~"] = f"{c:.1f} / {d:.0f}"
    rows.append(r)
pd.set_option("display.width", 250)
print("(연복리% / 최대낙폭%)  86~09는 나스닥 종합 3배 합성, QQQ 2010~은 실제 TQQQ")
print(pd.DataFrame(rows).set_index("규칙").to_string())
