"""밤샘 탐색 요약: MDD 구간별 최고(2000~ 엔진 나스닥100), 선택(00~12)·확인(13~)·다른 시장."""
import sys, glob, json, pandas as pd, numpy as np
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
fs = sorted(glob.glob(f"{SP}/night/evo*.csv")); D = pd.concat([pd.read_csv(f) for f in fs], ignore_index=True)
if "err" in D: D = D[D["err"].isna()]
print("평가한 조합", D.i.nunique(), "행", len(D))
D["sel"] = D.c0012 + 1.5 * D.m0012; D["conf"] = D.c13 + 1.5 * D.m13
pd.set_option("display.width", 250)
cols = ["i", "sleeve", "w", "c00", "m00", "c0012", "m0012", "c13", "m13", "IXIC_c", "IXIC_m", "SPX_c", "SPX_m"]
for lo in (-25, -30, -35, -40):
    x = D[(D.m0012 >= lo) & (D.m13 >= lo)].sort_values("c00", ascending=False).drop_duplicates("i").head(5)
    print(f"\n== 두 기간 모두 MDD ≥ {lo}%: 2000~ 연수익 상위"); print(x[cols].round(1).to_string(index=False))
hit = D[(D.c00 >= 45) & (D.m00 >= -30)]
print(f"\n목표권(2000~ 연≥45, MDD≥−30): {hit.i.nunique()}개")
print(hit.sort_values("c00", ascending=False).drop_duplicates("i").head(8)[cols].round(1).to_string(index=False))
