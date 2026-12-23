"""최종 실행 백테스트 리포트 (봇 함수·봇 기본 설정 그대로)"""
import os, sys, warnings
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import numpy as np, pandas as pd
import nasdaq_bot as NB, exec_bt as X, final_engine as E

G = X.load_grids(sys.argv[1]); G.update(X.load_grids(sys.argv[2]))
m = E.market("NDX"); idx = m["idx"]
eng, _ = E.run(m, **NB.PARAMS, cash_interest=False)
real = X.simulate(G, idx, "real", start="2010-02-11")
syn = X.simulate(G, idx, "syn", start="2003-12-31")
real.to_pickle(os.path.join(os.path.dirname(sys.argv[1]), "exec_final_real.pkl"))
syn.to_pickle(os.path.join(os.path.dirname(sys.argv[1]), "exec_final_syn.pkl"))

def row(lab, eq, a, e=None):
    s = E.stats(eq, a, e)
    return f"{lab}: 연 {s['연복리']:.1f}% · 최대낙폭 {s['낙폭']:.0f}% · 월승률 {s['월승률']:.0f}%"

print("=== 실제 가격(2010.2 TQQQ 상장~) ===")
for a in ("2010-02-12", "2014-01-02", "2018-01-02", "2020-01-02", "2022-01-03"):
    print(row(f"{a[:4]}~ 실행", real["eq"], a), "|", row("엔진", eng, a))
print("=== 2004~ (2010 이전은 합성 TQQQ) ===")
print(row("2004~ 실행", syn["eq"], "2004-01-02"), "|", row("엔진", eng, "2004-01-02"))
print(row("2004~2009 실행", syn["eq"], "2004-01-02", "2009-12-31"), "|", row("엔진", eng, "2004-01-02", "2009-12-31"))
ye = syn["eq"].resample("YE").last(); yr = ye.pct_change().dropna()
ee = eng.resample("YE").last().pct_change()
print("연도별 실행/엔진:", " ".join(f"{d.year}:{a*100:+.0f}/{ee.loc[d]*100:+.0f}" for d, a in yr.items()))
print("손실 연도", int((yr < 0).sum()), "/", len(yr), "| 최악", f"{yr.min()*100:.0f}% ({yr.idxmin().year})")
for a, lab in (("2004-01-02", "2004~"), ("2010-02-12", "2010~"), ("2018-01-02", "2018~")):
    src = syn if a < "2010" else real
    t, bal = E.after_tax(src["eq"], a)
    print(f"세후 {lab} (2천만 시작, 22%·250만 공제): 연 {t:.1f}% → {bal/1e8:.2f}억")
# 5년 굴렸을 때 분포 (2004~ 매달 시작)
e = syn["eq"]; mo = e.resample("ME").last()
r5 = (mo.shift(-60) / mo - 1).dropna()
print(f"5년 보유 결과(2004~ 매달 시작 {len(r5)}개): 중앙값 {r5.median()*100:+.0f}% · 하위10% {r5.quantile(0.1)*100:+.0f}% · 최악 {r5.min()*100:+.0f}% · 손실 확률 {(r5<0).mean()*100:.0f}%")
dd = e / e.cummax() - 1
print(f"낙폭 -30% 이상 겪은 기간 비율 {(dd<=-0.3).mean()*100:.0f}% | -50% 이상 {(dd<=-0.5).mean()*100:.0f}%")
print(f"주문 수: 평균 {real.n_ord.mean():.1f}개/일 (최대 {real.n_ord.max()}), 실제 체결 {real.n_fill.mean():.2f}건/일 | 같은 종목 매수·매도 동시 TQQQ {real.bothT.mean()*100:.0f}%·PSQ {real.bothP.mean()*100:.0f}% 날")
dev = (real.wT - real.twE).abs()
print(f"엔진 목표 대비 실제 비중 오차: 평균 {dev.mean()*100:.1f}%p, 10%p 넘는 날 {(dev>0.1).mean()*100:.1f}%")
one = X.simulate(G, idx, "real", start="2010-02-11", sides="one")
nar = X.simulate(G, idx, "real", start="2010-02-11", force_mult=NB.FORCE_NARROW)
print(row("[대안] 한쪽 주문만 2010~", one["eq"], "2010-02-12"))
print(row("[대안] 무조건 ±10% 2010~", nar["eq"], "2010-02-12"))
