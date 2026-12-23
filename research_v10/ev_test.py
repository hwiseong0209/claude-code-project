import sys, numpy as np, pandas as pd
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/macro"
sys.path.insert(0, D)
import eng_ev as E
PARAMS = dict(instr="tqqq_cash", exec_mode="loc_cash", dist_lag=1, rsi_exit="close")
m = E.market("NDX")
idx = m["idx"]

def load(fn):
    out = []
    for line in open(f"{D}/{fn}"):
        line = line.strip()
        if len(line) >= 10 and line[4] == "-" and line[7] == "-":
            out.append(pd.Timestamp(line[:10]))
    return sorted(set(out))

def to_session(ds):
    """발표일 -> 그 발표가 반영되는 정규장 (주말·휴일이면 다음 장)"""
    pos = idx.searchsorted(pd.DatetimeIndex(ds))
    return set(idx[p] for p in pos if p < len(idx))

fomc, cpi = to_session(load("fomc.txt")), to_session(load("cpi.txt"))
ev = {"FOMC": fomc, "CPI": cpi, "FOMC+CPI": fomc | cpi}
print("FOMC", len(fomc), min(fomc).date(), max(fomc).date(), "| CPI", len(cpi), min(cpi).date(), max(cpi).date())

# 1) 발표일 시장 움직임 (QQQ, 2001~)
r1 = m["r1"]; r3 = m["r3"]
mask0 = idx >= "2001-01-01"
rows = []
for name, S in [("FOMC 날", fomc), ("CPI 날", cpi), ("FOMC 전날", set(idx[idx.searchsorted(pd.DatetimeIndex(sorted(fomc))) - 1]))]:
    e = pd.Series(idx.isin(list(S)), index=idx) & mask0
    o = (~pd.Series(idx.isin(list(fomc | cpi)), index=idx)) & mask0
    rows.append(dict(구분=name, 일수=int(e.sum()), QQQ평균=r1[e].mean() * 100, QQQ상승확률=(r1[e] > 0).mean() * 100,
                     QQQ평균변동=r1[e].abs().mean() * 100, TQQQ평균=r3[e].mean() * 100, 평소평균=r1[o].mean() * 100,
                     평소변동=r1[o].abs().mean() * 100, 평소상승확률=(r1[o] > 0).mean() * 100))
print(pd.DataFrame(rows).round(2).to_string(index=False))

# 2) 전략: 발표일 노출 줄이기
def run(evset=None, k=1.0, mode="all"):
    arr = None if evset is None else np.asarray(idx.isin(list(evset)))
    eq, info = E.run(m, ev=arr, ev_k=k, ev_mode=mode, **PARAMS)
    return eq

base = run()
dr = base.pct_change()
for nm, S in ev.items():
    e = pd.Series(idx.isin(list(S)), index=idx) & (idx >= "2010-02-11")
    x = dr[e]; x = x[x != 0]
    print(f"전략(현재) {nm} 날 수익: 평균 {x.mean()*100:+.2f}% · 이익 확률 {(x>0).mean()*100:.0f}% · 평소 평균 {dr[(idx>='2010-02-11') & ~e].mean()*100:+.2f}%")

res = []
cases = [("현재 (그대로)", None, 1.0, "all")]
for nm in ("FOMC", "CPI", "FOMC+CPI"):
    for k in (0.5, 0.0):
        cases.append((f"{nm} 날 {int(k*100)}%로", nm, k, "all"))
    cases.append((f"{nm} 날 롱만 50%로", nm, 0.5, "long"))
for lab, nm, k, mode in cases:
    eq = base if nm is None else run(ev[nm], k, mode)
    r = dict(방식=lab)
    for s in ("2001-01-01", "2010-02-11", "2018-01-01", "2022-01-01"):
        r[s[:4] + "~"] = E.stats(eq, s)["연복리"]
    r["2010~낙폭"] = E.stats(eq, "2010-02-11")["낙폭"]
    r["2001~낙폭"] = E.stats(eq, "2001-01-01")["낙폭"]
    t = E.after_tax(eq, "2010-02-11")
    r["세후"], r["세후억"] = t[0], t[1] / 1e8
    res.append(r)
pd.set_option("display.width", 250)
print(pd.DataFrame(res).set_index("방식").round(1).to_string())
