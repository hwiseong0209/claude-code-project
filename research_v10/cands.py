import numpy as np, pandas as pd, functools
import lab, sig
E = lab.E
M = lab.markets()
_c = {}
def C(nm, key, f):
    if (nm, key) not in _c:
        _c[(nm, key)] = f(M[nm])
    return _c[(nm, key)]

BASE_EQ = {nm: E.run(M[nm], **lab.PARAMS)[0] for nm in M}
def bear(nm): return C(nm, "bear", lambda m: m["P"] < m["P"].rolling(250).mean())
def ftd(nm): return C(nm, "ftd", sig.ftd)
def adxs(nm): return C(nm, "adx", sig.adx)
def strong_dn(nm, t=25):
    a, p, n = adxs(nm); return (a > t) & (n > p)
def chopv(nm): return C(nm, "chop", sig.chop)
def erv(nm): return C(nm, "er", sig.er)
def wspike(nm, hold=10): return C(nm, f"wsp{hold}", lambda m: sig.wvf_spike(m).astype(float).rolling(hold, min_periods=1).max().fillna(0) > 0)
def crash(nm, n=5, thr=-0.10, hold=10): return C(nm, f"cr{n}{thr}{hold}", lambda m: sig.crash(m, n, thr, hold))
def ratechg(nm): return C(nm, "rc", sig.rate_chg)
def curvev(nm): return C(nm, "curve", sig.curve)
def faber(nm): return C(nm, "faber", sig.faber10m)
def absm(nm): return C(nm, "absm", sig.absmom)
def vixv(nm): return C(nm, "vix", sig.vix)
def vts(nm): return C(nm, "vts", sig.vix_ts)
def bond(nm): return C(nm, "bond", sig.bond10)
def ma(nm, n): return C(nm, f"ma{n}", lambda m: sig.above_ma(m, n))
def distcnt(nm):
    def f(m):
        dc, dv = m["dist_c"].reindex(m["idx"]), m["dist_v"].reindex(m["idx"])
        return ((dc.pct_change() <= -0.002) & (dv > dv.shift(1))).astype(float).rolling(25).sum().shift(1)
    return C(nm, "dcnt", f)
def rsi2state(nm, thr=10):
    def f(m):
        P = m["P"]; r2 = sig.rsi(P, 2).to_numpy(); ma5 = P.rolling(5).mean().to_numpy(); up = (P > P.rolling(200).mean()).to_numpy()
        st = np.zeros(len(P), bool); on = False
        for i in range(len(P)):
            if on and P.iloc[i] > ma5[i]: on = False
            if not on and up[i] and r2[i] < thr: on = True
            st[i] = on
        return pd.Series(st, index=P.index)
    return C(nm, f"rsi2{thr}", f)
def tomv(nm): return C(nm, "tom", sig.tom)
def eqctl(nm, dd_on=-0.30, dd_off=-0.15):
    e = BASE_EQ[nm]; dd = (e / e.cummax() - 1).to_numpy(); st = np.zeros(len(dd), bool); on = False
    for i in range(len(dd)):
        if not on and dd[i] <= dd_on: on = True
        elif on and dd[i] >= dd_off: on = False
        st[i] = on
    return pd.Series(st, index=e.index).shift(1).fillna(False).astype(bool)
def eqma(nm, n=100):
    e = BASE_EQ[nm]; return (e < e.rolling(n).mean()).shift(1).fillna(False).astype(bool)

def w(cond, a, b=1.0):     # cond이면 a, 아니면 b
    return pd.Series(np.where(cond.fillna(False).to_numpy().astype(bool), a, b), index=cond.index)

CANDS = {
 # ---- 하락장 반등 롱
 "R1 반등: 오닐 FTD 확인 후만": lambda nm: dict(ov=dict(reb_mult=w(ftd(nm), 1.0, 0.0))),
 "R2 반등: FTD 전엔 절반": lambda nm: dict(ov=dict(reb_mult=w(ftd(nm), 1.0, 0.5))),
 "R3 반등: 와일더 강한 하락추세(ADX>25)면 0": lambda nm: dict(ov=dict(reb_mult=w(strong_dn(nm, 25), 0.0))),
 "R4 반등: ADX>30 하락이면 0": lambda nm: dict(ov=dict(reb_mult=w(strong_dn(nm, 30), 0.0))),
 "R5 반등: 횡보(초피니스>55)일 때만": lambda nm: dict(ov=dict(reb_mult=w(chopv(nm) > 55, 1.0, 0.0))),
 "R6 반등: 카우프만 효율>0.4 하락이면 0": lambda nm: dict(ov=dict(reb_mult=w((erv(nm) > 0.4) & (M[nm]["P"].diff(20) < 0), 0.0))),
 "R7 반등: 윌리엄스 VIX Fix 투매 뒤 10일만": lambda nm: dict(ov=dict(reb_mult=w(wspike(nm), 1.0, 0.0))),
 "R8 반등: 투매 아니면 절반": lambda nm: dict(ov=dict(reb_mult=w(wspike(nm), 1.0, 0.5))),
 "R9 반등: 5일 -10% 급락 후 10일 0": lambda nm: dict(ov=dict(reb_mult=w(crash(nm), 0.0))),
 "R10 반등: 금리 6개월 +1%p 급등이면 0 (츠바이크)": lambda nm: dict(ov=dict(reb_mult=w(ratechg(nm) > 1.0, 0.0))),
 "R11 반등: 장단기 역전 1년 내면 0": lambda nm: dict(ov=dict(reb_mult=w((curvev(nm) < 0).astype(float).rolling(252, min_periods=1).max() > 0, 0.0))),
 "R12 반등: 12개월 모멘텀 음수면 절반 (안토나치)": lambda nm: dict(ov=dict(reb_mult=w(~absm(nm), 0.5))),
 "R13 반등: 파버 10개월선 아래면 절반": lambda nm: dict(ov=dict(reb_mult=w(~faber(nm), 0.5))),
 "R14 반등: VIX 기간구조 역전이면 0": lambda nm: dict(ov=dict(reb_mult=w(vts(nm) > 1.0, 0.0))),
 # ---- 상승장
 "B1 상승: 금리 6개월 +1%p 급등이면 절반": lambda nm: dict(ov=dict(vt_mult=w(ratechg(nm) > 1.0, 0.5))),
 "B2 상승: 장단기 역전이면 2/3": lambda nm: dict(ov=dict(vt_mult=w(curvev(nm) < 0, 0.67))),
 "B3 상승: 분배일 6개+면 2/3 (오닐)": lambda nm: dict(ov=dict(vt_mult=w(distcnt(nm) >= 6, 0.67))),
 "B4 상승: 횡보면 2/3, 추세 강하면 1.2배": lambda nm: dict(ov=dict(vt_mult=pd.Series(np.where(erv(nm) < 0.15, 0.67, np.where(erv(nm) > 0.4, 1.2, 1.0)), index=M[nm]["idx"]))),
 "B5 상승: 50일선 아래면 절반": lambda nm: dict(ov=dict(vt_mult=w(~ma(nm, 50), 0.5))),
 "B6 상승: 파버 10개월선 아래면 절반": lambda nm: dict(ov=dict(vt_mult=w(~faber(nm), 0.5))),
 "B7 상승: VIX 기간구조 역전이면 절반": lambda nm: dict(ov=dict(vt_mult=w(vts(nm) > 1.0, 0.5))),
 "B8 상승: FTD 상승+50일선 위면 1.3배 (공격)": lambda nm: dict(ov=dict(vt_mult=w(ftd(nm) & ma(nm, 50), 1.3))),
 "B9 상승: 월말·월초 3배 (계절)": lambda nm: dict(ov=dict(bull_floor=w(tomv(nm) & ~bear(nm), 3.0, 0.0))),
 "B10 상승: 코너스 RSI2<10 눌림 3배": lambda nm: dict(ov=dict(bull_floor=w(rsi2state(nm) & ~bear(nm), 3.0, 0.0))),
 "B11 상승: 5~10월 0.75배 (할로윈)": lambda nm: dict(ov=dict(vt_mult=pd.Series(np.where(M[nm]["idx"].month.isin([5, 6, 7, 8, 9, 10]), 0.75, 1.0), index=M[nm]["idx"]))),
 "B12 상승: 변동성 목표 70% (공격)": lambda nm: dict(vt=0.7),
 # ---- 숏
 "S1 숏: FTD 상승 확인 중엔 금지": lambda nm: dict(ov=dict(short_ok=~ftd(nm))),
 "S2 숏: ADX 하락추세 확인 때만": lambda nm: dict(ov=dict(short_ok=strong_dn(nm, 20))),
 "S3 숏 추가: 200일선 아래+50<200+55일 신저가 -0.5": lambda nm: dict(ov=dict(short_add=w((~ma(nm, 200)) & (M[nm]["P"].rolling(50).mean() < M[nm]["P"].rolling(200).mean()) & (M[nm]["P"] <= M[nm]["P"].rolling(55).min()).astype(float).rolling(20, min_periods=1).max().astype(bool), -0.5, 0.0))),
 "S4 숏 끔": lambda nm: dict(short=False),
 # ---- RSI 모듈
 "M1 RSI매수: 상승장만": lambda nm: dict(rsi_bull_only=True),
 "M2 RSI매수: 급락 직후 금지": lambda nm: dict(rsi_ok=~crash(nm)),
 "M3 RSI매수: 투매(VIX Fix) 때만": lambda nm: dict(rsi_ok=wspike(nm)),
 "M4 RSI매수: 하락장이면 FTD 후만": lambda nm: dict(rsi_ok=(~bear(nm)) | ftd(nm)),
 # ---- 전체
 "G1 계좌 낙폭 -30%면 절반 (-15% 회복까지)": lambda nm: dict(ov=dict(mult=w(eqctl(nm), 0.5))),
 "G2 계좌 곡선 100일선 아래면 절반 (세이코타)": lambda nm: dict(ov=dict(mult=w(eqma(nm), 0.5))),
 "G3 급락 후 10일 최대 1배": lambda nm: dict(ov=dict(cap=w(crash(nm), 1.0, 3.0))),
 "G4 노는 현금 10년 국채": lambda nm: dict(cash_r=bond(nm)),
 "G5 노는 현금 국채(하락장일 때만)": lambda nm: dict(cash_r=bond(nm).where(bear(nm), M[nm]["cash"])),
 "G6 금리 급등이면 전체 절반": lambda nm: dict(ov=dict(mult=w(ratechg(nm) > 1.0, 0.5))),
}
