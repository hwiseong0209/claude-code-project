"""유명 트레이더 단기 기법 10개 검증 (일봉, 롱만, 책에 나온 규칙 그대로)
시장: QQQ(1999~), SPY(1993~), BTC·ETH 현물(2018~). 비용 편도 0.07%. 3배 버전은 일수익 x3 - 차입이자 - 운용보수.
1 코너스 RSI(2)            : 종가>200일선, RSI2<10 -> 종가 매수 / 종가>5일선 -> 종가 매도
2 코너스·알바레즈 더블7     : 종가>200일선, 7일 최저 종가 -> 매수 / 7일 최고 종가 -> 매도
3 코너스 누적 RSI          : 종가>200일선, 2일 RSI2 합<35 -> 매수 / RSI2>65 -> 매도
4 코너스 %b               : 종가>200일선, %b(20,2)<0.2 3일 연속 -> 매수 / %b>0.8 -> 매도
5 코너스 RSI(CRSI)         : 종가>200일선, CRSI<10 -> 매수 / CRSI>70 -> 매도
6 래리 윌리엄스 웁스        : 시가가 전일 저가 아래 갭 -> 전일 저가 돌파 시 매수 -> 당일 종가 매도
7 린다 라쉬케 터틀수프       : 20일 신저가(직전 저점 4일 이상 전) 후 종가가 직전 저점 위 회복 -> 종가 매수, 손절 당일 저가, 3일 보유
8 토비 크라벨 NR7          : 7일 중 가장 좁은 봉 다음 날 고가 돌파 매수 -> 당일 종가 매도
9 월말·월초 효과(윌리엄스)   : 월말 4번째 거래일 종가 매수 -> 다음 달 3번째 거래일 종가 매도
10 라쉬케 홀리그레일        : ADX>30·상승추세에서 20EMA 첫 터치 -> 다음날 그 봉 고가 돌파 매수, 손절 터치봉 저가, 목표 20일 고점, 최대 10일
"""
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402

COST = 0.0007


def yahoo(t):
    d = json.load(open(os.path.join(DATA, "raw", "yahoo", f"{t}.json")))
    r = d["chart"]["result"][0]
    q = r["indicators"]["quote"][0]
    adj = r["indicators"]["adjclose"][0]["adjclose"]
    df = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")} | {"adj": adj},
                      index=pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)).dropna()
    f = df.adj / df.close
    for k in ("open", "high", "low", "close"):
        df[k] = df[k] * f
    return df[["open", "high", "low", "close"]]


def crypto(sym):
    sp = pd.read_parquet(os.path.join(DATA, "spot1d_32.parquet"))
    df = sp[sp.sym == sym].set_index("ts")[["open", "high", "low", "close"]].sort_index()
    df.index = df.index.tz_localize(None)
    return df


def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def crsi(c):
    s = np.zeros(len(c))
    cv = c.to_numpy()
    for i in range(1, len(cv)):
        if cv[i] > cv[i - 1]:
            s[i] = s[i - 1] + 1 if s[i - 1] > 0 else 1
        elif cv[i] < cv[i - 1]:
            s[i] = s[i - 1] - 1 if s[i - 1] < 0 else -1
    roc = c.pct_change()
    pr = roc.rolling(101).apply(lambda x: (x[:-1] < x[-1]).mean() * 100, raw=True)
    return (rsi(c, 3) + rsi(pd.Series(s, index=c.index), 2) + pr) / 3


def adx(df, n=14):
    h, l, c = df.high, df.low, df.close
    up, dn = h.diff(), -l.diff()
    pdm = np.where((up > dn) & (up > 0), up, 0.0)
    mdm = np.where((dn > up) & (dn > 0), dn, 0.0)
    tr = pd.concat([h - l, (h - c.shift()).abs(), (l - c.shift()).abs()], axis=1).max(axis=1)
    atr = tr.ewm(alpha=1 / n, adjust=False).mean()
    pdi = 100 * pd.Series(pdm, index=df.index).ewm(alpha=1 / n, adjust=False).mean() / atr
    mdi = 100 * pd.Series(mdm, index=df.index).ewm(alpha=1 / n, adjust=False).mean() / atr
    dx = 100 * (pdi - mdi).abs() / (pdi + mdi)
    return dx.ewm(alpha=1 / n, adjust=False).mean(), pdi, mdi


def close_rule(entry, exit_, C):
    """종가 진입·종가 청산형. entry/exit_: bool 배열"""
    tr, i, n = [], 0, len(C)
    while i < n:
        if entry[i]:
            j = i + 1
            while j < n and not exit_[j]:
                j += 1
            if j >= n:
                break
            tr.append((i, C[i], j, C[j]))
            i = j + 1
        else:
            i += 1
    return tr


def strategies(df):
    O, H, L, C = (df[k].to_numpy() for k in ("open", "high", "low", "close"))
    c = df.close
    n = len(C)
    up200 = (c > c.rolling(200).mean()).to_numpy()
    r2 = rsi(c, 2).to_numpy()
    out = {}
    out["1 코너스 RSI(2)"] = close_rule(up200 & (r2 < 10), (c > c.rolling(5).mean()).to_numpy(), C)
    out["2 더블7"] = close_rule(up200 & (c == c.rolling(7).min()).to_numpy(), (c == c.rolling(7).max()).to_numpy(), C)
    cum = r2 + np.r_[np.nan, r2[:-1]]
    out["3 누적 RSI"] = close_rule(up200 & (cum < 35), r2 > 65, C)
    ma, sd = c.rolling(20).mean(), c.rolling(20).std(ddof=0)
    pb = ((c - (ma - 2 * sd)) / (4 * sd)).to_numpy()
    low3 = (pd.Series(pb < 0.2).rolling(3).sum() == 3).to_numpy()
    out["4 코너스 %b"] = close_rule(up200 & low3, pb > 0.8, C)
    cr = crsi(c).to_numpy()
    out["5 코너스 CRSI"] = close_rule(up200 & (cr < 10), cr > 70, C)
    # 6 웁스
    tr = []
    for t in range(1, n):
        if O[t] < L[t - 1] and H[t] >= L[t - 1]:
            tr.append((t, L[t - 1], t, C[t]))
    out["6 윌리엄스 웁스"] = tr
    # 7 터틀수프
    tr, t = [], 21
    while t < n - 4:
        w = L[t - 20:t]
        pl, j = w.min(), t - 20 + int(np.argmin(w))
        if L[t] < pl and t - j >= 4 and C[t] > pl:
            stop, done = L[t], None
            for d in range(t + 1, t + 4):
                if L[d] <= stop:
                    done = (d, min(O[d], stop))
                    break
            if done is None:
                done = (t + 3, C[t + 3])
            tr.append((t, C[t], done[0], done[1]))
            t = done[0] + 1
        else:
            t += 1
    out["7 라쉬케 터틀수프"] = tr
    # 8 NR7
    rng = H - L
    nr7 = pd.Series(rng).rolling(7).apply(lambda x: x[-1] == x.min(), raw=True).to_numpy() == 1
    tr = []
    for t in range(7, n - 1):
        if nr7[t] and H[t + 1] > H[t]:
            tr.append((t + 1, max(O[t + 1], H[t]), t + 1, C[t + 1]))
    out["8 크라벨 NR7"] = tr
    # 9 월말·월초
    ym = df.index.year * 12 + df.index.month
    ym = np.asarray(ym)
    pos_in = np.zeros(n, int)
    from_end = np.zeros(n, int)
    for m in np.unique(ym):
        ix = np.flatnonzero(ym == m)
        pos_in[ix] = np.arange(1, len(ix) + 1)
        from_end[ix] = np.arange(len(ix), 0, -1)
    tr = []
    for t in range(n):
        if from_end[t] == 4:
            j = t + 1
            while j < n and not (pos_in[j] == 3 and ym[j] != ym[t]):
                j += 1
            if j < n:
                tr.append((t, C[t], j, C[j]))
    out["9 월말·월초"] = tr
    # 10 홀리그레일
    ax, pdi, mdi = adx(df)
    ax, pdi, mdi = ax.to_numpy(), pdi.to_numpy(), mdi.to_numpy()
    ema = c.ewm(span=20, adjust=False).mean().to_numpy()
    tr, t = [], 21
    while t < n - 2:
        if ax[t] > 30 and pdi[t] > mdi[t] and L[t] <= ema[t] and L[t - 1] > ema[t - 1] and H[t + 1] > H[t]:
            a = t + 1
            pe = max(O[a], H[t])
            stop, tgt = L[t], H[t - 19:t + 1].max()
            done = None
            if C[a] < stop:
                done = (a, C[a])
            d = a + 1
            while done is None and d < n:
                if L[d] <= stop:
                    done = (d, min(O[d], stop))
                elif H[d] >= tgt:
                    done = (d, max(O[d], tgt))
                elif d - a >= 10:
                    done = (d, C[d])
                d += 1
            if done is None:
                break
            tr.append((a, pe, done[0], done[1]))
            t = done[0] + 1
        else:
            t += 1
    out["10 라쉬케 홀리그레일"] = tr
    return out


def daily(df, trades, cost=COST):
    C = df.close.to_numpy()
    g = np.zeros(len(C))
    fee = np.zeros(len(C))
    held = np.zeros(len(C))      # 오버나잇 보유일 (차입이자)
    for a, pe, b, px in trades:
        fee[a] += cost
        fee[b] += cost
        if a == b:
            g[a] += px / pe - 1
        else:
            g[a] += C[a] / pe - 1
            for d in range(a + 1, b):
                g[d] += C[d] / C[d - 1] - 1
            g[b] += px / C[b - 1] - 1
            held[a + 1:b + 1] = 1
    return pd.Series(g, index=df.index), pd.Series(fee, index=df.index), pd.Series(held, index=df.index)


def perf(r):
    eq = (1 + r).cumprod()
    yrs = (r.index[-1] - r.index[0]).days / 365.25
    return (eq.iloc[-1] ** (1 / yrs) - 1) * 100 if eq.iloc[-1] > 0 else -100.0, (eq / eq.cummax() - 1).min() * 100


if __name__ == "__main__":
    irx = pd.read_parquet(os.path.join(DATA, "yahoo_IRX_1d.parquet"))["close"]
    irx.index = pd.to_datetime(irx.index).tz_localize(None) if getattr(irx.index, "tz", None) else pd.to_datetime(irx.index)
    markets = [("QQQ", yahoo("QQQ"), "2013-01-01", True), ("SPY", yahoo("SPY"), "2010-01-01", True),
               ("BTC", crypto("BTC"), "2022-07-01", False), ("ETH", crypto("ETH"), "2022-07-01", False)]
    rows = []
    for name, df, split, stock in markets:
        start = df.index[0] + pd.Timedelta(days=300)
        S = strategies(df)
        cash = (irx.reindex(df.index).ffill() / 100 / 252).fillna(0) if stock else pd.Series(0.0, index=df.index)
        for sname, trades in list(S.items()) + [("(비교) 그냥 보유", [(0, df.close.iloc[0], len(df) - 1, df.close.iloc[-1])])]:
            trades = [x for x in trades if df.index[x[0]] >= start] if not sname.startswith("(") else [(int(np.searchsorted(df.index, start)), df.close[df.index >= start].iloc[0], len(df) - 1, df.close.iloc[-1])]
            g, fee, held = daily(df, trades)
            r1 = (g - fee)[df.index >= start]
            tr = np.array([px / pe - 1 - 2 * COST for a, pe, b, px in trades]) * 100
            yrs = (df.index[-1] - start).days / 365.25
            row = dict(시장=name, 기법=sname, 거래수=len(tr), 연거래=len(tr) / yrs,
                       승률=(tr > 0).mean() * 100 if len(tr) else np.nan, 거래당=tr.mean() if len(tr) else np.nan,
                       손익비=tr[tr > 0].mean() / -tr[tr <= 0].mean() if (tr > 0).any() and (tr <= 0).any() else np.nan,
                       보유비중=(g[df.index >= start] != 0).mean() * 100)
            row["연수익"], row["낙폭"] = perf(r1)
            sp = pd.Timestamp(split)
            row["앞_연수익"] = perf(r1[r1.index < sp])[0]
            row["뒤_연수익"] = perf(r1[r1.index >= sp])[0]
            if stock:
                r3 = (3 * g - 3 * fee - held * (2 * cash + 0.0095 / 252))[df.index >= start]
                row["3배_연수익"], row["3배_낙폭"] = perf(r3)
            rows.append(row)
        print("done", name, flush=True)
    res = pd.DataFrame(rows)
    res.to_csv(os.path.join(REPORTS, "famous10.csv"), index=False)
    pd.set_option("display.width", 260)
    pd.set_option("display.max_rows", 100)
    print(res.round(2).to_string(index=False))
