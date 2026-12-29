"""여러 상품 신호 계산(봇과 시험이 같이 쓰는 코드). 시험 코드(research/rsi/validate/core.py P, tqqq.trades,
research/strategy2b/kosdaq.KP·kp2, kospi_koru.kk, many_pri.macct)를 그대로 옮기고, 봇에 필요한 '지금 상태'와 '기준 가격'을 더함.

봉
  미국(us_bars): 뉴욕 시각 0시부터 4시간. 자료 있는 칸 + 밤 칸(일~목 20시, 월~금 0시)은 가격 그대로인 봉. 하위 봉 = 15분봉(4-20시).
  한국(kr_bars): 한국 시각 9-13시, 13-15:30. 하위 봉 = 1시간봉(15시 칸은 15:30 동시호가까지). 오후 봉 종가는 공식 종가.
신호
  half(전략 1): RSI 30 이하로 끝나면 1차(50%), 음봉·RSI·가격이 1차보다 낮으면 2차(50%), RSI 40 이상+수익이면 매도, 1차 -20% 손절.
  full(★코스피->KORU, ★나스닥->TQQQ): 신호 상품 RSI 30 이하로 끝나면 매매 상품 다음 하위 봉 시가에 전액, RSI 40 이상+매매 상품 수익이면 다음 시가에 매도.
"""
import numpy as np
import pandas as pd

N = 14


def wilder(c, n=N):
    x = np.diff(c, prepend=c[0]); u, w = np.clip(x, 0, None), np.clip(-x, 0, None); out = np.full(len(c), np.nan)
    if len(c) <= n:
        return out
    U, W = u[1:n + 1].mean(), w[1:n + 1].mean(); out[n] = 100 * U / (U + W)
    for i in range(n + 1, len(c)):
        U, W = (U * (n - 1) + u[i]) / n, (W * (n - 1) + w[i]) / n; out[i] = 100 * U / (U + W) if U + W else 50
    return out


def wstate(c, n=N):
    """마지막 봉까지의 평균 상승·하락(U, W)"""
    x = np.diff(c, prepend=c[0]); u, w = np.clip(x, 0, None), np.clip(-x, 0, None); U, W = u[1:n + 1].mean(), w[1:n + 1].mean()
    for i in range(n + 1, len(c)):
        U, W = (U * (n - 1) + u[i]) / n, (W * (n - 1) + w[i]) / n
    return U, W


def px(c, t, n=N):
    """다음 봉 종가가 얼마 '이하'(t가 지금보다 낮을 때) 또는 '이상'으로 끝나면 RSI가 t가 되는지. RSI는 종가에 따라 한쪽으로만 움직임"""
    U, W = wstate(c, n); p = c[-1]; now = 100 * U / (U + W) if U + W else 50
    return p + (n - 1) * (W * t / (100 - t) - U) if t >= now else p - (n - 1) * (U * (100 - t) / t - W)


def rsi_next(c, x, n=N):
    U, W = wstate(c, n); u, w = ((n - 1) * U + max(x - c[-1], 0)) / n, ((n - 1) * W + max(c[-1] - x, 0)) / n
    return 100 * u / (u + w) if u + w else 50


class Bars:
    """t 봉 시작, e 봉 끝, o c, h 자료 있음, r RSI, zt zo zc 하위 봉(시작 시각, 시가, 종가), K 봉마다 하위 봉 끝 위치"""
    def _fin(s, b, z, H):
        s.c = b.c.values.astype(float); s.o = b.o.values.astype(float); s.t = b.index; s.e = b.index + pd.Timedelta(hours=H)
        s.zt = z.index.values; s.zc = z.c.values.astype(float); s.zo = z.o.values.astype(float); s.K = np.searchsorted(s.zt, s.e.values); s.r = wilder(s.c); s.n = len(s.c)


def us_bars(z, H=4):
    """core.P와 같음(off=0)"""
    s = Bars(); t = z.index; k = t.floor(pd.Timedelta(hours=H)); g = z.groupby(k); b = pd.DataFrame({"o": g.o.first(), "c": g.c.last()})
    full = pd.date_range(b.index[0], b.index[-1], freq=pd.Timedelta(hours=H)); wd, h = full.weekday, full.hour
    nt = ((h >= 20) & np.isin(wd, (6, 0, 1, 2, 3))) | ((h < 4) & (wd < 5)); b = b.reindex(full); s.h = b.c.notna().values; keep = s.h | nt
    b = b[keep]; s.h = s.h[keep]; b["c"] = b.c.ffill(); b["o"] = b.o.fillna(b.c); s._fin(b, z, H); return s


def kr_bars(z, dclose=None):
    """kosdaq.KP + kp2: 한국 1시간봉 z(한국 시각) -> 9-13시, 13-17시 봉. dclose(날짜->공식 종가)가 있으면 오후 봉 종가를 바꿈"""
    s = Bars(); t = z.index; k = (t - pd.Timedelta(hours=1)).floor(pd.Timedelta(hours=4)) + pd.Timedelta(hours=1); g = z.groupby(k); b = pd.DataFrame({"o": g.o.first(), "c": g.c.last()})
    if dclose is not None:
        dc = pd.Series(dclose); dc.index = pd.DatetimeIndex(dc.index).normalize(); v = dc.reindex(pd.DatetimeIndex(b.index).normalize()).values
        fix = (b.index.hour == 13) & ~np.isnan(v); b.loc[fix, "c"] = v[fix]
    s.h = np.ones(len(b), bool); s._fin(b, z, 4); return s


def half(p, fee, buy=30, sell=40, stop=.2, t0="2024-12-24"):
    """tqqq.trades와 같은 거래 + 끝까지 간 뒤의 상태. 거래 = dict(d 1차 봉 끝, e 끝 시각, r 수익(정한 돈 기준), w 매도/손절/보유, legs [(시작, 끝, 수익, 가격)], i, j, k2, x)"""
    c, H, K, Z, n, rr, oo = p.c, p.h, p.K, p.zc, p.n, p.r, p.o; T = []; i = 30; arm = True; st = None
    while i < n:
        arm |= rr[i] > buy
        if not (arm and H[i] and rr[i] <= buy):
            i += 1; continue
        p1 = c[i]; p2 = 0; k2 = -1; av = p1; lim = p1 * (1 - stop); w = "보유"; x = c[-1]; j = i
        while j + 1 < n:
            j += 1; q = Z[K[j - 1]:K[j]]
            if len(q) and q.min() <= lim:
                x = q[np.argmax(q <= lim)]; w = "손절"; break
            if H[j]:
                if rr[j] >= sell and c[j] / av - 1 - fee > 0:
                    x = c[j]; w = "매도"; break
                if not p2 and c[j] < oo[j] and rr[j] <= buy and rr[j] < rr[i] and c[j] < c[i]:
                    p2 = c[j]; k2 = j; av = 2 / (1 / p1 + 1 / p2)
        legs = [(p.e[i], p.e[j], x / p1 - 1 - fee, p1)] + ([(p.e[k2], p.e[j], x / p2 - 1 - fee, p2)] if p2 else [])
        T.append(dict(d=p.e[i], e=p.e[j], r=sum(.5 * l[2] for l in legs), w=w, legs=legs, i=i, j=j, k2=k2, x=x, p1=p1, p2=p2, r1=rr[i]))
        if w == "보유":
            st = dict(pos=dict(p1=p1, p2=p2, r1=rr[i], av=av, i=i, k2=k2), arm=False); break
        arm = w == "매도" and rr[j] > buy; i = j + 1
    if st is None:
        st = dict(pos=None, arm=bool(arm or (i < n and rr[n - 1] > buy)))
    return [x for x in T if x["d"] >= pd.Timestamp(t0)], st


def full(kp, z, fee, ts=None, bl=pd.Timedelta("15min"), buy=30, sell=40, stop=.2, t0="2024-12-24"):
    """kospi_koru.kk와 같은 거래 + 상태. kp = 신호 봉, z = 매매 상품 하위 봉(뉴욕 시각), ts = 신호 봉 끝(뉴욕 시각)"""
    hh = kp.h; i0 = int(np.searchsorted(ts, z.index[0])); zs, zo, zc = z.index.values, z.o.values, z.c.values; ze = z.index + bl
    T = []; arm = True; i = max(30, i0); n = kp.n; r = kp.r; st = None
    while i < n:
        arm |= r[i] > buy
        if not (arm and hh[i] and r[i] <= buy):
            i += 1; continue
        a = np.searchsorted(zs, ts[i].to_datetime64())
        if a >= len(zs):
            st = dict(pos=None, wait=dict(i=i), arm=False); break
        p_ = zo[a]; d = z.index[a]; w = "보유"; x = zc[-1]; e = ze[-1]; k = a; j = i; pend = None
        while j + 1 < n:
            j += 1; b = np.searchsorted(zs, (ts[j] - bl).to_datetime64(), side="right"); q = np.flatnonzero(zc[k:b] <= p_ * (1 - stop))
            if len(q):
                x = zc[k + q[0]]; e = ze[k + q[0]]; w = "손절"; break
            k = max(k, b)
            if hh[j] and r[j] >= sell:
                l = np.searchsorted(zs, (ts[j] - bl).to_datetime64(), side="right") - 1
                if zc[l] / p_ - 1 - fee > 0:
                    m = np.searchsorted(zs, ts[j].to_datetime64())
                    if m < len(zs):
                        x = zo[m]; e = z.index[m]; w = "매도"; break
                    pend = j; break
        rr_ = x / p_ - 1 - fee; T.append(dict(d=d, e=e, r=rr_, w=w, legs=[(d, e, rr_, p_), (d, e, rr_, p_)], i=i, j=j, x=x, p1=p_, k=k, sell_at=pend))
        if w == "보유":
            st = dict(pos=dict(p1=p_, i=i, k=k, d=d, sell_at=pend), arm=False); break
        arm = w == "매도" and r[j] > buy; i = j + 1
    if st is None:
        st = dict(pos=None, arm=bool(arm or (i < n and r[n - 1] > buy)))
    return [x for x in T if x["d"] >= pd.Timestamp(t0)], st


def account(TR, pri, t0):
    """many_pri.macct의 결정 부분: 거래를 시작 순(같으면 우선순위)으로, 끝난 것 먼저 정리 -> 비었으면 삼, 더 높은 것이면 갈아탐.
    TR = {상품: [거래]}, 돌려줌: [(시각, '삼'/'갈아탐'/'안 삼', 상품, 그때 들고 있던 상품)], 지금 들고 있는 거래"""
    ev = sorted([(x["d"], x["e"], s, x) for s, X in TR.items() for x in X if x["d"] >= pd.Timestamp(t0)], key=lambda a: (a[0], pri[a[2]])); cur = None; out = []
    for h in ev:
        if cur and cur[1] <= h[0] and cur[3]["w"] != "보유":
            cur = None
        if cur is None:
            cur = h; out.append((h[0], "삼", h[2], None))
        elif pri[h[2]] < pri[cur[2]]:
            out.append((h[0], "갈아탐", h[2], cur[2])); cur = h
        else:
            out.append((h[0], "안 삼", h[2], cur[2]))
    if cur and cur[3]["w"] != "보유":
        cur = None
    return out, cur


def kr_ts(kp):
    """한국 봉 끝 시각을 뉴욕 시각(시간대 없는)으로: 9-13시 봉은 13:00, 오후 봉은 15:30"""
    e = [t + pd.Timedelta(hours=4) if t.hour != 13 else t + pd.Timedelta(hours=2, minutes=30) for t in kp.t]
    return pd.DatetimeIndex(e).tz_localize("Asia/Seoul").tz_convert("America/New_York").tz_localize(None)
