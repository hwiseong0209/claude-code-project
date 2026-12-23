"""최종 전략 검증용 범용 엔진 (독립 재구현).
시장 데이터만 바꿔 끼우면 나스닥(QQQ), 나스닥 종합(^IXIC, 1994~), S&P500(SPY)에 같은 규칙을 적용.

규칙(기본값)
 상승장(종가 >= MA250): 레버리지 = vt / 20일 변동성, 최대 3
 하락장: 반등 롱 = 3 * (99 - 10일 이격도) / (99 - floor), 0~3
 숏: 하락장 & 분배일(25일 중 6일, -0.2% & 거래량 증가) & 이격도 >= 100 -> -1, 정리: 허가 해제 / 이격도 < 95 / 20일
 RSI 모듈: RSI14 <= 30 종가에 3배 상품 2회 분할(모듈 자금 alloc의 절반씩),
          매도: 평균단가 +tp 장중 지정가 / 이익 +3% 이상에서 5일선 장중 터치 시 70% / 남은 30%: 10일선 돌파 후 이격도>=105였으면 고점-2, 아니면 10일선 장중 터치,
                10일선 못 뚫고 5일선 아래 마감 + 이익이면 정리
 실행: 판단한 날 종가(LOC). 합계 레버리지 최대 3, 숏 중에는 남은 현금까지만 RSI 매수.
현실성 옵션: fee(레버리지 1단위 변경당), cash_interest(놀고 있는 현금 이자), noise(마감 직전 가격 오차 표준편차),
            dist_lag(오늘 거래량은 마감 후에야 알 수 있음 -> 분배일 하루 늦게 반영), lag_all(모든 판단 하루 늦게)
"""
import json
import os

import numpy as np
import pandas as pd

ROOT = "/home/user/quant"
Y = os.path.join(ROOT, "data", "raw", "yahoo")


LOADER = None      # 실시간용: LOADER(t) -> 야후 chart JSON(dict)


def yq(t):
    raw = LOADER(t) if LOADER else json.load(open(os.path.join(Y, f"{t}.json")))
    r = raw["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    ix = pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)
    df = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close", "volume")}, index=ix)
    adj = r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]
    df["adj"] = adj
    df = df.dropna(subset=["close"])
    df = df[~df.index.duplicated(keep="last")]
    f = (df.adj / df.close).fillna(1.0)
    for k in ("open", "high", "low"):
        df[k] = df[k] * f
    df["close"] = df["adj"]
    return df


def cash_series(idx):
    if LOADER:
        irx = yq("%5EIRX")["close"]
    else:
        irx = pd.read_parquet(os.path.join(ROOT, "data", "yahoo_IRX_1d.parquet"))["close"]
    irx.index = pd.to_datetime(irx.index)
    if irx.index.tz is not None:
        irx.index = irx.index.tz_localize(None)
    c = (irx / 100 / 252).reindex(idx.union(irx.index)).ffill().reindex(idx)
    return c.fillna(0.05 / 252)


def lev_real(t, idx, base_r, k, cash):
    """실제 레버리지/인버스 ETF 수익률, 없는 기간은 합성"""
    syn = k * base_r - (k - 1) * cash - (0.0095 / 252 if k > 0 else (0.0095 + 0.005 * abs(k)) / 252)
    if k < 0:
        syn = k * base_r + cash - (0.0095 + 0.005 * abs(k)) / 252
    if t is None:
        return syn
    s = yq(t)["close"].reindex(idx)
    real = s.pct_change()
    first = s.first_valid_index()
    return real.where(real.notna() & (idx > first), syn)


def market(name):
    """반환: dict(idx, P, H, L, r1, r2, r3, ri, hi3_ratio, dist_c, dist_v, cash)"""
    if name == "NDX":            # QQQ 1999~
        base = yq("QQQ")
        comp = yq("%5EIXIC")
        names = ("QLD", "TQQQ", "PSQ")
    elif name == "IXIC":         # 나스닥 종합지수 1993~ (레버리지 전부 합성)
        base = yq("%5EIXIC")
        comp = base
        names = (None, None, None)
    elif name == "SPX":          # SPY 1993~
        base = yq("SPY")
        comp = yq("%5EGSPC")
        names = ("SSO", "UPRO", "SH")
    else:
        raise ValueError(name)
    idx = base.index
    cash = cash_series(idx)
    r1 = base.close.pct_change().fillna(0)
    r2 = lev_real(names[0], idx, r1, 2, cash).fillna(0)
    r3 = lev_real(names[1], idx, r1, 3, cash).fillna(0)
    ri = lev_real(names[2], idx, r1, -1, cash).fillna(0)
    # 3배 상품 장중 고가/종가 비율: 실제 있으면 실제, 없으면 지수 고가로 계산
    prevc = base.close.shift(1)
    syn_hi = (1 + 3 * (base.high / prevc - 1)) / (1 + 3 * (base.close / prevc - 1))
    syn_lo = (1 + 3 * (base.low / prevc - 1)) / (1 + 3 * (base.close / prevc - 1))
    hi3, lo3 = syn_hi, syn_lo
    if names[1]:
        t3 = yq(names[1]).reindex(idx)
        hi3 = (t3.high / t3.close).where(t3.close.notna(), syn_hi)
        lo3 = (t3.low / t3.close).where(t3.close.notna(), syn_lo)
    cc = comp.reindex(idx)
    return dict(name=name, idx=idx, P=base.close, H=base.high, L=base.low, r1=r1, r2=r2, r3=r3, ri=ri,
                hi3=hi3.fillna(1.0).clip(lower=1.0), lo3=lo3.fillna(1.0).clip(upper=1.0),
                dist_c=cc.close, dist_v=cc.volume, cash=cash)


DEFAULT = dict(vt=0.6, ma=250, floor=90.0, top=99.0, short=True, dist_k=6, dist_win=25, dist_thr=0.002, E=100.0, X=95.0,
               tstop=20, rsi=True, alloc=1.0, rsi_thr=30.0, tp=0.07, hyb_profit=0.03, hyb_frac=1.0, big=105.0, drop=2.0,
               fee=0.001, band=0.25, cash_interest=True, noise=0.0, seed=0, dist_lag=0, lag_all=0,
               rsi_stop=0.30, rsi_tstop=None, rsi_bull_only=False, rsi_flat_gap=0, rsi_flat_mode="all", exec_mode="close", instr="mix", rsi_exit="intraday", ov=None, rsi_ok=None, cash_r=None)


def indicators(m, p):
    """판단 시점 지표 (오늘 값에 noise 반영, 과거는 정확)"""
    P = m["P"]
    n = len(P)
    rng = np.random.default_rng(p["seed"])
    eps = rng.normal(0, p["noise"], n) if p["noise"] > 0 else np.zeros(n)
    Pn = P * (1 + eps)
    dP = Pn - P
    ma_l = P.rolling(p["ma"]).mean() + dP / p["ma"]
    ma10 = P.rolling(10).mean() + dP / 10
    ma5 = P.rolling(5).mean() + dP / 5
    r = P.pct_change()
    rn = Pn / P.shift(1) - 1
    s1 = r.rolling(20).sum() - r + rn
    s2 = (r ** 2).rolling(20).sum() - r ** 2 + rn ** 2
    rv = np.sqrt(((s2 - s1 ** 2 / 20) / 19).clip(lower=0)) * np.sqrt(252)
    d = P.diff()
    up = d.clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    dn_ = (Pn - P.shift(1))
    upn = up.shift(1) * 13 / 14 + dn_.clip(lower=0) / 14
    dnn = dn.shift(1) * 13 / 14 + (-dn_).clip(lower=0) / 14
    rsi = 100 - 100 / (1 + upn / dnn)
    bear = Pn < ma_l
    disp = Pn / ma10 * 100
    dc = m["dist_c"]
    dday = ((dc.pct_change() <= -p["dist_thr"]) & (m["dist_v"] > m["dist_v"].shift(1))).astype(float)
    cnt = dday.rolling(p["dist_win"]).sum()
    if p["dist_lag"]:
        cnt = cnt.shift(1)
    dist = cnt >= p["dist_k"]
    return dict(Pn=Pn, bear=bear.fillna(False), disp=disp, rv=rv, rsi=rsi, dist=dist.fillna(False), ma5=ma5, ma10=ma10)


def _al(x, idx, fill):
    if isinstance(x, pd.Series):
        return x.reindex(idx).fillna(fill)
    return pd.Series(x, index=idx)


def main_target(ind, p):
    ov = p.get("ov") or {}
    bear, disp = ind["bear"], ind["disp"]
    ix = disp.index
    up = (p["vt"] / ind["rv"]).clip(upper=3)
    if "vt_mult" in ov:
        up = (up * _al(ov["vt_mult"], ix, 1.0)).clip(upper=3)
    if "bull_floor" in ov:
        up = np.maximum(up, _al(ov["bull_floor"], ix, 0.0)).clip(upper=3)
    long_ = (3 * ((p["top"] - disp) / (p["top"] - p["floor"])).clip(0, 1)).where(bear, 0)
    if "reb_mult" in ov:
        long_ = long_ * _al(ov["reb_mult"], ix, 1.0)
    if "reb_floor" in ov:
        long_ = np.maximum(long_, _al(ov["reb_floor"], ix, 0.0)).where(bear, 0)
    L = up.where(~bear, long_)
    if p["short"]:
        perm = (bear & ind["dist"]).to_numpy()
        sok = _al(ov["short_ok"], ix, True).to_numpy().astype(bool) if "short_ok" in ov else np.ones(len(ix), bool)
        dd = disp.to_numpy()
        s = np.zeros(len(dd))
        on, ei, armed = False, 0, True
        for i in range(len(dd)):
            if on and (not perm[i] or dd[i] < p["X"] or i - ei >= p["tstop"]):
                on, armed = False, not (i - ei >= p["tstop"])
            if not on:
                if not armed and (dd[i] < p["X"] or not perm[i]):
                    armed = True
                if perm[i] and armed and dd[i] >= p["E"] and sok[i]:
                    on, ei = True, i
            s[i] = -1.0 if on else 0.0
        sp = pd.Series(s, index=ix)
        L = L.where(~pd.Series(perm, index=ix), (sp + long_).clip(-3, 3))
    if "short_add" in ov:
        sa = _al(ov["short_add"], ix, 0.0)
        L = L.where(~(sa < 0), np.minimum(L, sa))
    if "cap" in ov:
        L = np.minimum(L, _al(ov["cap"], ix, 3.0))
    if "mult" in ov:
        L = L * _al(ov["mult"], ix, 1.0)
    return L.clip(-3, 3).fillna(0).round(1)


def run(m, **kw):
    p = dict(DEFAULT, **kw)
    ind = indicators(m, p)
    Lmain = main_target(ind, p)
    if p["lag_all"]:
        Lmain = Lmain.shift(p["lag_all"]).fillna(0)
    idx = m["idx"]
    n = len(idx)
    P = m["P"].to_numpy()
    H, Lw = m["H"].to_numpy(), m["L"].to_numpy()
    r1, r2, r3, ri = (m[k].to_numpy() for k in ("r1", "r2", "r3", "ri"))
    cv = m["cash"].to_numpy() if p["cash_interest"] else np.zeros(n)
    cr = np.asarray(pd.Series(p["cash_r"]).reindex(idx).fillna(pd.Series(cv, index=idx))) if p["cash_r"] is not None else cv
    rok = None if p["rsi_ok"] is None else np.asarray(pd.Series(p["rsi_ok"]).reindex(idx).fillna(True)).astype(bool)
    tv = np.cumprod(1 + r3)
    hi3 = m["hi3"].to_numpy()
    rsi = ind["rsi"].shift(p["lag_all"]).to_numpy() if p["lag_all"] else ind["rsi"].to_numpy()
    Pc = pd.Series(P, index=idx)
    S4 = Pc.rolling(4).sum().shift(1).to_numpy()
    S9 = Pc.rolling(9).sum().shift(1).to_numpy()
    ma5n, ma10n = ind["ma5"].to_numpy(), ind["ma10"].to_numpy()
    Pn = ind["Pn"].to_numpy()
    d10n = Pn / ma10n * 100
    LM = Lmain.to_numpy()

    def tq_at(j, qp):
        return tv[j - 1] * (1 + 3 * (qp / P[j - 1] - 1))

    def mix_ret(L, j):
        if p["instr"] == "tqqq_cash" and L >= 0:
            return (L / 3) * r3[j] + (1 - L / 3) * cr[j]
        if L < 0:
            return -L * ri[j] + (1 + L) * cr[j]
        if L <= 1:
            return L * r1[j] + (1 - L) * cv[j]
        if L <= 2:
            return (2 - L) * r1[j] + (L - 1) * r2[j]
        return (3 - L) * r2[j] + (L - 2) * r3[j]

    gapd = np.r_[np.diff(idx.values).astype("timedelta64[D]").astype(int), 1]   # 다음 거래일까지 달력 일수
    flat_day = (gapd >= p["rsi_flat_gap"]) if p["rsi_flat_gap"] else np.zeros(n, bool)
    eq, curL = 1.0, 0.0
    out = np.empty(n)
    mod = None
    trades, n_rebal = [], 0
    for j in range(n):
        if j > 0:
            base = mix_ret(curL, j)
            if mod is not None:
                avg = len(mod["b"]) / np.sum(1 / np.array(mod["b"]))
                modL = 3 * p["alloc"] * len(mod["b"]) / 2 * mod["part"]
                ex = max(modL - max(curL, 0), 0) / 3
                if curL < 0:
                    ex = min(ex, 1 + curL)
                sold, px = 0.0, None
                if mod["part"] == 1.0 and p["rsi_exit"] == "close":
                    # 종가 기준 익절(LOC): 종가가 5일선 이상 & +3% 이상이면 전량, 또는 종가 +7% 이상
                    lvl = S4[j] / 4
                    if P[j] >= lvl and tv[j] >= avg * (1 + p["hyb_profit"]):
                        sold, px = p["hyb_frac"], tv[j]
                    elif tv[j] >= avg * (1 + p["tp"]):
                        sold, px = 1.0, tv[j]
                elif mod["part"] == 1.0:
                    lvl = S4[j] / 4
                    p5 = None
                    if H[j] >= lvl:
                        p5 = tq_at(j, lvl) if Lw[j] <= lvl else tq_at(j, Lw[j])
                    if p5 is not None and p5 >= avg * (1 + p["hyb_profit"]):
                        sold, px = p["hyb_frac"], p5
                    elif tv[j] * hi3[j] >= avg * (1 + p["tp"]):
                        sold, px = 1.0, max(avg * (1 + p["tp"]), tv[j - 1] * 0 + avg * (1 + p["tp"]))
                elif j > mod["fs"]:
                    if not mod["b10"] and P[j] > ma10n[j]:
                        mod["b10"], mod["pk"] = True, d10n[j]
                    elif mod["b10"]:
                        mod["pk"] = max(mod["pk"], d10n[j])
                        if mod["pk"] >= p["big"]:
                            if d10n[j] <= mod["pk"] - p["drop"]:
                                sold, px = 1.0, tv[j]
                        else:
                            l10 = S9[j] / 9
                            if Lw[j] <= l10:
                                sold, px = 1.0, tq_at(j, min(l10, H[j]))
                    if not sold and not mod["b10"] and Pn[j] < ma5n[j] and tv[j] >= avg:
                        sold, px = 1.0, tv[j]
                if not sold and p["rsi_stop"] is not None and tv[j] / avg - 1 <= -p["rsi_stop"]:
                    sold, px = 1.0, tv[j]
                if not sold and p["rsi_tstop"] is not None and j - mod["a"] >= p["rsi_tstop"]:
                    sold, px = 1.0, tv[j]
                if ex > 0:
                    rr = sold * (px / tv[j - 1] - 1) + (1 - sold) * r3[j] if sold else r3[j]
                    base += ex * (rr - cr[j])
                eq *= 1 + base
                if sold:
                    mod["real"] += mod["part"] * sold * (px / avg - 1 - p["fee"])
                    eq *= 1 - p["fee"] * ex * sold
                    if mod["part"] == 1.0 and sold < 1.0:
                        mod["part"], mod["fs"] = 1.0 - sold, j
                    else:
                        mod["part"] = 0.0
                    if mod["part"] == 0.0:
                        trades.append((mod["a"], j, mod["real"]))
                        mod = None
            else:
                eq *= 1 + base
        if mod is not None and flat_day[j] and p["rsi_flat_mode"] != "nobuy" and (
                p["rsi_flat_mode"] == "all" or tv[j] >= len(mod["b"]) / np.sum(1 / np.array(mod["b"]))):   # 다음 날 쉬면 종가 정리
            avg = len(mod["b"]) / np.sum(1 / np.array(mod["b"]))
            exn = max(3 * p["alloc"] * len(mod["b"]) / 2 * mod["part"] - max(curL, 0), 0) / 3
            mod["real"] += mod["part"] * (tv[j] / avg - 1 - p["fee"])
            eq *= 1 - p["fee"] * exn
            trades.append((mod["a"], j, mod["real"]))
            mod = None
        bull_ok = ((not p["rsi_bull_only"]) or (not ind["bear"].iloc[j])) and not flat_day[j]
        if p["rsi"] and bull_ok and (rok is None or rok[j]) and not np.isnan(rsi[j]) and rsi[j] <= p["rsi_thr"] and (mod is None or (len(mod["b"]) < 2 and mod["part"] == 1.0)):
            if mod is None:
                mod = dict(b=[], part=1.0, b10=False, pk=0.0, fs=None, real=0.0, a=j)
            mod["b"].append(tv[j])
            eq *= 1 - p["fee"] * p["alloc"] / 2
        Lt = LM[j]
        if p["exec_mode"] == "loc_cash" and j > 0:
            # 주문 가능 금액 제약: 어제 종가 기준 현금으로만 새로 살 수 있음 (같은 종가에 판 돈으로는 못 삼)
            if (Lt > 0 and curL < 0) or (Lt < 0 and curL > 0):
                Lt = 0.0                                  # 오늘은 반대 포지션 정리만, 새 방향은 다음 날
            elif Lt < curL <= 0:
                modw = 0.0 if mod is None else min(max(3 * p["alloc"] * len(mod["b"]) / 2 * mod["part"] / 3, 0), 1 + curL)
                cash_w = max(1 + curL - modw, 0)
                Lt = max(Lt, curL - cash_w)
        if p["exec_mode"] in ("loc_only", "loc_cash") and j > 0 and (abs(Lt - curL) >= p["band"] or (Lt == 0 and curL != 0)):
            # LOC로 가능한 것만 당일: 떨어진 날 늘리기 / 오른 날 줄이기. 나머지는 오늘 못 하고 내일 다시 판단
            up_day = r1[j] > 0
            if (Lt > curL and up_day) or (Lt < curL and not up_day):
                out[j] = eq
                continue
        if abs(Lt - curL) >= p["band"] or (Lt == 0 and curL != 0):
            if p["instr"] == "tqqq_cash":     # 실제 매매 금액 비중 = TQQQ 비중 변화 + PSQ 비중 변화
                turn = abs(max(Lt, 0) - max(curL, 0)) / 3 + abs(max(-Lt, 0) - max(-curL, 0))
            else:
                turn = abs(Lt - curL)
            eq *= 1 - p["fee"] * turn
            curL = Lt
            n_rebal += 1
        out[j] = eq
    final = dict(curL=curL, eq=eq, tv_last=tv[-1], P_last=P[-1],
                 mod=None if mod is None else dict(nb=len(mod["b"]), part=mod["part"], avg_tv=len(mod["b"]) / np.sum(1 / np.array(mod["b"])),
                                                   a=mod["a"], buys_tv=list(mod["b"])),
                 S4=Pc.iloc[-4:].sum(), rsi=rsi[-1], bear=bool(ind["bear"].iloc[-1]), disp=float(ind["disp"].iloc[-1]),
                 rv=float(ind["rv"].iloc[-1]), dist=bool(ind["dist"].iloc[-1]), Lm=float(LM[-1]))
    return pd.Series(out, index=idx), dict(trades=trades, n_rebal=n_rebal, Lmain=Lmain, final=final, ind=ind)


def stats(eq, start, end=None):
    e = eq[(eq.index >= start) & ((eq.index <= end) if end else True)]
    e = e / e.iloc[0]
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    mo = e.resample("ME").last().pct_change().dropna()
    return dict(연복리=(e.iloc[-1] ** (1 / yrs) - 1) * 100 if e.iloc[-1] > 0 else -100, 낙폭=(e / e.cummax() - 1).min() * 100,
                월평균=mo.mean() * 100, 월승률=(mo > 0).mean() * 100)


def after_tax(eq, start, capital=2e7, rate=0.22, ded=2.5e6):
    """매년 연간 이익(대부분 실현된다고 가정)에 공제 후 22% 과세 -> 세후 연복리"""
    e = eq[eq.index >= start]
    e = e / e.iloc[0]
    ye = e.resample("YE").last()
    vals = np.r_[1.0, ye.to_numpy()]
    bal = capital
    for i in range(1, len(vals)):
        g = bal * (vals[i] / vals[i - 1] - 1)
        bal += g - (max(g - ded, 0) * rate if g > 0 else 0)
    yrs = (e.index[-1] - e.index[0]).days / 365.25
    return ((bal / capital) ** (1 / yrs) - 1) * 100, bal
