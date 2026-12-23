import pickle, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/wf"
c = pickle.load(open(f"{D}/cands.pkl", "rb")); idx = c["idx"]
EQ = pd.DataFrame(c["eq"], index=idx); EQ = EQ[EQ.index >= "2000-01-03"]
R = EQ.pct_change().fillna(0)
single = [n for n in EQ.columns if not n.startswith(("반등", "구조", "조합"))]
def cagr_mdd(e):
    y = (e.index[-1] - e.index[0]).days / 365.25
    return (e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1, (e / e.cummax() - 1).min()
def is_stats(a, b, cols):
    e = EQ.loc[a:b, cols]; e = e / e.iloc[0]; y = (e.index[-1] - e.index[0]).days / 365.25
    cg = e.iloc[-1] ** (1 / y) - 1; md = (e / e.cummax() - 1).min()
    return cg, md
def walk(first, rule, cols, window=None):
    out, picks = [], []
    for Y in range(first - 1, 2026):
        a = "2000-01-03" if window is None else f"{Y - window + 1}-01-01"
        cg, md = is_stats(a, f"{Y}-12-31", cols)
        sc = cg if rule == "cagr" else cg / md.abs()
        best = sc.idxmax(); picks.append((Y + 1, best, round(cg[best] * 100, 1)))
        out.append(R.loc[f"{Y + 1}-01-01":f"{Y + 1}-12-31", best])
    return (1 + pd.concat(out)).cumprod(), picks
def line(nm, e):
    cg, md = cagr_mdd(e); return f"{nm:34s} 연 {cg * 100:5.1f}%  낙폭 {md * 100:6.1f}%"
for first in (2005, 2010):
    print(f"\n=== 시험 기간 {first}~2026-11 (매년 말, 그때까지 데이터만으로 고름) ===")
    v = EQ.loc[f"{first}-01-01":, "v21"]; v = v / v.iloc[0]
    print(line("v21 (2026년에 전체 데이터 보고 고름)", v))
    allc = EQ.loc[f"{first}-01-01":]; allc = allc / allc.iloc[0]
    y = (allc.index[-1] - allc.index[0]).days / 365.25; cgs = allc.iloc[-1] ** (1 / y) - 1
    print(f"{'후보 2,369개 중간값':34s} 연 {cgs.median() * 100:5.1f}%   (하위10% {cgs.quantile(.1) * 100:.1f}, 상위10% {cgs.quantile(.9) * 100:.1f}, v21 순위 상위 {(cgs > cgs['v21']).mean() * 100:.0f}%)")
    for nm, rule, cols, win in (("워크포워드: 전체 후보, 수익 최고", "cagr", list(EQ.columns), None),
                                ("워크포워드: 숫자 하나 변형만, 수익 최고", "cagr", single, None),
                                ("워크포워드: 전체 후보, 수익/낙폭 최고", "mar", list(EQ.columns), None),
                                ("워크포워드: 전체 후보, 최근 10년만 보고", "cagr", list(EQ.columns), 10)):
        e, picks = walk(first, rule, cols, win); print(line(nm, e))
        if first == 2005 and rule == "cagr" and win is None and len(cols) > 200:
            PK = picks
print("\n고른 전략 (전체 후보, 수익 최고):")
for y, b, s in PK: print(f"  {y}: {b[:90]}  (그때까지 연 {s}%)")
# 연도별: 고른 전략 vs v21
e1, _ = walk(2005, "cagr", single, None); e2, _ = walk(2005, "cagr", list(EQ.columns), None)
v = EQ.loc["2005-01-01":, "v21"]
def yr(e): return (e.resample("YE").last() / e.resample("YE").last().shift(1).fillna(e.iloc[0]) - 1) * 100
t = pd.DataFrame({"v21": yr(v / v.iloc[0]), "WF전체": yr(e2), "WF하나": yr(e1)}).round(1); t.index = t.index.year
t["차이(WF전체-v21)"] = (t["WF전체"] - t["v21"]).round(1); print(t.to_string())
print("WF전체가 v21보다 나쁜 해", int((t["차이(WF전체-v21)"] < 0).sum()), "/", len(t))
