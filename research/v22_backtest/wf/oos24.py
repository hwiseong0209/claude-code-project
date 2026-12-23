import pickle, numpy as np, pandas as pd, warnings; warnings.filterwarnings("ignore")
c = pickle.load(open("/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/wf/cands.pkl", "rb"))
EQ = pd.DataFrame(c["eq"], index=c["idx"])
CUT = "2024-11-29"
def st(e):
    e = e / e.iloc[0]; y = (e.index[-1] - e.index[0]).days / 365.25
    return e.iloc[-1] ** (1 / y) - 1, (e / e.cummax() - 1).min()
def stats(a, b):
    e = EQ.loc[a:b]; e = e / e.iloc[0]; y = (e.index[-1] - e.index[0]).days / 365.25
    return e.iloc[-1] ** (1 / y) - 1, (e / e.cummax() - 1).min()
c02, d02 = stats("2002-01-01", CUT); c10, d10 = stats("2010-02-12", CUT); c00, d00 = stats("2000-01-03", CUT)
oc, od = stats(CUT, None)
print(f"시험 기간 {CUT} 종가 → {EQ.index[-1].date()} ({(EQ.index[-1] - pd.Timestamp(CUT)).days} 일)")
rules = {
    "2002~2024.11 수익 1등": c02.idxmax(),
    "2010~2024.11 수익 1등": c10.idxmax(),
    "두 기간 평균 수익 1등": ((c02 + c10) / 2).idxmax(),
    "2002~2024.11 수익÷낙폭 1등": (c02 / d02.abs()).idxmax(),
    "2000~2024.11 수익 1등": c00.idxmax(),
}
print(f"{'':28s} | 만들 때(2002~24.11) 연/낙폭 | 시험 기간(24.12~) 연 / 낙폭")
def row(nm, k): print(f"{nm:28s} | {c02[k]*100:5.1f}% / {d02[k]*100:6.1f}% | {oc[k]*100:6.1f}% / {od[k]*100:6.1f}%   [{k[:70]}]")
row("v21 (지금 데이터 다 보고 만듦)", "v21")
for nm, k in rules.items(): row(nm, k)
print(f"\n후보 {len(oc)}개 시험 기간 연수익: 하위10% {oc.quantile(.1)*100:.1f} / 중간 {oc.median()*100:.1f} / 상위10% {oc.quantile(.9)*100:.1f}, v21 순위 상위 {(oc > oc['v21']).mean()*100:.0f}%")
top = c02.sort_values(ascending=False).index[:20]
print(f"2024.11까지 상위 20개의 시험 기간 연수익: 중간 {oc[top].median()*100:.1f}%, 범위 {oc[top].min()*100:.1f}~{oc[top].max()*100:.1f}%")
# 반등 규칙: 2024.11까지 데이터로 반등 켜기/끄기 판단
print("\n반등 끔 vs v21(2024.11까지):", f"끔 {c02['반등 끔']*100:.1f}% / v21 {c02['v21']*100:.1f}%", "| 시험 기간:", f"끔 {oc['반등 끔']*100:.1f}% / v21 {oc['v21']*100:.1f}%")
b = [k for k in EQ.columns if k.startswith("반등 u")] + ["v21"]
kb = c02[b].idxmax(); print("2024.11까지 반등 숫자 1등:", kb, f"→ 시험 기간 {oc[kb]*100:.1f}% (v21 반등 숫자 {oc['v21']*100:.1f}%)")
