"""주도 섹터가 무너졌는데 나스닥은 덜 빠진 때, 그 뒤 나스닥 40일"""
import sys, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22")
from leader import px, r252, NAS, NAME
q = px["QQQ"]; idx = px.index
lead = pd.Series(index=idx, dtype=object)
for i in range(252 + 63, len(idx)):
    x = r252.iloc[i - 63][NAS].dropna(); lead.iloc[i] = x.idxmax() if len(x) else None   # 3개월 전 기준 주도 섹터
f40 = (q.shift(-40) / q - 1) * 100; f3 = (np.exp(np.log1p(3 * q.pct_change()).rolling(40).sum().shift(-40)) - 1) * 100
rows = []
for i in range(252 + 63, len(idx)):
    L = lead.iloc[i]
    if L is None or pd.isna(L): continue
    l = px[L]; ldd = l.iloc[i] / l.iloc[i - 251:i + 1].max() - 1; qdd = q.iloc[i] / q.iloc[i - 251:i + 1].max() - 1
    rows.append((idx[i], L, ldd * 100, qdd * 100, f40.iloc[i], f3.iloc[i]))
df = pd.DataFrame(rows, columns=["d", "L", "ldd", "qdd", "f40", "f3"]).set_index("d")
base = df.dropna(); print(f"전체 날: QQQ 40일 뒤 평균 {base.f40.mean():+.1f}% 플러스 {(base.f40 > 0).mean() * 100:.0f}% · 3배 평균 {base.f3.mean():+.1f}%")
for lt, qt in ((-25, -15), (-25, -20), (-20, -15), (-30, -15)):
    c = df[(df.ldd <= lt) & (df.qdd >= qt)]; cc = c.dropna()
    eps = []; last = None
    for d in c.index:
        if last is None or (d - last).days > 60: eps.append(d)
        last = d
    print(f"주도 고점대비 ≤{lt}% & QQQ ≥{qt}%: {len(cc)}일, 묶음 {len(eps)}번 → 40일 뒤 QQQ 평균 {cc.f40.mean():+.1f}% 플러스 {(cc.f40 > 0).mean() * 100:.0f}% · 3배 평균 {cc.f3.mean():+.1f}%")
    print("   시작:", " ".join(f"{d:%Y-%m}({NAME[df.loc[d, 'L']]})" for d in eps))
print("지금:", NAME[lead.iloc[-1]], f"주도 고점대비 {df.ldd.iloc[-1]:.1f}% QQQ {df.qdd.iloc[-1]:.1f}%")
