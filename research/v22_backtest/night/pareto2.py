"""evo5(옛 시대 벌점 탐색) 전선: 선택(2000~12) MDD 구간별 최고 → 확인(2013~, 종합·S&P 2000~, 옛 시대) 같이."""
import glob, sys, numpy as np, pandas as pd
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
d = pd.concat([pd.read_csv(f) for f in glob.glob(f"{SP}/night/evo5*.csv")], ignore_index=True)
d = d[d["err"].isna()] if "err" in d else d
d = d.drop_duplicates(subset=["c00", "m00", "c13", "m13", "sleeve", "w"])
print("평가 행", len(d), "| 설정", d.i.nunique())
REF = dict(c0012=50.7, m0012=-49.6, c13=73.3, m13=-45.9, oldsc=-6.5)
ok = d[(d.oldsc >= REF["oldsc"] - 1.0) & (d.IXIC_m >= -55)]
print("옛 시대가 D+RSI 수준 이상인 행", len(ok))
cols = ["i", "sleeve", "w", "c0012", "m0012", "c13", "m13", "c00", "m00", "IXIC_c", "IXIC_m", "SPX_c", "SPX_m", "oldsc", "IXIC72_m", "SPX50_m", "NDX86_m"]
pd.set_option("display.width", 260)
rows = []
for lo in range(-16, -52, -2):
    z = ok[(ok.m0012 >= lo) & (ok.m0012 < lo + 2)]
    if len(z): rows.append(z.sort_values("c0012", ascending=False).iloc[0])
if rows: print(pd.DataFrame(rows)[cols].round(1).to_string(index=False))
w1 = ok[ok.w == 1.0]
print("== 전략 단독(섞기 없음), 선택 점수(연+1.5·MDD) 상위")
w1 = w1.assign(s=w1.c0012 + 1.5 * w1.m0012).sort_values("s", ascending=False)
print(w1[cols].head(8).round(1).to_string(index=False))
