"""'4일 오르면 팔고 조정 뒤 다시 산다'를 TQQQ(나스닥100 ×3 근사)로 시험: 반등 규칙 구간 / 상승장 구간, 1985~ & 최근2년"""
import sys, itertools, numpy as np, pandas as pd
sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce/eng")
sys.path.insert(1, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce")
import final_engine as E
from swings import load
p = load("%5ENDX"); v = p.to_numpy(); n = len(v); r = p.pct_change().fillna(0).to_numpy()
r3 = 3 * r - 0.0095 / 252                         # TQQQ 근사(보수 반영)
ma = p.rolling(250).mean().to_numpy()
W = {"반등 규칙 구간(바닥 -15% 이내)": E.bounce_signal(v, dict(u=0.10, N=20, g=-0.15, hold=40, lag=1)),
     "반등 규칙 구간(모든 바닥)": E.bounce_signal(v, dict(u=0.10, N=20, g=-1.0, hold=40, lag=1)),
     "상승장(250선 위)": np.r_[False, (v > ma)[:-1]]}
FEE = 0.001
def run(win, k, mode, j, since):
    """win[t]: t일 종가에 TQQQ 들고 있어야 하는 구간. k일 연속 상승 종가에 팔고, mode/j 조건에서 다시 삼"""
    inv = False; out = 0.0; base = 0.0; up = dn = 0; hi = 0.0; held = 0; sw = 0
    for t in range(1, n - 1):
        if since and p.index[t] < pd.Timestamp(since): continue
        up = up + 1 if r[t] > 0 else 0; dn = dn + 1 if r[t] < 0 else 0
        if not win[t]:
            inv = False; continue
        if not inv and (not win[t - 1]):     # 구간 시작: 산다
            inv = True; hi = v[t]; out -= FEE; sw += 1
        elif inv and up >= k:                # k일 연속 상승 → 판다
            inv = False; hi = v[t]; out -= FEE; sw += 1; held = 0
        elif not inv:
            held += 1
            back = (mode == "down" and dn >= j) or (mode == "days" and held >= j) or (mode == "dd" and v[t] <= hi * (1 - j)) or (mode == "newhi" and v[t] > hi) or held >= 20
            if back: inv = True; out -= FEE; sw += 1
        if inv: out += np.log1p(r3[t + 1])
        base += np.log1p(r3[t + 1]) if win[t] else 0.0
    return (np.exp(out) - 1) * 100, (np.exp(base) - 1) * 100, sw
for since in (None, "2024-12-01"):
    for lab, win in W.items():
        res = []
        for k, (mode, j) in itertools.product((2, 3, 4, 5), (("down", 1), ("down", 2), ("down", 3), ("days", 2), ("days", 3), ("days", 5), ("dd", 0.01), ("dd", 0.02), ("dd", 0.03), ("newhi", 0))):
            a, b, sw = run(win, k, mode, j, since); res.append((k, mode, j, a, b, sw))
        df = pd.DataFrame(res, columns=["k", "mode", "j", "매매", "보유", "거래"]); df["차이"] = df["매매"] - df["보유"]
        print(f"\n[{lab} · {'1985~' if since is None else '최근 2년'}] 그냥 보유 누적 {df['보유'].iloc[0]:.0f}% · 매매가 보유보다 나은 조합 {int((df.차이 > 0).sum())}/{len(df)}")
        print(df.sort_values("차이", ascending=False).head(5).round(1).to_string(index=False))
        print("4일 상승 후 매도 조합:", " / ".join(f"{m}{jj}:{d:+.0f}" for m, jj, d in df[df.k == 4][["mode", "j", "차이"]].itertuples(index=False)))
