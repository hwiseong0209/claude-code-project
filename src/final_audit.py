"""최종 점검: 실전 조건 / 숫자 바꿔보기 / 기간별 / 처음 보는 데이터 / 몬테카를로 / 운영 부담"""
import os
import sys
import warnings

import numpy as np
import pandas as pd

warnings.filterwarnings("ignore")
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import final_engine as E  # noqa: E402

pd.set_option("display.width", 260)
pd.set_option("display.max_rows", 200)
NDX = E.market("NDX")
A, B = "2004-01-02", "2010-02-12"


def row(label, eqs):
    """eqs: 하나 또는 여러 시드의 자산곡선 -> 평균/최악"""
    if not isinstance(eqs, list):
        eqs = [eqs]
    s04 = [E.stats(e, A) for e in eqs]
    s10 = [E.stats(e, B) for e in eqs]
    tax = [E.after_tax(e, A)[0] for e in eqs]
    return {"조건": label, "2004~연": np.mean([x["연복리"] for x in s04]), "2004~낙폭": np.mean([x["낙폭"] for x in s04]),
            "2010~연": np.mean([x["연복리"] for x in s10]), "2010~낙폭": np.mean([x["낙폭"] for x in s10]),
            "월평균(2004~)": np.mean([x["월평균"] for x in s04]), "세후연(2004~,2천만)": np.mean(tax),
            "시드최악2004~연": min(x["연복리"] for x in s04) if len(eqs) > 1 else np.nan}


def seeds(n=20, **kw):
    return [E.run(NDX, seed=s, **kw)[0] for s in range(n)]


if __name__ == "__main__":
    part = sys.argv[1] if len(sys.argv) > 1 else "all"
    if part in ("all", "real"):
        print("\n######## 1. 실전 조건 (나스닥) ########")
        R = [row("기준 (종가 정확히 알고 체결, 수수료 0.1%, 현금이자 O)", E.run(NDX)[0]),
             row("수수료 0.25% (국내 증권사 기본 수수료 수준)", E.run(NDX, fee=0.0025)[0]),
             row("놀고 있는 현금 이자 없음", E.run(NDX, cash_interest=False)[0]),
             row("분배일 거래량 하루 늦게 반영", E.run(NDX, dist_lag=1)[0]),
             row("마감 직전 가격으로 판단 (오차 0.3%, 20회 평균)", seeds(noise=0.003)),
             row("마감 직전 가격으로 판단 (오차 0.5%, 20회 평균)", seeds(noise=0.005)),
             row("현실 종합: 수수료0.2%+이자X+거래량지연+오차0.3%", seeds(fee=0.002, cash_interest=False, dist_lag=1, noise=0.003)),
             row("최악: 모든 판단을 하루 늦게 (LOC 안 쓰고 다음날)", E.run(NDX, lag_all=1)[0])]
        print(pd.DataFrame(R).round(1).to_string(index=False))
    if part in ("all", "robust"):
        print("\n######## 2. 숫자 바꿔보기 (나스닥, 한 번에 하나씩) ########")
        base = E.run(NDX)[0]
        rows = [row("기준", base)]
        for k, vals in (("vt", (0.5, 0.7)), ("ma", (200, 300)), ("floor", (88.0, 92.0)), ("top", (98.0, 100.0)), ("rsi_thr", (25.0, 35.0)),
                        ("tp", (0.05, 0.10)), ("dist_k", (5, 7)), ("X", (94.0, 96.0)), ("E", (99.0, 101.0)), ("tstop", (10, 30)),
                        ("hyb_profit", (0.0, 0.05)), ("big", (103.0, 108.0)), ("band", (0.15, 0.5))):
            for v in vals:
                rows.append(row(f"{k}={v}", E.run(NDX, **{k: v})[0]))
        print(pd.DataFrame(rows).drop(columns=["시드최악2004~연"]).round(1).to_string(index=False))
        rng = np.random.default_rng(7)
        res = []
        for i in range(120):
            kw = dict(vt=rng.uniform(0.5, 0.7), ma=int(rng.integers(200, 301)), floor=rng.uniform(88, 92), top=rng.uniform(98, 100),
                      rsi_thr=rng.uniform(27, 33), tp=rng.uniform(0.05, 0.09), dist_k=int(rng.integers(5, 8)), X=rng.uniform(94, 96),
                      E=rng.uniform(99, 101), tstop=int(rng.integers(15, 26)))
            eq = E.run(NDX, **kw)[0]
            s4, s1 = E.stats(eq, A), E.stats(eq, B)
            res.append((s4["연복리"], s4["낙폭"], s1["연복리"], s1["낙폭"]))
        res = np.array(res)
        print("\n[모든 숫자를 동시에 무작위로 흔들기 120번]")
        for j, lab in enumerate(("2004~연", "2004~낙폭", "2010~연", "2010~낙폭")):
            print(f"  {lab}: 최저 {res[:, j].min():.1f} / 하위10% {np.percentile(res[:, j], 10):.1f} / 중앙 {np.median(res[:, j]):.1f} / 상위10% {np.percentile(res[:, j], 90):.1f} / 최고 {res[:, j].max():.1f}")
    if part in ("all", "period"):
        print("\n######## 3. 기간별 (나스닥) ########")
        eq = E.run(NDX)[0]
        holds = {"QQQ": (1 + NDX["r1"]).cumprod(), "QLD": (1 + NDX["r2"]).cumprod(), "TQQQ": (1 + NDX["r3"]).cumprod()}
        rows = []
        for a, b in (("2000-01-03", "2003-12-31"), ("2004-01-02", "2009-12-31"), ("2010-01-04", "2015-12-31"), ("2016-01-04", "2020-12-31"), ("2021-01-04", "2026-11-27")):
            r = {"기간": f"{a[:4]}~{b[:4]}"}
            s = E.stats(eq, a, b)
            r["전략 연"], r["전략 낙폭"] = s["연복리"], s["낙폭"]
            for k, h in holds.items():
                r[f"{k} 연"] = E.stats(h, a, b)["연복리"]
            rows.append(r)
        print(pd.DataFrame(rows).round(1).to_string(index=False))
        ye = eq.resample("YE").last().pct_change() * 100
        print("연도별:", ", ".join(f"{d.year} {v:+.0f}%" for d, v in ye.dropna().items() if d.year >= 2004))
    if part in ("all", "oos"):
        print("\n######## 4. 처음 보는 데이터 (규칙은 그대로) ########")
        rows = []
        IX = E.market("IXIC")
        for lab, m, a, b in (("나스닥 종합 1994~2003 (규칙 만들 때 안 쓴 10년)", IX, "1994-01-03", "2003-12-31"),
                             ("나스닥 종합 2004~2026 (참고)", IX, "2004-01-02", None)):
            eq = E.run(m)[0]
            h1, h2, h3 = (1 + m["r1"]).cumprod(), (1 + m["r2"]).cumprod(), (1 + m["r3"]).cumprod()
            s = E.stats(eq, a, b)
            rows.append({"시장": lab, "전략 연": s["연복리"], "전략 낙폭": s["낙폭"], "1배 보유": E.stats(h1, a, b)["연복리"],
                         "2배 보유": E.stats(h2, a, b)["연복리"], "3배 보유": E.stats(h3, a, b)["연복리"], "3배 낙폭": E.stats(h3, a, b)["낙폭"]})
        SP = E.market("SPX")
        eq = E.run(SP)[0]
        for a, b, lab in (("1994-01-03", "2003-12-31", "S&P500 1994~2003"), ("2004-01-02", None, "S&P500 2004~2026"), ("2010-02-12", None, "S&P500 2010~2026")):
            h1, h2, h3 = (1 + SP["r1"]).cumprod(), (1 + SP["r2"]).cumprod(), (1 + SP["r3"]).cumprod()
            s = E.stats(eq, a, b)
            rows.append({"시장": lab, "전략 연": s["연복리"], "전략 낙폭": s["낙폭"], "1배 보유": E.stats(h1, a, b)["연복리"],
                         "2배 보유": E.stats(h2, a, b)["연복리"], "3배 보유": E.stats(h3, a, b)["연복리"], "3배 낙폭": E.stats(h3, a, b)["낙폭"]})
        print(pd.DataFrame(rows).round(1).to_string(index=False))
    if part in ("all", "mc"):
        print("\n######## 5. 몬테카를로 (현실 종합 조건의 하루 수익을 20일 묶음으로 섞어 10,000번) ########")
        eq = seeds(5, fee=0.002, cash_interest=False, dist_lag=1, noise=0.003)
        r = pd.concat([e[e.index >= A].pct_change().dropna() for e in eq]).to_numpy()
        rng = np.random.default_rng(1)
        blk = 20
        for years in (1, 3, 5):
            nd = 252 * years
            fin, mdd = [], []
            for _ in range(10000):
                starts = rng.integers(0, len(r) - blk, nd // blk + 1)
                path = np.concatenate([r[s:s + blk] for s in starts])[:nd]
                e = np.cumprod(1 + path)
                fin.append(e[-1])
                mdd.append((e / np.maximum.accumulate(e) - 1).min())
            fin, mdd = np.array(fin), np.array(mdd)
            cagr = fin ** (1 / years) - 1
            print(f"  {years}년 뒤 2천만원: 하위10% {2000 * np.percentile(fin, 10):,.0f}만 / 중앙 {2000 * np.median(fin):,.0f}만 / 상위10% {2000 * np.percentile(fin, 90):,.0f}만"
                  f" | 손실 확률 {(fin < 1).mean() * 100:.0f}% | 연20% 이상 확률 {(cagr >= 0.2).mean() * 100:.0f}% | 도중 -50% 이상 빠질 확률 {(mdd <= -0.5).mean() * 100:.0f}%")
    if part in ("all", "ops"):
        print("\n######## 6. 운영 부담 (나스닥, 2004~) ########")
        eq, info = E.run(NDX)
        L = info["Lmain"]
        Lr = L[L.index >= A]
        yrs = (Lr.index[-1] - Lr.index[0]).days / 365.25
        chg = (Lr.diff().abs() >= 0.25).sum()
        tr = [t for t in info["trades"] if NDX["idx"][t[0]] >= pd.Timestamp(A)]
        print(f"  본 전략 비중 조정: 1년 약 {chg / yrs:.0f}번 (한 달 {chg / yrs / 12:.1f}번)")
        print(f"  RSI 반등 매매: 1년 약 {len(tr) / yrs:.1f}번 (매수 1~2번 + 지정가 매도)")
        print(f"  숏(PSQ)을 들고 있던 날: {(Lr < 0).mean() * 100:.1f}% / 레버리지 2배 넘게 들고 있던 날: {(Lr > 2).mean() * 100:.0f}% / 현금 100%였던 날: {(Lr == 0).mean() * 100:.0f}%")
