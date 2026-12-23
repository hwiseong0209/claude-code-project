"""유명 투자자·연구자들의 '하락장 시작' 경고 지표를 나스닥에 적용해 검증 (2000~2026)
1 오닐 분배일(IBD)      : 나스닥종합 -0.2% 이상 하락 & 거래량 증가한 날이 최근 25일 중 6일 이상
2 와인스타인 4단계       : 종가 < 30주선(150일) & 30주선 하락 중
3 데스크로스             : 50일선 < 200일선
4 페이버 10개월선         : 월말 종가 < 10개월 평균 (다음 달 내내 유지)
5 안토나치 절대모멘텀     : 12개월 수익률 < 단기금리 (월말 판단)
6 폴 튜더 존스 200일선    : 종가 < 200일선
7 즈바이그 '연준과 싸우지 마라': 단기금리(3개월물) 6개월 동안 +0.75%p 이상 상승
8 장단기 금리 역전(하비)   : 10년물 - 3개월물 < 0
9 신용스프레드            : 회사채(하이일드, 2007 전엔 투자등급)/국채 비율 < 100일 평균
10 다우 이론(러셀)         : 다우산업·다우운송 둘 다 3개월 최저 경신 (둘 다 3개월 최고 회복 시 해제)
11 구리/금 비율(건들락)     : 구리/금 < 200일 평균
12 시장 폭(동일가중 약세)   : 나스닥 동일가중/시가총액 비율 3개월 -3% 이상 & 나스닥 52주 고점 5% 이내 (2006~)
13 고점 대비 -10%          : 52주 고점 대비 -10% 이하
(실업률 지표는 데이터 접속 불가로 제외)
"""
import contextlib
import io
import json
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()):
    import bear_short as BS
from common import DATA, REPORTS  # noqa: E402

idx, rq, q, disp, UP, cash = BS.idx, BS.rq, BS.q, BS.disp, BS.UP, BS.cash
Y = os.path.join(DATA, "raw", "yahoo")


def y(t, col="adj"):
    r = json.load(open(os.path.join(Y, f"{t}.json")))["chart"]["result"][0]
    ix = pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)
    qd = r["indicators"]["quote"][0]
    v = r["indicators"]["adjclose"][0]["adjclose"] if col == "adj" and "adjclose" in r["indicators"] else qd[col]
    s = pd.Series(v, index=ix).dropna()
    return s[~s.index.duplicated(keep="last")]


def al(s):
    return s.reindex(idx.union(s.index)).ffill().reindex(idx)


def monthly_hold(cond_daily):
    """월말 값으로 판단 -> 다음 달 내내 유지"""
    m = cond_daily.resample("ME").last()
    return m.shift(0).reindex(idx, method="ffill").shift(1).fillna(False).astype(bool)


def signals():
    S = {}
    ix_c, ix_v = al(y("%5EIXIC", "close")), al(y("%5EIXIC", "volume"))
    dist = ((ix_c.pct_change() <= -0.002) & (ix_v > ix_v.shift(1))).astype(int)
    S["1 오닐 분배일"] = dist.rolling(25).sum() >= 6
    ma150 = q.rolling(150).mean()
    S["2 와인스타인 4단계"] = (q < ma150) & (ma150 < ma150.shift(5))
    S["3 데스크로스"] = q.rolling(50).mean() < q.rolling(200).mean()
    mq = q.resample("ME").last()
    S["4 페이버 10개월선"] = monthly_hold((mq < mq.rolling(10).mean()).reindex(idx, method="ffill"))
    irx = al(y("%5EIRX", "close"))
    mom = (mq / mq.shift(12) - 1)
    tb = (irx.resample("ME").last() / 100)
    S["5 안토나치 절대모멘텀"] = monthly_hold((mom < tb.reindex(mom.index)).reindex(idx, method="ffill"))
    S["6 튜더존스 200일선"] = q < q.rolling(200).mean()
    S["7 즈바이그 연준긴축"] = (irx - irx.shift(126)) >= 0.75
    tnx = al(y("%5ETNX", "close"))
    S["8 장단기금리 역전"] = (tnx - irx) < 0
    hyg, ief, lqd = al(y("HYG")), al(y("IEF")), al(y("LQD"))
    cr = (hyg / ief).where(idx >= pd.Timestamp("2007-06-01"), lqd / ief)
    S["9 신용스프레드 확대"] = cr < cr.rolling(100).mean()
    dji, djt = al(y("%5EDJI", "close")), al(y("%5EDJT", "close"))
    lo = (dji <= dji.rolling(63).min()) & (djt <= djt.rolling(63).min())
    hi = (dji >= dji.rolling(63).max()) & (djt >= djt.rolling(63).max())
    st, on = [], False
    for a, b in zip(lo.to_numpy(), hi.to_numpy()):
        on = True if a else (False if b else on)
        st.append(on)
    S["10 다우이론 매도"] = pd.Series(st, index=idx)
    cu, au = al(y("HG%3DF", "close")), al(y("GC%3DF", "close"))
    cg = cu / au
    S["11 구리/금 약세"] = (cg < cg.rolling(200).mean()) & cg.notna()
    ew = al(y("QQEW"))
    rel = ew / q
    near = q / q.rolling(252).max() > 0.95
    S["12 시장폭 약화"] = ((rel / rel.shift(63) - 1) < -0.03) & near & ew.notna()
    S["13 고점대비 -10%"] = q / q.rolling(252).max() - 1 <= -0.10
    S["(기준) 250일선 아래 20일"] = (q < q.rolling(250).mean()).rolling(20).sum() == 20
    return {k: v.fillna(False).astype(bool) for k, v in S.items()}


def bear_markets(th=0.20):
    """QQQ 고점 대비 -20% 이상 하락장: (고점, 저점)"""
    out, peak_i, i = [], 0, 0
    v = q.to_numpy()
    n = len(v)
    while i < n:
        if v[i] >= v[peak_i]:
            peak_i = i
        elif v[i] / v[peak_i] - 1 <= -th:
            j = i
            trough = i
            while j < n and v[j] < v[peak_i]:
                if v[j] < v[trough]:
                    trough = j
                j += 1
            out.append((peak_i, trough))
            peak_i = j if j < n else n - 1
            i = j
            continue
        i += 1
    return out


def short_path(perm, E=100, X=95):
    b, d = perm.to_numpy(), disp.to_numpy()
    s, on = np.zeros(len(d)), False
    for i in range(len(d)):
        if not b[i] or np.isnan(d[i]):
            on = False
        elif on and d[i] < X:
            on = False
        elif not on and d[i] >= E:
            on = True
        s[i] = -1.0 if on else 0.0
    return pd.Series(s, index=idx)


def strat(regime, short_perm):
    LONG = (3 * ((99 - disp) / 9).clip(0, 1)).where(regime, 0)
    L = UP.where(~regime, LONG)
    if short_perm is not None:
        sp = short_path(short_perm)
        L = L.where(~short_perm, (sp + LONG).clip(-3, 3))
    return BS.sim(L)


def perf(eq):
    r = {}
    for lab, a, b in (("2000~", "2000-01-03", None), ("2010~", "2010-02-12", None)):
        c, d = BS.stats(eq, a, b)
        r[f"{lab}연"], r[f"{lab}낙폭"] = c, d
    for a, b, lab in (("2000-03-10", "2002-10-09", "닷컴"), ("2007-10-31", "2009-03-09", "금융위기"), ("2020-02-19", "2020-06-30", "코로나"),
                      ("2021-11-19", "2022-12-28", "2022"), ("2025-02-19", "2025-06-30", "25관세")):
        e = eq[(eq.index >= a) & (eq.index <= b)]
        r[lab] = (e.iloc[-1] / e.iloc[0] - 1) * 100
    return r


if __name__ == "__main__":
    S = signals()
    BM = [(a, b) for a, b in bear_markets() if idx[a] >= pd.Timestamp("1999-06-01")]
    print("[나스닥(QQQ) -20% 이상 하락장]")
    for a, b in BM:
        print(f"  고점 {idx[a].date()} -> 저점 {idx[b].date()} : {(q.iloc[b] / q.iloc[a] - 1) * 100:.0f}%")
    # 1) 하락장별: 고점 이후 처음 켜진 날, 그때까지 이미 빠진 정도
    rows = []
    for name, s in S.items():
        row = dict(지표=name)
        caught, lead = 0, []
        for a, b in BM:
            # 고점 60일 전 ~ 저점 사이에 새로 켜진 첫날
            win = s.iloc[max(a - 60, 0):b + 1]
            turn = win & ~win.shift(1, fill_value=False)
            if s.iloc[max(a - 60, 0)]:
                turn.iloc[0] = True
            t = turn[turn].index
            lab = f"{idx[a]:%y.%m}"
            if len(t):
                i = idx.get_loc(t[0])
                dd = (q.iloc[i] / q.iloc[a] - 1) * 100
                tot = (q.iloc[b] / q.iloc[a] - 1) * 100
                row[lab] = f"{dd:+.0f}%"
                caught += 1
                lead.append((tot - dd) / tot * 100 if tot else 0)
            else:
                row[lab] = "못잡음"
        row["잡은수"] = f"{caught}/{len(BM)}"
        row["켜진 뒤 남은 하락 몫"] = f"{np.mean(lead):.0f}%" if lead else "-"
        # 2) 헛신호: 신호가 켜진 뒤 6개월 안에 추가 -10% 이상 하락이 없었던 비율
        turn = s & ~s.shift(1, fill_value=False)
        ts = [idx.get_loc(t) for t in turn[turn].index if t >= pd.Timestamp("2000-01-03")]
        # 20일 안에 다시 켜진 건 같은 신호로 묶음
        merged, last = [], -999
        for i in ts:
            if i - last > 20:
                merged.append(i)
            last = i
        false = 0
        for i in merged:
            j = min(i + 126, len(q) - 1)
            if q.iloc[i:j + 1].min() / q.iloc[i] - 1 > -0.10:
                false += 1
        row["켜진 횟수"] = len(merged)
        row["헛신호%"] = round(false / len(merged) * 100) if merged else np.nan
        row["켜져있던 비중%"] = round(s[idx >= "2000"].mean() * 100)
        rows.append(row)
    T = pd.DataFrame(rows)
    pd.set_option("display.width", 320)
    pd.set_option("display.max_columns", 40)
    print("\n[하락장마다: 지표가 처음 켜진 날까지 이미 빠진 정도 / 헛신호]")
    print(T.to_string(index=False))
    T.to_csv(os.path.join(REPORTS, "bear_signals_timing.csv"), index=False)
    # 3) 전략에 넣어보기
    bear250 = q < q.rolling(250).mean()
    out = [dict(방식="공격형 (숏 없음)", **perf(strat(bear250, None))),
           dict(방식="공격형 + 숏 (250일선 아래 20일)", **perf(strat(bear250, S["(기준) 250일선 아래 20일"])))]
    for name, s in S.items():
        if name.startswith("(기준)"):
            continue
        out.append(dict(방식=f"숏 허가 = 250일선 아래 & {name}", **perf(strat(bear250, bear250 & s))))
        out.append(dict(방식=f"하락장 = 250일선 아래 or {name} (선제 숏)", **perf(strat(bear250 | s, bear250 | s))))
    # 합산 점수
    core = [k for k in S if not k.startswith("(기준)") and not k.startswith("12")]
    score = sum(S[k].astype(int) for k in core)
    for k in (3, 4, 5, 6):
        sk = score >= k
        out.append(dict(방식=f"점수 {k}개 이상 = 숏 허가 (250일선 아래)", **perf(strat(bear250, bear250 & sk))))
        out.append(dict(방식=f"점수 {k}개 이상 = 하락장 (선제 숏)", **perf(strat(bear250 | sk, bear250 | sk))))
    R = pd.DataFrame(out)
    R.to_csv(os.path.join(REPORTS, "bear_signals_strategy.csv"), index=False)
    print("\n[전략에 넣었을 때]")
    print(R.round(1).to_string(index=False))
    print("\n[지금 켜진 지표]", [k for k, v in S.items() if v.iloc[-1]], "점수", int(score.iloc[-1]), "/", len(core), "기준일", idx[-1].date())
