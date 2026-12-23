"""하락장(250일선 아래) 바닥 반등 구간: 상승 일수·폭, 이후 조정 깊이·일수, 250일선 이격과 비교 (지그재그, 종가)"""
import json, sys, numpy as np, pandas as pd
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"
def load(t):
    r = json.load(open(f"{D}/data/{t}.json"))["chart"]["result"][0]
    s = pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
    return s[~s.index.duplicated()]
def zigzag(p, th):
    """종가 지그재그: th 이상 되돌림이 나와야 전환. 반환 [(i, 'L'/'H')]"""
    v = p.to_numpy(); piv = []; mode = None; ext_i = 0
    for i in range(1, len(v)):
        if mode is None:
            if v[i] >= v[ext_i] * (1 + th): piv.append((ext_i, "L")); mode = "up"; ext_i = i
            elif v[i] <= v[ext_i] * (1 - th): piv.append((ext_i, "H")); mode = "dn"; ext_i = i
            elif (v[i] > v[ext_i]) == (v[i] > v[0]): pass
            continue
        if mode == "up":
            if v[i] > v[ext_i]: ext_i = i
            elif v[i] <= v[ext_i] * (1 - th): piv.append((ext_i, "H")); mode = "dn"; ext_i = i
        else:
            if v[i] < v[ext_i]: ext_i = i
            elif v[i] >= v[ext_i] * (1 + th): piv.append((ext_i, "L")); mode = "up"; ext_i = i
    return piv
def events(p, th):
    ma = p.rolling(250).mean(); piv = zigzag(p, th); rows = []
    for k in range(len(piv) - 2):
        (i0, a), (i1, b), (i2, c) = piv[k], piv[k + 1], piv[k + 2]
        if a != "L" or np.isnan(ma.iloc[i0]) or p.iloc[i0] >= ma.iloc[i0]: continue
        L, H, L2 = p.iloc[i0], p.iloc[i1], p.iloc[i2]
        # 반등 중 250일선 위로 올라섰는지, 올라선 날까지 며칠
        seg = p.iloc[i0:i1 + 1]; above = seg > ma.iloc[i0:i1 + 1]
        rows.append(dict(low=p.index[i0], high=p.index[i1], low2=p.index[i2], gap_low=L / ma.iloc[i0] - 1, gap_high=H / ma.iloc[i1] - 1,
                         up_days=i1 - i0, up=H / L - 1, dn=1 - L2 / H, retr=(H - L2) / (H - L), dn_days=i2 - i1,
                         new_low=L2 < L, cross=bool(above.any()), dd_ath=L / p.iloc[:i0 + 1].max() - 1))
    return pd.DataFrame(rows)
if __name__ == "__main__":
    th = float(sys.argv[1]) if len(sys.argv) > 1 else 0.08
    for t, lab in (("%5ENDX", "나스닥100 1985~"), ("%5EIXIC", "나스닥종합 1971~"), ("%5EGSPC", "S&P500 1970~")):
        ev = events(load(t), th)
        print(f"\n=== {lab} · 지그재그 {th*100:.0f}% · 하락장 반등 {len(ev)}번 ===")
        b = pd.cut(ev.gap_low, [-1, -0.3, -0.2, -0.1, 0], labels=["-30%↓", "-30~-20%", "-20~-10%", "-10~0%"])
        g = ev.groupby(b, observed=False)
        tab = pd.DataFrame({"횟수": g.size(), "상승일 중앙": g.up_days.median(), "상승폭 중앙%": g.up.median() * 100,
                            "고점 이격 중앙%": g.gap_high.median() * 100, "조정폭 중앙%": g.dn.median() * 100, "되돌림 중앙%": g.retr.median() * 100,
                            "조정일 중앙": g.dn_days.median(), "신저점 비율%": g.new_low.mean() * 100, "250선 돌파%": g.cross.mean() * 100})
        tot = pd.DataFrame({"횟수": [len(ev)], "상승일 중앙": [ev.up_days.median()], "상승폭 중앙%": [ev.up.median() * 100], "고점 이격 중앙%": [ev.gap_high.median() * 100],
                            "조정폭 중앙%": [ev.dn.median() * 100], "되돌림 중앙%": [ev.retr.median() * 100], "조정일 중앙": [ev.dn_days.median()],
                            "신저점 비율%": [ev.new_low.mean() * 100], "250선 돌파%": [ev.cross.mean() * 100]}, index=["전체"])
        print(pd.concat([tab, tot]).round(1).to_string())
        if t == "%5ENDX":
            ev.to_pickle(f"{D}/ev_ndx_{int(th*100)}.pkl")
            r = ev[ev.low >= "2018-01-01"]
            print("2018~ 사례:"); print(r.assign(gap_low=(r.gap_low*100).round(1), gap_high=(r.gap_high*100).round(1), up=(r.up*100).round(1), dn=(r.dn*100).round(1), retr=(r.retr*100).round(0))
                  [["low", "gap_low", "up_days", "up", "high", "gap_high", "dn", "retr", "dn_days", "new_low"]].to_string(index=False))
