import numpy as np, pandas as pd
from cands import *     # 신호 함수, M, w, BASE_EQ
import lab

def bearser(nm): return bear(nm)
def deep(nm, k=0.8):
    return C(nm, f"deep{k}", lambda m: m["P"] < k * m["P"].rolling(252).max())
def rcv(nm, t): return ratechg(nm) > t
def cinv(nm): return (curvev(nm) < 0).astype(float).rolling(252, min_periods=1).max() > 0

# (그룹, 이름, 함수)
COMPS = []
def add(g, n, f): COMPS.append((g, n, f))
add("reb_ftd", "반등 FTD후만", lambda nm: dict(ov=dict(reb_mult=w(ftd(nm), 1.0, 0.0))))
add("reb_ftd", "반등 FTD전 절반", lambda nm: dict(ov=dict(reb_mult=w(ftd(nm), 1.0, 0.5))))
for t in (25, 30):
    for v in (0.0, 0.5):
        add("reb_adx", f"반등 ADX>{t}하락 x{v}", lambda nm, t=t, v=v: dict(ov=dict(reb_mult=w(strong_dn(nm, t), v))))
for t in (0.3, 0.4, 0.5):
    add("reb_er", f"반등 효율>{t}하락 0", lambda nm, t=t: dict(ov=dict(reb_mult=w((erv(nm) > t) & (M[nm]["P"].diff(20) < 0), 0.0))))
add("reb_wvf", "반등 투매뒤만", lambda nm: dict(ov=dict(reb_mult=w(wspike(nm), 1.0, 0.0))))
add("reb_wvf", "반등 투매아니면 절반", lambda nm: dict(ov=dict(reb_mult=w(wspike(nm), 1.0, 0.5))))
add("reb_crash", "반등 급락후10일 0", lambda nm: dict(ov=dict(reb_mult=w(crash(nm), 0.0))))
for t in (0.75, 1.0, 1.5):
    add("reb_rate", f"반등 금리+{t}p면 0", lambda nm, t=t: dict(ov=dict(reb_mult=w(rcv(nm, t), 0.0))))
add("reb_curve", "반등 역전1년내 0", lambda nm: dict(ov=dict(reb_mult=w(cinv(nm), 0.0))))
for v in (0.0, 0.5):
    add("reb_absm", f"반등 12m모멘텀<0 x{v}", lambda nm, v=v: dict(ov=dict(reb_mult=w(~absm(nm), v))))
    add("reb_faber", f"반등 10개월선아래 x{v}", lambda nm, v=v: dict(ov=dict(reb_mult=w(~faber(nm), v))))
    add("reb_vts", f"반등 VIX역전 x{v}", lambda nm, v=v: dict(ov=dict(reb_mult=w(vts(nm) > 1.0, v))))
    add("reb_deep", f"반등 고점-20%아래 x{v}", lambda nm, v=v: dict(ov=dict(reb_mult=w(deep(nm), v))))
for t, v in ((1.0, 0.5), (0.75, 0.5), (1.5, 0.5), (1.0, 0.67), (1.0, 0.0)):
    add("bull_rate", f"상승 금리+{t}p면 x{v}", lambda nm, t=t, v=v: dict(ov=dict(vt_mult=w(rcv(nm, t), v))))
add("bull_curve", "상승 역전 x0.67", lambda nm: dict(ov=dict(vt_mult=w(curvev(nm) < 0, 0.67))))
add("bull_dist", "상승 분배6+ x0.67", lambda nm: dict(ov=dict(vt_mult=w(distcnt(nm) >= 6, 0.67))))
add("bull_er", "상승 횡보0.67/추세1.2", lambda nm: dict(ov=dict(vt_mult=pd.Series(np.where(erv(nm) < 0.15, 0.67, np.where(erv(nm) > 0.4, 1.2, 1.0)), index=M[nm]["idx"]))))
add("bull_er", "상승 추세강하면1.2", lambda nm: dict(ov=dict(vt_mult=w(erv(nm) > 0.4, 1.2))))
add("bull_er", "상승 횡보면0.67", lambda nm: dict(ov=dict(vt_mult=w(erv(nm) < 0.15, 0.67))))
for v in (0.5, 0.67):
    add("bull_ma50", f"상승 50일선아래 x{v}", lambda nm, v=v: dict(ov=dict(vt_mult=w(~ma(nm, 50), v))))
    add("bull_vts", f"상승 VIX역전 x{v}", lambda nm, v=v: dict(ov=dict(vt_mult=w(vts(nm) > 1.0, v))))
add("bull_faber", "상승 10개월선아래 x0.5", lambda nm: dict(ov=dict(vt_mult=w(~faber(nm), 0.5))))
for v in (1.15, 1.3):
    add("bull_ftd", f"상승 FTD+50선위 x{v}", lambda nm, v=v: dict(ov=dict(vt_mult=w(ftd(nm) & ma(nm, 50), v))))
add("bull_tom", "상승 월말월초 3배", lambda nm: dict(ov=dict(bull_floor=w(tomv(nm) & ~bear(nm), 3.0, 0.0))))
add("bull_rsi2", "상승 RSI2눌림 3배", lambda nm: dict(ov=dict(bull_floor=w(rsi2state(nm) & ~bear(nm), 3.0, 0.0))))
for v in (0.75, 0.85):
    add("bull_hallo", f"상승 5~10월 x{v}", lambda nm, v=v: dict(ov=dict(vt_mult=pd.Series(np.where(M[nm]["idx"].month.isin([5, 6, 7, 8, 9, 10]), v, 1.0), index=M[nm]["idx"]))))
for v in (0.65, 0.7, 0.8):
    add("vt", f"변동성목표 {int(v*100)}%", lambda nm, v=v: dict(vt=v))
add("short_gate", "숏 FTD상승중 금지", lambda nm: dict(ov=dict(short_ok=~ftd(nm))))
add("short_gate", "숏 ADX하락때만", lambda nm: dict(ov=dict(short_ok=strong_dn(nm, 20))))
add("short_gate", "숏 끔", lambda nm: dict(short=False))
add("short_add", "숏추가 추세 -0.5", lambda nm: dict(ov=dict(short_add=w((~ma(nm, 200)) & (M[nm]["P"].rolling(50).mean() < M[nm]["P"].rolling(200).mean()) & (M[nm]["P"] <= M[nm]["P"].rolling(55).min()).astype(float).rolling(20, min_periods=1).max().astype(bool), -0.5, 0.0))))
nb = lambda nm: ~bear(nm)
add("rsi_gate", "RSI 상승장만", lambda nm: dict(rsi_bull_only=True))
add("rsi_gate", "RSI 급락직후금지", lambda nm: dict(rsi_ok=~crash(nm)))
add("rsi_gate", "RSI 하락장은 FTD후", lambda nm: dict(rsi_ok=nb(nm) | ftd(nm)))
add("rsi_gate", "RSI 하락장은 12m모멘텀+", lambda nm: dict(rsi_ok=nb(nm) | absm(nm)))
add("rsi_gate", "RSI 하락장은 금리안정", lambda nm: dict(rsi_ok=nb(nm) | ~rcv(nm, 0.75)))
add("rsi_gate", "RSI 하락장은 역전없음", lambda nm: dict(rsi_ok=nb(nm) | ~cinv(nm)))
add("rsi_gate", "RSI 하락장은 10개월선위", lambda nm: dict(rsi_ok=nb(nm) | faber(nm)))
add("rsi_gate", "RSI 하락장은 VIX정상", lambda nm: dict(rsi_ok=nb(nm) | ~(vts(nm) > 1.0)))
add("rsi_gate", "RSI 하락장은 고점-20%이내", lambda nm: dict(rsi_ok=nb(nm) | ~deep(nm)))
add("rsi_gate", "RSI 하락장은 고점-15%이내", lambda nm: dict(rsi_ok=nb(nm) | ~deep(nm, 0.85)))
add("rsi_gate", "RSI 하락장은 투매때만", lambda nm: dict(rsi_ok=nb(nm) | wspike(nm)))
add("eq", "계좌-30%면 절반", lambda nm: dict(ov=dict(mult=w(eqctl(nm), 0.5))))
add("eq", "계좌-40%면 x0.67", lambda nm: dict(ov=dict(mult=w(eqctl(nm, -0.40, -0.20), 0.67))))
add("eq", "계좌곡선100일선아래 절반", lambda nm: dict(ov=dict(mult=w(eqma(nm), 0.5))))
add("crash_cap", "급락후10일 최대1배", lambda nm: dict(ov=dict(cap=w(crash(nm), 1.0, 3.0))))
add("bond", "현금→10년국채", lambda nm: dict(cash_r=bond(nm)))
add("bond", "하락장 현금→국채", lambda nm: dict(cash_r=bond(nm).where(bear(nm), M[nm]["cash"])))
for v in (0.5, 0.67):
    add("all_rate", f"금리급등 전체x{v}", lambda nm, v=v: dict(ov=dict(mult=w(rcv(nm, 1.0), v))))

PROD = {"reb_mult", "vt_mult", "mult"}; MINK = {"cap", "short_add"}; MAXK = {"bull_floor", "reb_floor"}; ANDK = {"short_ok"}
def merge(parts):
    out = {}; ov = {}
    for p in parts:
        for k, v in p.items():
            if k == "ov":
                for kk, vv in v.items():
                    if kk not in ov: ov[kk] = vv
                    elif kk in PROD: ov[kk] = ov[kk] * vv
                    elif kk in MINK: ov[kk] = np.minimum(ov[kk], vv)
                    elif kk in MAXK: ov[kk] = np.maximum(ov[kk], vv)
                    elif kk in ANDK: ov[kk] = ov[kk] & vv
            elif k == "rsi_ok" and "rsi_ok" in out:
                out[k] = out[k] & v
            else:
                out[k] = v
    if ov: out["ov"] = ov
    return out

def run_combo(names_idx, markets=("NDX", "IXIC", "SPX")):
    def mk(nm, m):
        return merge([COMPS[i][2](nm) for i in names_idx])
    return lab.evaluate(mk, M, markets)

# ---- 2차 추가 기법
def ext200(nm, k): return C(nm, f"ext{k}", lambda m: m["P"] > k * m["P"].rolling(200).mean())
def volup(nm):
    def f(m):
        r = m["P"].pct_change(); v20 = r.rolling(20).std(); v100 = r.rolling(100).std()
        return (v20 > 1.5 * v100) & (m["P"] > m["P"].rolling(250).mean())
    return C(nm, "volup", f)
for k, v in ((1.2, 0.67), (1.25, 0.67), (1.3, 0.67), (1.25, 0.5)):
    add("bull_ext", f"상승 200선+{round((k-1)*100)}%과열 x{v}", lambda nm, k=k, v=v: dict(ov=dict(vt_mult=w(ext200(nm, k), v))))
add("bull_volup", "상승 변동성급증 x0.5", lambda nm: dict(ov=dict(vt_mult=w(volup(nm), 0.5))))
add("bull_volup", "상승 변동성급증 x0.67", lambda nm: dict(ov=dict(vt_mult=w(volup(nm), 0.67))))

_FD = pd.DatetimeIndex(sorted(pd.Timestamp(l.strip()) for l in open(f"{lab.D}/fomc_all.txt") if l.strip() and l >= "1994"))
def fomc_eve(nm):
    def f(m):
        idx = m["idx"]; pos = idx.searchsorted(_FD); s = pd.Series(False, index=idx)
        for p in pos:
            if 0 < p < len(idx): s.iloc[p - 1] = True
        return s
    return C(nm, "fomc", f)
add("fomc", "FOMC당일 3배", lambda nm: dict(ov=dict(bull_floor=w(fomc_eve(nm), 3.0, 0.0), reb_floor=w(fomc_eve(nm), 3.0, 0.0))))
add("fomc", "FOMC당일 2배이상", lambda nm: dict(ov=dict(bull_floor=w(fomc_eve(nm), 2.0, 0.0), reb_floor=w(fomc_eve(nm), 2.0, 0.0))))
add("rsi_gate", "RSI 하락장은 12m모멘텀+&금리안정", lambda nm: dict(rsi_ok=nb(nm) | (absm(nm) & ~rcv(nm, 0.75))))
add("rsi_gate", "RSI 하락장은 12m모멘텀+&금리안정1.0", lambda nm: dict(rsi_ok=nb(nm) | (absm(nm) & ~rcv(nm, 1.0))))
