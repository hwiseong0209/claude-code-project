"""트레이딩 기법 114개: 신호(전날 종가까지) -> 위험회피(off)/위험선호(on)"""
import json, numpy as np, pandas as pd, pickle, os
import lab, sig
E = lab.E; M = lab.markets(); D = lab.D

def ohlcv(nm):
    if nm == "NDX":
        E.LOADER = None; df = E.yq("QQQ")
    else:
        E.LOADER = lab._long; df = E.yq({"IXIC": "%5EIXIC", "SPX": "%5EGSPC"}[nm]); E.LOADER = None
    df = df.reindex(M[nm]["idx"])
    df["close"] = M[nm]["P"]
    bad = ~(df.open > 0) | (df.open == df.close) & (df.high == df.low)
    df.loc[bad, "open"] = df.close.shift(1)[bad]
    df["high"] = df[["high", "open", "close"]].max(axis=1); df["low"] = df[["low", "open", "close"]].min(axis=1)
    df["volume"] = M[nm]["dist_v"].reindex(M[nm]["idx"]).astype(float)
    return df

def sma(x, n): return x.rolling(n).mean()
def ema(x, n): return x.ewm(span=n, adjust=False).mean()
def atr(df, n=14):
    pc = df.close.shift(1)
    tr = pd.concat([df.high - df.low, (df.high - pc).abs(), (df.low - pc).abs()], axis=1).max(axis=1)
    return tr.ewm(alpha=1 / n, adjust=False).mean()
def rsi(x, n): return sig.rsi(x, n)
def held(s, n): return s.astype(float).rolling(n, min_periods=1).max().fillna(0) > 0
def ext_ratio(a, b, idx):
    x = sig.align(sig.ext(a), idx, 0) / sig.align(sig.ext(b), idx, 0); return x
def swings(df, k=2):
    h, l = df.high, df.low
    sh = (h == h.rolling(2 * k + 1, center=True).max())
    sl = (l == l.rolling(2 * k + 1, center=True).min())
    # 확인은 k일 뒤에야 가능 -> k일 늦춤
    lh = h.where(sh).shift(k).ffill(); ll = l.where(sl).shift(k).ffill()
    lh2 = h.where(sh).shift(k).dropna(); ll2 = l.where(sl).shift(k).dropna()
    return lh, ll, lh2, ll2

def psar(df, af0=0.02, afm=0.2):
    H, L = df.high.to_numpy(), df.low.to_numpy(); n = len(H); out = np.zeros(n, bool)
    bull, ep, sar, af = True, H[0], L[0], af0
    for i in range(1, n):
        sar = sar + af * (ep - sar)
        if bull:
            if L[i] < sar: bull, sar, ep, af = False, ep, L[i], af0
            elif H[i] > ep: ep, af = H[i], min(af + af0, afm)
        else:
            if H[i] > sar: bull, sar, ep, af = True, ep, H[i], af0
            elif L[i] < ep: ep, af = L[i], min(af + af0, afm)
        out[i] = not bull
    return pd.Series(out, index=df.index)

def supertrend(df, n=10, k=3.0):
    a = atr(df, n).to_numpy(); C = df.close.to_numpy(); mid = ((df.high + df.low) / 2).to_numpy()
    up, dn = mid - k * a, mid + k * a; n_ = len(C); bear = np.zeros(n_, bool); fu, fd, tr = up[0], dn[0], 1
    for i in range(1, n_):
        fu = max(up[i], fu) if C[i - 1] > fu else up[i]
        fd = min(dn[i], fd) if C[i - 1] < fd else dn[i]
        if tr == 1 and C[i] < fu: tr = -1
        elif tr == -1 and C[i] > fd: tr = 1
        bear[i] = tr == -1
    return pd.Series(bear, index=df.index)

def build(nm):
    m = M[nm]; df = ohlcv(nm); P, H, L, O, V = df.close, df.high, df.low, df.open, df.volume; idx = df.index
    r = P.pct_change(); s20, s50, s100, s150, s200 = sma(P, 20), sma(P, 50), sma(P, 100), sma(P, 150), sma(P, 200)
    bull = P > sma(P, 250); up200 = P > s200
    T = {}
    def add(name, kind, s): T[name] = (kind, s.reindex(idx).fillna(False).astype(bool))
    # ---------------- 추세 30
    add("데드크로스(50<200)", "off", s50 < s200)
    add("골든크로스 20일내", "on", (s50 > s200) & held((s50 > s200) & (s50.shift(1) <= s200.shift(1)), 20))
    add("마티 슈워츠 10일EMA 아래", "off", P < ema(P, 10))
    add("200일선 하락중", "off", s200 < s200.shift(20))
    lo52, hi52 = P.rolling(252).min(), P.rolling(252).max()
    add("미너비니 추세템플릿", "on", (P > s50) & (s50 > s150) & (s150 > s200) & (s200 > s200.shift(21)) & (P >= 1.25 * lo52) & (P >= 0.75 * hi52))
    add("와인스타인 4단계", "off", (P < s150) & (s150 < s150.shift(10)))
    add("와인스타인 2단계", "on", (P > s150) & (s150 > s150.shift(10)))
    tk = (H.rolling(9).max() + L.rolling(9).min()) / 2; kj = (H.rolling(26).max() + L.rolling(26).min()) / 2
    sa = ((tk + kj) / 2).shift(26); sb = ((H.rolling(52).max() + L.rolling(52).min()) / 2).shift(26)
    add("일목 구름 아래", "off", P < np.minimum(sa, sb))
    add("일목 전환<기준", "off", tk < kj)
    add("파라볼릭 SAR 하락", "off", psar(df))
    add("슈퍼트렌드 하락", "off", supertrend(df))
    macd = ema(P, 12) - ema(P, 26); msig = ema(macd, 9)
    add("MACD 0아래 데드", "off", (macd < msig) & (macd < 0))
    add("MACD 0아래 골든 5일내", "on", (macd < 0) & held((macd > msig) & (macd.shift(1) <= msig.shift(1)), 5))
    trix = ema(ema(ema(P, 15), 15), 15).pct_change()
    add("TRIX 음수", "off", trix < 0)
    au = 100 * (25 - (25 - H.rolling(26).apply(np.argmax, raw=True))) / 25; ad = 100 * (25 - (25 - L.rolling(26).apply(np.argmin, raw=True))) / 25
    add("아룬 하락", "off", (ad > 70) & (au < 30))
    pc = P.shift(1); tr = pd.concat([H - L, (H - pc).abs(), (L - pc).abs()], axis=1).max(axis=1)
    vmp, vmm = (H - L.shift(1)).abs().rolling(14).sum(), (L - H.shift(1)).abs().rolling(14).sum()
    add("볼텍스 하락", "off", vmm > vmp)
    hac = (O + H + L + P) / 4; hao = ((O.shift(1) + P.shift(1)) / 2).ewm(alpha=0.5, adjust=False).mean()
    add("하이킨아시 3연속 음봉", "off", ((hac < hao).astype(int).rolling(3).sum() == 3))
    roc = lambda n: P.pct_change(n) * 100
    kst = sma(roc(10), 10) + 2 * sma(roc(15), 10) + 3 * sma(roc(20), 10) + 4 * sma(roc(30), 15)
    add("KST(프링) 하락", "off", kst < sma(kst, 9))
    me = P.resample("ME").last(); cop = (me.pct_change(14) + me.pct_change(11)).rolling(10, win_type=None).mean() * 100
    cbuy = ((cop < 0) & (cop > cop.shift(1))).astype(float); cbuy = cbuy.reindex(idx.union(cbuy.index)).ffill().reindex(idx).fillna(0) > 0
    add("코폭 곡선 바닥 반전", "on", cbuy)
    e13 = ema(P, 13); hist = macd - msig
    add("엘더 임펄스 빨강", "off", (e13 < e13.shift(1)) & (hist < hist.shift(1)))
    force = (r * V).ewm(span=2, adjust=False).mean()
    add("엘더 삼중창 매수", "on", (ema(P, 130) > ema(P, 130).shift(5)) & (force < 0))
    wma = lambda x, n: x.rolling(n).apply(lambda a: np.dot(a, np.arange(1, n + 1)) / (n * (n + 1) / 2), raw=True)
    hma = wma(2 * wma(P, 27) - wma(P, 55), 7)
    add("헐 이동평균 하락", "off", hma < hma.shift(1))
    er10 = sig.er(m, 10).reindex(idx); sc = (er10 * (2 / 3 - 2 / 31) + 2 / 31) ** 2
    kv = P.to_numpy().copy(); pv = P.to_numpy(); scv = sc.fillna(0).to_numpy()
    for i in range(1, len(kv)): kv[i] = kv[i - 1] + scv[i] * (pv[i] - kv[i - 1])
    kama = pd.Series(kv, index=idx)
    add("카우프만 적응이평 하락", "off", kama < kama.shift(5))
    x = np.arange(50); xm = x - x.mean()
    slope = P.rolling(50).apply(lambda a: np.dot(xm, a) / np.dot(xm, xm), raw=True)
    add("50일 회귀기울기 음수", "off", slope < 0)
    add("터틀 55일 신고가", "on", P >= P.rolling(55).max())
    add("다바스 52주 신고가", "on", P >= hi52)
    djt = sig.align(sig.ext("%5EDJT"), idx, 0)
    add("다우이론 운송주 불일치", "off", (djt < sma(djt, 200)) & up200)
    add("다우이론 동반 하락", "off", (djt < sma(djt, 200)) & ~up200)
    add("오닐 50일선 이탈", "off", P < s50)
    lh, ll, _, _ = swings(df, 3)
    add("고점·저점 낮아짐", "off", (lh < lh.shift(1).where(lh != lh.shift(1)).ffill()) & (ll < ll.shift(1).where(ll != ll.shift(1)).ffill()))
    # ---------------- 오실레이터 24
    r14, r2 = rsi(P, 14), rsi(P, 2)
    add("RSI14 과매수 75", "off", r14 > 75)
    add("코너스 누적RSI2", "on", ((r2 + r2.shift(1)) < 35) & up200)
    k14 = 100 * (P - L.rolling(14).min()) / (H.rolling(14).max() - L.rolling(14).min())
    add("스토캐스틱 과매도(상승장)", "on", (k14 < 20) & up200)
    add("윌리엄스 %R 과매도(상승장)", "on", (k14 < 10) & up200)
    tp = (H + L + P) / 3; cci = (tp - sma(tp, 20)) / (0.015 * tp.rolling(20).apply(lambda a: np.mean(np.abs(a - a.mean())), raw=True))
    add("CCI -150 (상승장)", "on", (cci < -150) & up200)
    sd20 = P.rolling(20).std()
    add("볼린저 하단 (상승장)", "on", (P < s20 - 2 * sd20) & up200)
    add("볼린저 상단 2.5 과열", "off", P > s20 + 2.5 * sd20)
    bbw = 4 * sd20 / s20
    add("스퀴즈 후 상방돌파(카터)", "on", held(bbw <= bbw.rolling(120).quantile(0.1), 10) & (P >= P.rolling(20).max()))
    a20 = atr(df, 20)
    add("켈트너 하단 이탈", "off", P < ema(P, 20) - 2 * a20)
    mf = tp * V; pmf = mf.where(tp > tp.shift(1), 0).rolling(14).sum(); nmf = mf.where(tp < tp.shift(1), 0).rolling(14).sum()
    mfi = 100 - 100 / (1 + pmf / nmf)
    add("MFI 과매수 80", "off", mfi > 80)
    dd14 = 100 * (P / P.rolling(14).max() - 1); ulcer = np.sqrt((dd14 ** 2).rolling(14).mean())
    add("얼서 지수 높음", "off", ulcer > ulcer.rolling(252).quantile(0.8))
    add("20일 Z점수 -2 (상승장)", "on", ((P - s20) / sd20 < -2) & up200)
    add("코너스 3일 하락(상승장)", "on", (P < P.shift(1)) & (P.shift(1) < P.shift(2)) & (P.shift(2) < P.shift(3)) & up200)
    ibs = (P - L) / (H - L)
    add("IBS 0.2 이하(상승장)", "on", (ibs < 0.2) & up200)
    add("IBS 0.9 이상", "off", ibs > 0.9)
    rng = H - L
    add("크래블 NR7(상승추세)", "on", (rng <= rng.rolling(7).min()) & (P > s50))
    add("인사이드데이(상승추세)", "on", (H < H.shift(1)) & (L > L.shift(1)) & (P > s50))
    add("갭하락 시가(상승장)", "on", (O < P.shift(1) * 0.99) & up200)
    add("바깥봉 하락반전", "off", (H > H.shift(1)) & (L < L.shift(1)) & (P < L.shift(1)))
    add("키 리버설 매수", "on", (L < L.shift(1).rolling(20).min()) & (P > P.shift(1)))
    add("RSI 약세 다이버전스", "off", (P >= P.rolling(50).max()) & (r14 < r14.rolling(50).max() - 10))
    add("RSI 강세 다이버전스", "on", (P <= P.rolling(50).min()) & (r14 > r14.rolling(50).min() + 10))
    add("20일선 +6% 과열", "off", P > 1.06 * s20)
    # ---------------- 거래량·와이코프 12
    obv = (np.sign(P.diff()).fillna(0) * V).cumsum()
    add("OBV 약세 다이버전스", "off", (P >= P.rolling(50).max()) & (obv < obv.rolling(50).max()))
    add("OBV 50일선 아래", "off", obv < sma(obv, 50))
    clv = ((P - L) - (H - P)) / (H - L).replace(0, np.nan)
    cmf = (clv * V).rolling(20).sum() / V.rolling(20).sum()
    add("체이킨 자금흐름 음수", "off", cmf < -0.1)
    adl = (clv.fillna(0) * V).cumsum()
    add("A/D선 50일선 아래", "off", adl < sma(adl, 50))
    va = sma(V, 50)
    add("와이코프 투매 클라이맥스", "on", held((V > 1.5 * va) & (r < -0.02) & (P <= 1.10 * lo52), 5))
    add("저거래량 눌림(상승추세)", "on", (P > s50) & (P < P.shift(3)) & (V < 0.8 * va))
    acc = ((r >= 0.002) & (V > V.shift(1))).astype(float).rolling(25).sum()
    add("오닐 매집일 6+", "on", acc >= 6)
    add("엘더 포스지수 음수", "off", (r * V).ewm(span=13, adjust=False).mean() < 0)
    vwap20 = (tp * V).rolling(20).sum() / V.rolling(20).sum()
    add("20일 VWAP 아래", "off", P < vwap20)
    pos = np.arange(len(P)); hi_i = pd.Series(pos, index=idx).where(P >= hi52).ffill()
    cv = (tp * V).cumsum(); cvv = V.cumsum()
    hii = hi_i.fillna(0).astype(int).to_numpy()
    avwap = (cv.to_numpy() - np.r_[0, cv.to_numpy()][hii]) / (cvv.to_numpy() - np.r_[0, cvv.to_numpy()][hii])
    add("섀넌 앵커VWAP(52주고점) 아래", "off", pd.Series(P.to_numpy() < avwap, index=idx))
    lo60, hi60 = L.rolling(60).min().shift(1), H.rolling(60).max().shift(1)
    add("와이코프 스프링", "on", held((L < lo60) & (P > lo60), 3))
    add("와이코프 업스러스트", "off", held((H > hi60) & (P < hi60), 3))
    # ---------------- 스마트머니(SMC) 12
    fvgb = L > H.shift(2); fvgs = H < L.shift(2)
    add("FVG 상승(5일내, 갭 위 유지)", "on", held(fvgb, 5) & (P > H.shift(2).where(fvgb).ffill()))
    add("FVG 하락(5일내, 갭 아래)", "off", held(fvgs, 5) & (P < L.shift(2).where(fvgs).ffill()))
    add("BOS 상승(직전 고점 돌파)", "on", P > lh)
    add("BOS 하락(직전 저점 이탈)", "off", P < ll)
    lhs = lh.where(lh != lh.shift(1)).ffill(); prev_lh = lh.where(lh != lh.shift(1)).shift(1).ffill()
    downstruct = lhs < prev_lh
    add("CHoCH 상승(하락구조 첫 돌파)", "on", held(downstruct.shift(1).fillna(False).astype(bool) & (P > lh), 10))
    lls = ll.where(ll != ll.shift(1)).ffill(); prev_ll = ll.where(ll != ll.shift(1)).shift(1).ffill()
    upstruct = lls > prev_ll
    add("CHoCH 하락(상승구조 첫 이탈)", "off", held(upstruct.shift(1).fillna(False).astype(bool) & (P < ll), 10))
    bos_up = (P > lh) & ~(P.shift(1) > lh.shift(1))
    dn_c = P < O; ob_hi = H.where(dn_c).ffill(); ob_lo = L.where(dn_c).ffill()
    obz_hi = ob_hi.shift(1).where(bos_up).ffill(); obz_lo = ob_lo.shift(1).where(bos_up).ffill()
    add("오더블록 상승 재방문", "on", held(bos_up, 30) & (L <= obz_hi) & (P >= obz_lo))
    bos_dn = (P < ll) & ~(P.shift(1) < ll.shift(1))
    up_c = P > O; obs_hi = H.where(up_c).ffill().shift(1).where(bos_dn).ffill(); obs_lo = L.where(up_c).ffill().shift(1).where(bos_dn).ffill()
    add("오더블록 하락 재방문", "off", held(bos_dn, 30) & (H >= obs_lo) & (P <= obs_hi))
    add("유동성 스윕 저점(20일)", "on", held((L < L.shift(1).rolling(20).min()) & (P > L.shift(1).rolling(20).min()), 3))
    add("유동성 스윕 고점(20일)", "off", held((H > H.shift(1).rolling(20).max()) & (P < H.shift(1).rolling(20).max()), 3))
    h126, l126 = H.rolling(126).max(), L.rolling(126).min(); zone = (P - l126) / (h126 - l126)
    add("프리미엄 구간(6개월 상단25%)", "off", zone > 0.75)
    add("디스카운트 구간(상승장)", "on", (zone < 0.25) & bull)
    # ---------------- 변동성 체제 10
    vix = sig.align(sig.ext("%5EVIX"), idx, 0)
    add("VIX 30 초과", "off", vix > 30)
    add("VIX 급등 후 진정", "on", held(vix > 1.2 * sma(vix, 10), 10) & (vix < sma(vix, 10)))
    add("VIX 안일함(1년 10%)", "off", vix < vix.rolling(252).quantile(0.1))
    vvix = sig.align(sig.ext("%5EVVIX"), idx, 0)
    add("VVIX 115 초과", "off", vvix > 115)
    skew = sig.align(sig.ext("%5ESKEW"), idx, 0)
    add("SKEW 140 초과", "off", skew > 140)
    r10 = P.pct_change(10); vr = (r10.rolling(100).var() / (10 * r.rolling(100).var()))
    hurst = 0.5 + 0.5 * np.log10(vr)
    add("허스트 추세+하락", "off", (hurst > 0.55) & (P < s100))
    add("분산비 평균회귀 체제", "on", vr < 0.8)
    add("자기상관 음수(평균회귀)", "on", r.rolling(60).apply(lambda a: pd.Series(a).autocorr(), raw=True) < -0.1)
    add("ATR 급팽창", "off", atr(df, 14) > 1.5 * atr(df, 100))
    v20 = r.rolling(20).std(); vov = v20.rolling(60).std() / v20.rolling(60).mean()
    add("변동성의 변동성 높음", "off", vov > vov.rolling(252).quantile(0.8))
    # ---------------- 시장 간 13
    def rat_below(a, b, n=50):
        x = ext_ratio(a, b, idx); return x < sma(x, n)
    add("신용(HYG/LQD) 약세", "off", rat_below("HYG", "LQD"))
    add("구리/금 약세", "off", rat_below("HG%3DF", "GC%3DF", 100))
    dxy = sig.align(sig.ext("DX-Y.NYB"), idx, 0)
    add("달러 3개월 +5% 급등", "off", dxy.pct_change(63) > 0.05)
    oil = sig.align(sig.ext("CL%3DF"), idx, 0)
    add("유가 6개월 +50% 쇼크", "off", oil.pct_change(126) > 0.5)
    add("소형주 상대약세(RUT/SPX)", "off", rat_below("%5ERUT", "%5EGSPC"))
    add("동일가중 상대약세(RSP/SPY)", "off", rat_below("RSP", "SPY"))
    x = ext_ratio("SOXX", "QQQ", idx); add("반도체 주도(SOXX/QQQ)", "on", x > sma(x, 50))
    xx = ext_ratio("XLU", "XLY", idx); add("경기방어 순환(XLU/XLY)", "off", xx > sma(xx, 50))
    ief = sig.align(sig.ext("IEF", adj=True), idx, 0).pct_change()
    add("주식·채권 동반(상관+)", "off", r.rolling(60).corr(ief) > 0.3)
    gold = sig.align(sig.ext("GC%3DF"), idx, 0)
    add("금 3개월 +10%", "off", gold.pct_change(63) > 0.10)
    irx = sig.align(sig.ext("%5EIRX"), idx, 0)
    add("연준 급격한 인하(6개월 -1%p)", "off", (irx - irx.shift(126)) < -1.0)
    curve = sig.align(sig.ext("%5ETNX"), idx, 0) - irx
    add("역전 후 가파른 정상화", "off", (curve.rolling(252).min() < 0) & (curve - curve.shift(63) > 0.5))
    fvx = sig.align(sig.ext("%5EFVX"), idx, 0)
    add("5년금리 1개월 +0.5%p", "off", (fvx - fvx.shift(21)) > 0.5)
    # ---------------- 위험관리 4
    add("샹들리에 청산(3ATR)", "off", P < P.rolling(22).max() - 3 * atr(df, 22))
    add("지수 조정(52주고점 -10%)", "off", P < 0.9 * hi52)
    add("5일 연속 하락(반등기대)", "on", (r < 0).astype(int).rolling(5).sum() == 5)
    add("상승장 +2% 강세일 추종", "on", (r > 0.02) & bull)
    # 하루 늦게 (오늘 종가 신호는 다음 날 주문에)
    out = {k: (kind, s.shift(1).fillna(False).astype(bool)) for k, (kind, s) in T.items()}
    # ---------------- 계절성 9 (미리 아는 날짜: 늦추지 않음, 그날 수익을 먹도록 전날 표시)
    def eve(flag): return flag.shift(-1).fillna(False).astype(bool)
    dates = pd.Series(idx, index=idx)
    nxt = dates.shift(-1); gap = (nxt - dates).dt.days
    pre_h = (gap > 1) & ~((dates.dt.weekday == 4) & (gap == 3))
    out["휴장 전날"] = ("cal_on", eve(pre_h.fillna(False)))
    mo, dy = idx.month, idx.day
    santa = pd.Series(((mo == 12) & (dy >= 24)) | ((mo == 1) & (dy <= 3)), index=idx)
    out["산타랠리"] = ("cal_on", eve(santa))
    out["대선 전해(3년차)"] = ("cal_vt", pd.Series((idx.year % 4) == 3, index=idx))
    out["중간선거해 5~9월"] = ("cal_off", pd.Series(((idx.year % 4) == 2) & (mo >= 5) & (mo <= 9), index=idx))
    out["월요일"] = ("cal_off", eve(pd.Series(idx.weekday == 0, index=idx)))
    wk = idx.to_period("W-FRI"); third_fri = pd.Series([(d.day >= 15) & (d.day <= 21) for d in (idx + pd.offsets.Week(weekday=4) * 0)], index=idx)
    fri = pd.Series(idx, index=idx).apply(lambda d: d + pd.Timedelta(days=(4 - d.weekday()) % 7))
    opex = fri.apply(lambda d: 15 <= d.day <= 21)
    out["옵션만기 주간"] = ("cal_on", eve(opex))
    out["옵션만기 다음 주"] = ("cal_off", eve(opex.shift(5).fillna(False).astype(bool)))
    jan = P.resample("ME").last().pct_change(); janneg = pd.Series(False, index=idx)
    for y in sorted(set(idx.year)):
        j = jan[(jan.index.year == y) & (jan.index.month == 1)]
        if len(j) and j.iloc[0] < 0:
            janneg[(idx.year == y) & (idx.month >= 2)] = True
    out["1월 지표 음수(2~12월)"] = ("cal_off", janneg)
    qe = pd.Series(idx.month.isin([3, 6, 9, 12]), index=idx) & (pd.Series(idx.month, index=idx) != pd.Series(idx.month, index=idx).shift(-3))
    out["분기말 3일"] = ("cal_on", eve(qe.fillna(False)))
    return out

def signals():
    f = f"{D}/sig100.pkl"
    if os.path.exists(f):
        return pickle.load(open(f, "rb"))
    S = {nm: build(nm) for nm in ("NDX", "IXIC", "SPX")}
    pickle.dump(S, open(f, "wb")); return S

if __name__ == "__main__":
    import time; t = time.time(); S = signals()
    print(len(S["NDX"]), "기법", round(time.time() - t), "초")
    for nm in S:
        print(nm, {k: round(v[1].mean(), 2) for k, v in list(S[nm].items())[:8]})
    bad = [k for k in S["NDX"] if S["NDX"][k][1].mean() in (0.0, 1.0)]
    print("항상 0/1인 신호(NDX):", bad)
