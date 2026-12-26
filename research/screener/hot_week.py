"""12/26 사용자 정의: 속슬 + 일주일(5거래일) 이상 속슬급 거래대금이 몰린 레버리지 상품. 결과 보기 전 정함:
들어옴 = 5거래일 연속 그날 속슬 거래대금의 X% 이상(X=100, 70, 50). 나감 = 5일 평균이 X의 절반 아래. 들어온 다음 날부터 산 것만 셈.
성적은 (1) 진짜 60분봉(2024-02~) (2) 하루 두 점 흉내(5년 전부, 속슬·티큐 외 상장된 지 오래 안 된 것 포함). 규칙은 지금 봇과 언제든 2차."""
import sys, os, re, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; R = "/home/user/claude-code-project/research"; sys.path[:0] = [f"{R}/rsi/validate"]; from early_tp import *; import old, calib_day as CD
V, C, N = pd.read_pickle(f"{SP}/hot/v.pkl"); inv = re.compile(r"bear|short|inverse|-[123]x|vix", re.I); BE = set("TZA SQQQ SOXS UVXY UVIX SPXS SPXU FAZ LABD QID SDS NVD NVDQ TSLQ TSLZ TSLS MSTZ KOLD SCO ZSL GLL DUST JDST YANG TECS ERY DRIP SDOW SRTY TMV EDZ HIBS WEBS FNGD BERZ".split()); isb = lambda s: s in BE or bool(inv.search(N[s])); V = V.loc["2021-11-01":]; Q = V.div(V.SOXL, axis=0); A5 = V.rolling(5).mean(); A5 = A5.div(A5.SOXL, axis=0)
def hot(s, x):
    st = (Q[s].rolling(5).min() >= x).values; av = A5[s].values; on = False; h = []
    for a, b in zip(st, av):
        if a: on = True
        elif on and not b >= x / 2: on = False
        h.append(on)
    return pd.Series(h, Q.index)
H = {x: {s: h for s in V if s != "SOXL" and (h := hot(s, x)).any()} for x in (1.0, .7, .5)}
for x in H: print(f"## 속슬의 {x:.0%} 이상 5일 연속:", {("↓" if isb(s) else "") + s: f"{int(h.sum())}일 {str(h[h].index[0].date())[2:]}~{str(h[h].index[-1].date())[2:]}" for s, h in H[x].items()}); print("   지금 들어 있는 것", [s for s, h in H[x].items() if h.iloc[-1]])
T = sorted(H[.5])
def dd_(s):
    try: return s, CD.day(s)
    except Exception as e: return s, None
def hr(s):
    try: return s, P(dl(s)[1])
    except Exception: return s, None
with X(4) as p: DY = {s: d for s, d in p.map(dd_, T + ["SOXL"]) if d is not None}
with X(4) as p: HR = {s: d for s, d in p.map(hr, T) if d is not None}
f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%} 합 {v.sum():+.0%}" if len(v) else "0번"
def at(h, d): return h.shift(1, fill_value=False).reindex(pd.DatetimeIndex(d).tz_localize(None).normalize(), method="ffill").fillna(False).values.astype(bool)
for x in H:
    print(f"== {x:.0%}")
    for kind in ("진짜 60분봉", "흉내 5년"):
        U = {"오르는 쪽": [], "인버스": [], "티큐 빼고 오르는 쪽": []}; O = []
        for s, h in H[x].items():
            if kind[0] == "진":
                if s not in HR: continue
                g = g3(HR[s], 40, None, 1, 26); r = g.r[at(h, g.d)]
            else:
                if s not in DY: continue
                g = old.go(DY[s]); g = g[g.d >= "2021-12-24"]; r = g.r[at(h, g.d)]
            U["인버스" if isb(s) else "오르는 쪽"].append(r); (U["티큐 빼고 오르는 쪽"].append(r) if not isb(s) and s != "TQQQ" else None); O.append(f"{s} {len(r)}번 {r.mean() if len(r) else 0:+.1%}")
        print(" ", kind, {k: f(pd.concat(v)) if v else "0번" for k, v in U.items()}); print("     ", O)
g = old.go(DY["SOXL"]); print("비교: 속슬 흉내 5년", f(g.r[g.d >= "2021-12-24"]))
