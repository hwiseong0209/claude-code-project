"""'며칠 조정하다 반등': 3일+ 연속상승 끝난 뒤 m번째 하락일 종가에서 보면 → 앞으로 5/10/20일, 10일 안 신고가 확률. 하락이 m일 연속 이어진 경우만."""
import sys, numpy as np, pandas as pd
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"; sys.path.insert(0, D)
from rhythm2 import load, rsi
from swings import zigzag
for t, lab in (("%5ENDX", "나스닥100 1985~"), ("%5EIXIC", "나스닥종합 1971~")):
    p = load(t).close; v = p.to_numpy(); n = len(v); r = p.pct_change().fillna(0).to_numpy(); ma = p.rolling(250).mean().to_numpy()
    reb = np.zeros(n, bool)
    for i0, tp in zigzag(p, 0.08):
        if tp != "L" or np.isnan(ma[i0]) or v[i0] >= ma[i0]: continue
        c = next((j for j in range(i0 + 1, min(i0 + 61, n)) if v[j] >= v[i0] * 1.08), None)
        if c is not None: reb[c:min(i0 + 61, n)] = True
    rows = []; k = 0
    for i in range(1, n - 30):
        k = k + 1 if r[i] > 0 else 0
        if k >= 3 and r[i + 1] <= 0 and reb[i]:
            for m in range(1, 6):
                j = i + m
                if r[j] > 0: break                          # 하락(보합 포함) m일 연속일 때만
                rows.append(dict(k=min(k, 5), m=m, dd=v[j] / v[i] - 1, f5=v[j + 5] / v[j] - 1, f10=v[j + 10] / v[j] - 1, f20=v[j + 20] / v[j] - 1,
                                 nh10=(v[j + 1:j + 11] > v[i]).any(), up1=r[j + 1] > 0))
    A = pd.DataFrame(rows)
    T = A.groupby("m").agg(횟수=("f5", "size"), 지금까지_조정=("dd", "median"), 다음날_오름=("up1", "mean"), 앞5일=("f5", "median"), 앞10일=("f10", "median"), 앞20일=("f20", "median"), 열흘내_신고가=("nh10", "mean"))
    for c in T.columns[1:]: T[c] = (T[c] * 100).round(1)
    print(f"\n[{lab}] 반등장 3일+ 상승 뒤 하락 m일째 종가 기준 (중앙값 %, 확률 %)"); print(T.to_string())
    # 비교: 반등장 아무 날
    idx = np.where(reb[:n - 21])[0]
    print(f" 비교: 반등장 아무 날 앞5일 {np.median(v[idx+5]/v[idx]-1)*100:.1f} 앞10일 {np.median(v[idx+10]/v[idx]-1)*100:.1f} 앞20일 {np.median(v[idx+20]/v[idx]-1)*100:.1f} 다음날 오름 {np.mean(r[idx+1]>0)*100:.0f}%")
