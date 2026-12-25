"""12/25 사용자: 속슬처럼 출렁임 심하고 돈 많이 몰리는 3배만. 거르기(결과 보기 전): 3배 ETF 중 최근 60거래일 하루 거래대금 1억 달러 이상 + 2.9년 하루 변동(중간값) 2.5% 이상.
시험: 진짜 240분 RSI(야후 시간봉, 대략), 숫자는 속슬과 똑같이(30/26/40/-20, B는 2차 -5%). 비교 = 아무 봉에서나 사고 같은 매도·손절."""
import sys, os, json, urllib.request as U, numpy as np, pandas as pd; from concurrent.futures import ThreadPoolExecutor; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from others import dl; from add_level import sim4, prep; from both import FEE
T = "SOXL SOXS TQQQ SQQQ SPXL UPRO SPXU SPXS TNA TZA URTY LABU LABD FAS FAZ TECL TECS FNGU BULZ YINN YANG KORU EDC WEBL DPST NAIL CURE DFEN HIBL RETL DRN DUSL TPOR UDOW SDOW TMF TMV MIDU".split()
def day(t):
    try: r = json.load(U.urlopen(U.Request(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?range=3y&interval=1d", headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]; q = r["indicators"]["quote"][0]; d = pd.DataFrame({"c": q["close"], "v": q["volume"]}, pd.to_datetime(r["timestamp"], unit="s")).dropna(); return t, (d.c * d.v)[-60:].mean() / 1e6, d.c.pct_change().abs().median()
    except Exception as e: print(t, repr(e)[:50]); return t, 0, 0
def rnd(p, early, N=400):
    b, r, K, zt, zc = p; c, o, h = b.c.values, b.o.values, b.trd.values; n = len(b); w = np.where(h)[0]; w = w[(w > 30) & (w < n - 40)]; R = []
    for i in np.random.default_rng(3).choice(w, min(N, len(w)), replace=False):
        p0 = c[i]; P = [p0]; x = c[-1]
        for j in range(i + 1, n):
            q = zc[K[j - 1]:K[j]]
            if len(q) and q.min() <= p0 * .8:
                m = np.argmax(q <= p0 * .8); u = np.where(q[:m] <= p0 * .95)[0]
                if early and len(P) == 1 and len(u): P.append(q[u[0]])
                x = q[m]; break
            if early and len(P) == 1 and len(q) and q.min() <= p0 * .95: P.append(q[np.argmax(q <= p0 * .95)])
            if h[j] and r[j] >= 40 and c[j] / (len(P) / sum(1 / y for y in P)) - 1 - FEE > 0: x = c[j]; break
        R.append(sum(.5 * (x / y - 1 - FEE) for y in P))
    return np.array(R)
def job(x):
    t, z = x; p = prep(z); g = z.c.groupby(z.index.date).last().pct_change().abs().max(); return t, sim4(z, .2, 0, p), sim4(z, .2, .05, p), rnd(p, False), rnd(p, True), g, z.c.iloc[-1] / z.c.iloc[0] - 1
f = lambda v: f"{len(v)}번 승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%} 질때 {v[v <= 0].mean() if (v <= 0).any() else 0:+.1%} 전액 {np.prod(1 + v) - 1:+.0%}"
if __name__ == "__main__":
    with ThreadPoolExecutor(8) as e: I = list(e.map(day, T))
    I.sort(key=lambda x: -x[1]); print("거래대금(백만$)·하루변동", [(t, round(m), f"{v:.1%}") for t, m, v in I]); S = [t for t, m, v in I if m >= 100 and v >= .025]; print("통과", S)
    with ThreadPoolExecutor(6) as e: Z = [x for x in e.map(dl, S) if x[1] is not None and len(x[1]) > 3000]
    with Pool(4) as q: O = q.map(job, Z, chunksize=1)
    pd.to_pickle(O, f"{SP}/x/only3x.pkl")
    for t, a, b, ra, rb, g, h in O: w = a.d < "2024-12-20"; y = b.d < "2024-12-20"; print(f"[{t}] 보유 {h:+.0%} 하루 최대 {g:.0%}\n    A {f(a.r)} (2024 {a.r[w].mean():+.2%}, 뒤 2년 {a.r[~w].mean():+.2%}) 아무 때 {ra.mean():+.2%}\n    B {f(b.r)} (2024 {b.r[y].mean():+.2%}, 뒤 2년 {b.r[~y].mean():+.2%}) 아무 때 {rb.mean():+.2%}")
    E = [x for x in O if x[0] != "SOXL"]; A, B = (pd.concat([x[i] for x in E]) for i in (1, 2)); print("## 속슬 뺀 합계", len(E), "종목\n  A", f(A.r).split(" 전액")[0], "아무 때", f"{np.concatenate([x[3] for x in E]).mean():+.2%}", "\n  B", f(B.r).split(" 전액")[0], "아무 때", f"{np.concatenate([x[4] for x in E]).mean():+.2%}", "| B가 나은 종목", sum(x[2].r.sum() > x[1].r.sum() for x in E))
