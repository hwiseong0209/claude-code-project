"""반등장 리듬: 연속 상승 일수, 그 뒤 조정(일수·깊이), 고점 회복 — 나스닥100 일봉 1985~"""
import sys, numpy as np, pandas as pd
sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce")
from swings import load, zigzag
p = load("%5ENDX"); ma = p.rolling(250).mean(); v = p.to_numpy(); n = len(v); r = p.pct_change().to_numpy()
# 반등장 = 250선 아래 바닥(지그재그 8% 저점) 다음 날부터 60거래일
reb = np.zeros(n, bool)
for i, t in zigzag(p, 0.08):
    if t == "L" and not np.isnan(ma.iloc[i]) and v[i] < ma.iloc[i]:
        reb[i + 1:min(i + 61, n)] = True
bull = (p > ma).to_numpy() & ~reb
def streaks(mask, since=None):
    """mask 구간 안에서 끝난 연속 상승 묶음: (끝난 날 i, 길이 k)"""
    out = []; k = 0
    for i in range(1, n):
        if since is not None and p.index[i] < pd.Timestamp(since): k = 0; continue
        if r[i] > 0: k += 1
        else:
            if k > 0 and mask[i - 1]: out.append((i - 1, k))
            k = 0
    return out
def after(i, look=20):
    """연속 상승 끝난 날 i 종가(=묶음 고점) 이후: 고점 회복까지 일수, 그 사이 최저(조정 깊이), 하락일 수, 출발점 깨짐"""
    hi = v[i]; j = i + 1; low = hi; dn = 0
    while j < n and j <= i + look and v[j] <= hi:
        low = min(low, v[j]); dn += r[j] < 0; j += 1
    rec = j - i if (j < n and j <= i + look and v[j] > hi) else np.nan
    return rec, low / hi - 1, dn
def table(mask, lab, since=None):
    S = streaks(mask, since)
    if not S: return
    L = pd.Series([k for _, k in S])
    dist = (L.clip(upper=6).value_counts(normalize=True).sort_index() * 100).round(0)
    print(f"\n[{lab}] 연속 상승 묶음 {len(L)}개 · 길이 분포(%): " + " ".join(f"{int(k)}{'일+' if k == 6 else '일'}:{int(x)}" for k, x in dist.items()) + f" · 평균 {L.mean():.1f}일")
    rows = []
    for k in (1, 2, 3, 4, 5):
        sel = [(i, kk) for i, kk in S if kk == k] if k < 5 else [(i, kk) for i, kk in S if kk >= 5]
        if not sel: continue
        A = pd.DataFrame([after(i) for i, _ in sel], columns=["rec", "depth", "dn"])
        run_gain = [v[i] / v[i - kk] - 1 for i, kk in sel]
        broke = [np.nanmin(v[i + 1:i + 21]) < v[i - kk] if i + 1 < n else False for i, kk in sel]
        rows.append({"연속상승": f"{k}일" + ("+" if k == 5 else ""), "횟수": len(sel), "상승폭 중앙%": np.median(run_gain) * 100,
                     "조정 깊이 중앙%": A.depth.median() * 100, "조정 깊이 하위25%": A.depth.quantile(.25) * 100,
                     "고점 회복 중앙(일)": A.rec.median(), "5일 내 회복%": (A.rec <= 5).mean() * 100, "20일 내 회복%": A.rec.notna().mean() * 100,
                     "출발점 깨짐%": np.mean(broke) * 100})
    print(pd.DataFrame(rows).round(1).to_string(index=False))
for since, tag in ((None, "1985~"), ("2024-12-01", "최근 2년")):
    table(reb, f"하락장 바닥 뒤 60일(반등장) {tag}", since)
    table(bull, f"상승장(250선 위) {tag}", since)
