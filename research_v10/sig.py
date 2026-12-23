"""트레이더 기법 신호 라이브러리. 모두 그날 종가까지의 정보만 사용(외부 데이터·거래량은 하루 늦게)."""
import json, numpy as np, pandas as pd
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/macro"
_ext = {}

def ext(t, field="close", adj=False):
    if (t, field, adj) not in _ext:
        r = json.load(open(f"{D}/long_{t}.json"))["chart"]["result"][0]
        ix = pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)
        v = r["indicators"]["adjclose"][0]["adjclose"] if adj else r["indicators"]["quote"][0][field]
        s = pd.Series(v, index=ix, dtype=float).dropna()
        _ext[(t, field, adj)] = s[~s.index.duplicated(keep="last")]
    return _ext[(t, field, adj)]

def align(s, idx, lag=1):
    return s.reindex(s.index.union(idx)).ffill().reindex(idx).shift(lag)

# ---------- 가격 추세
def above_ma(m, n):
    P = m["P"]; return (P > P.rolling(n).mean())

def faber10m(m):
    P = m["P"]; me = P.resample("ME").last(); sma = me.rolling(10).mean()
    sig = (me > sma).astype(float)
    s = sig.reindex(P.index.union(sig.index)).ffill().reindex(P.index)
    # 월말 종가에 판단 -> 그날부터 적용
    return s.fillna(1.0).astype(bool)

def absmom(m, n=252):
    P = m["P"]; c = m["cash"]
    return (P / P.shift(n) - 1) > ((1 + c).rolling(n).apply(np.prod, raw=True) - 1)

def donchian(m, ne=55, nx=20):
    P = m["P"].to_numpy(); hi = pd.Series(P).rolling(ne).max().shift(1).to_numpy(); lo = pd.Series(P).rolling(nx).min().shift(1).to_numpy()
    st = np.zeros(len(P)); on = False
    for i in range(len(P)):
        if not on and P[i] > hi[i]:
            on = True
        elif on and P[i] < lo[i]:
            on = False
        st[i] = on
    return pd.Series(st.astype(bool), index=m["P"].index)

# ---------- 오닐 팔로스루 데이 (거래량 조건은 하루 늦게 앎)
def ftd(m, dd_thr=0.08, gain=0.012, day_min=4):
    P = m["P"].to_numpy(); V = m["dist_v"].reindex(m["P"].index).to_numpy()
    n = len(P); st = np.ones(n, bool)
    up, hi, low, cnt, pend = True, P[0], P[0], 0, False
    for i in range(1, n):
        if pend:                     # 어제 FTD 후보가 거래량 확인(오늘 앎)
            pend = False
            if V[i - 1] > V[i - 2]:
                up, hi = True, P[i]
        if up:
            hi = max(hi, P[i])
            if P[i] < hi * (1 - dd_thr):
                up, low, cnt = False, P[i], 0
        else:
            if P[i] < low:
                low, cnt = P[i], 0
            elif cnt == 0 and P[i] > P[i - 1]:
                cnt = 1
            elif cnt > 0:
                cnt += 1
                if cnt >= day_min and P[i] / P[i - 1] - 1 >= gain and i >= 2:
                    pend = True
        st[i] = up
    return pd.Series(st, index=m["P"].index)

# ---------- 급락·횡보 판별
def wvf(m, n=22):
    P = m["P"]; L = m["L"].where(m["L"] < P, P)
    hc = P.rolling(n).max()
    return (hc - L) / hc * 100

def wvf_spike(m, n=22, bb=20, k=2.0, look=50, pct=0.85):
    w = wvf(m, n)
    up = w.rolling(bb).mean() + k * w.rolling(bb).std()
    return (w >= up) | (w >= pct * w.rolling(look).max())

def er(m, n=20):
    P = m["P"]; return (P - P.shift(n)).abs() / P.diff().abs().rolling(n).sum()

def chop(m, n=14):
    P, H, L = m["P"], m["H"], m["L"]
    pc = P.shift(1)
    tr = pd.concat([H - L, (H - pc).abs(), (L - pc).abs()], axis=1).max(axis=1)
    rng = H.rolling(n).max() - L.rolling(n).min()
    c = 100 * np.log10(tr.rolling(n).sum() / rng) / np.log10(n)
    # 고가·저가 없는 날은 종가 기반(효율지수)으로 대체
    alt = 100 * (1 - er(m, n))
    return c.where((H > L) & rng.gt(0), alt)

def adx(m, n=14):
    P, H, L = m["P"], m["H"], m["L"]
    pc = P.shift(1)
    tr = pd.concat([H - L, (H - pc).abs(), (L - pc).abs()], axis=1).max(axis=1)
    upm, dnm = H.diff(), -L.diff()
    pdm = upm.where((upm > dnm) & (upm > 0), 0.0); ndm = dnm.where((dnm > upm) & (dnm > 0), 0.0)
    a = 1 / n
    atr = tr.ewm(alpha=a, adjust=False).mean()
    pdi = 100 * pdm.ewm(alpha=a, adjust=False).mean() / atr; ndi = 100 * ndm.ewm(alpha=a, adjust=False).mean() / atr
    dx = 100 * (pdi - ndi).abs() / (pdi + ndi)
    return dx.ewm(alpha=a, adjust=False).mean(), pdi, ndi

def crash(m, n=5, thr=-0.10, hold=10):
    P = m["P"]; hit = (P / P.shift(n) - 1) <= thr
    return hit.astype(float).rolling(hold, min_periods=1).max().fillna(0) > 0

# ---------- 매크로 (하루 늦게)
def rate_chg(m, t="%5ETNX", n=126):
    y = align(ext(t), m["idx"]); return y - y.shift(n)

def curve(m):
    return align(ext("%5ETNX"), m["idx"]) - align(ext("%5EIRX"), m["idx"])

def vix(m, t="%5EVIX"):
    return align(ext(t), m["idx"])

def vix_ts(m):
    return align(ext("%5EVIX"), m["idx"]) / align(ext("%5EVIX3M"), m["idx"])

def bond10(m, D_=7.5):
    """10년 국채 일간 수익률: 2002.08 이후 IEF 실제, 그 전은 금리로 합성"""
    y = align(ext("%5ETNX"), m["idx"], lag=0) / 100
    syn = y.shift(1) / 252 - D_ * (y - y.shift(1))
    ief = ext("IEF", adj=True); ief = ief.reindex(ief.index.union(m["idx"])).ffill().reindex(m["idx"]).pct_change()
    out = syn.where(~(m["idx"] > pd.Timestamp("2002-08-01")), ief)
    return out.fillna(m["cash"])

# ---------- 기타
def rsi(P, n):
    d = P.diff(); up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)

def tom(m, before=1, after=3):
    """월말 마지막 before일 ~ 다음 달 첫 after일 보유일(종가 판단 기준: 그 전날 종가에 들어가 있어야 함)"""
    idx = m["idx"]; s = pd.Series(idx.month, index=idx)
    newm = s != s.shift(1)
    pos = np.full(len(idx), np.nan)
    k = np.flatnonzero(newm.to_numpy())
    flag = np.zeros(len(idx), bool)
    for f in k:
        for d in range(-before, after):
            if 0 <= f + d < len(idx):
                flag[f + d] = True
    # 그날 수익을 먹으려면 전날 종가에 보유 -> 하루 앞당김
    return pd.Series(flag, index=idx).shift(-1).fillna(False).astype(bool)

def eq_dd(eq):
    return eq / eq.cummax() - 1
