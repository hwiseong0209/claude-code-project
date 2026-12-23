"""모든 탐색 결과에서 파레토 전선: 2000~12(선택)로 고른 뒤 2013~·S&P·종합 확인값을 같이 보여줌."""
import sys, glob, numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
fs = [f for f in glob.glob(f"{SP}/night/evo*.csv")]
d = pd.concat([pd.read_csv(f).assign(src=f.split("/")[-1][:-4]) for f in fs], ignore_index=True)
d = d[d["err"].isna()] if "err" in d else d
d = d.drop_duplicates(subset=["c00", "m00", "c13", "m13", "sleeve", "w"])
print("평가한 조합(행)", len(d), "| 설정", d.i.nunique())
# 선택 기준 전선: 2000~12에서 MDD 구간별 최고 연수익 (종합 MDD −55 이상만)
ok = d[(d.IXIC_m >= -55)]
pd.set_option("display.width", 250)
rows = []
for lo in range(-20, -50, -2):
    z = ok[(ok.m0012 >= lo) & (ok.m0012 < lo + 2)]
    if len(z) == 0: continue
    b = z.sort_values("c0012", ascending=False).iloc[0]
    rows.append(b)
T = pd.DataFrame(rows)[["i", "sleeve", "w", "c0012", "m0012", "c13", "m13", "c00", "m00", "IXIC_c", "IXIC_m", "SPX_c", "SPX_m"]]
print("== 선택기간(2000~12) MDD 2%p 구간별 최고 → 확인 기간 값")
print(T.round(1).to_string(index=False))
# 전체 기간 전선 (참고)
rows = []
for lo in range(-20, -50, -2):
    z = ok[(ok.m00 >= lo) & (ok.m00 < lo + 2) & (ok.m13 >= lo - 3)]
    if len(z): rows.append(z.sort_values("c00", ascending=False).iloc[0])
T2 = pd.DataFrame(rows)[["i", "sleeve", "w", "c00", "m00", "c0012", "m0012", "c13", "m13", "IXIC_m", "SPX_m"]]
print("== 2000~ 전체 MDD 2%p 구간별 최고 (참고, 선택 편향 있음)")
print(T2.round(1).to_string(index=False))
w1 = ok[ok.w == 1.0]
print("== 섞지 않은 전략 단독: 2000~ MDD ≥ −40 최고", w1[w1.m00 >= -40].sort_values("c00", ascending=False).head(3)[["i", "c00", "m00", "c0012", "m0012", "c13", "m13", "IXIC_m", "SPX_m"]].round(1).to_string(index=False))
