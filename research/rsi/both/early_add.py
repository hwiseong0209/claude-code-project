"""12/25 사용자 생각(확정): 손절 = 1차가 -20% 고정, 2차를 일찍(-X%에 닿으면) 사기. 매도 그대로. 봐야 할 것: -3~-10%가 고르게 좋은가(한 숫자만 좋으면 탈락), 2년 앞/뒤·2024·39종목 모두 나은가, 39종목 차이의 t(주별로 묶음)."""
import sys, os, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from add_level import sim4, prep, s
L = (0, .02, .03, .04, .05, .06, .07, .08, .10)
def job(x): z = x[1]; k = max(.1, z.c.resample("1D").last().dropna().pct_change().abs().median() / .04); p = prep(z); return [sim4(z, .2 * k, l * k, p).assign(k=k, tk=x[0]) for l in L]
if __name__ == "__main__":
    D = pd.read_pickle(f"{SP}/x/yh60.pkl"); J = pd.read_pickle(f"{SP}/x/J.pkl"); Y = D[0][1]; pj, py = prep(J), prep(Y)
    with Pool(4) as q: O = q.map(job, D[1:], chunksize=1)
    V = [pd.concat([x[i] for x in O]).assign(q=lambda t: t.r / t.k) for i in range(len(L))]; base = V[0].groupby(V[0].d.dt.to_period("W")).q.sum(); W0 = pd.Series({x[0].tk.iloc[0]: x[0].r.sum() for x in O})
    for i, l in enumerate(L):
        a, u, v = sim4(J, .2, l, pj), sim4(Y, .2, l, py), V[i]; w = u[u.d < "2024-12-20"]; m = a.d < "2025-12-24"; t = np.nan; b = 0
        if l: g = v.groupby(v.d.dt.to_period("W")).q.sum(); dd = g.sub(base, fill_value=0); t = dd.mean() / dd.std() * len(dd) ** .5; b = int(sum(x[i].r.sum() > W0[x[i].tk.iloc[0]] for x in O))
        print(f"{'지금 ' if not l else f'-{l:.0%}'} | 2년 {len(a)}번 승 {(a.r > 0).mean():.0%} 평균 {a.r.mean():+.2%} (앞 {a.r[m].mean():+.2%} 뒤 {a.r[~m].mean():+.2%}) 질때 {a.r[a.r <= 0].mean():+.1%} 최악 {a.r.min():+.1%} 두 번 다 산 거래 {(a.n == 2).sum()} 전액 {np.prod(1 + a.r) - 1:+.0%} 큰3번빼면 {np.sort(a.r.values)[:-3].mean():+.2%} | 2024 평균 {w.r.mean():+.2%} 전액 {np.prod(1 + w.r) - 1:+.0%} | 2.9년 전액 {np.prod(1 + u.r) - 1:+.0%} 낙폭 {(np.cumprod(1 + u.r) / np.maximum.accumulate(np.r_[1, np.cumprod(1 + u.r)])[1:] - 1).min():.0%} | 39종목 {v.q.mean():+.2%} 나은 종목 {b} t {t:.1f}")
    a, z = sim4(J, .2, 0, pj), sim4(J, .2, .05, pj); print("돈 줄여 손실 맞추기(질 때 평균 같게): -5% 방식은", round(2000 * a.r[a.r <= 0].mean() / z.r[z.r <= 0].mean()), "만원, 한 번 평균", round(2000 * a.r.mean()), "vs", round(2000 * a.r[a.r <= 0].mean() / z.r[z.r <= 0].mean() * z.r.mean())); z["key"] = z.d; mm = a.merge(z, on="d", suffixes=("0", "5")); df = mm[(mm.r0 - mm.r5).abs() > 1e-9]; print("같은 신호 중 달라진 것", len(df), "나아진", int((df.r5 > df.r0).sum()), "나빠진", int((df.r5 < df.r0).sum()), "합", f"{(df.r5 - df.r0).sum():+.1%}", "제일 큰 2개 빼면", f"{(df.r5 - df.r0).nlargest(99).iloc[2:].sum():+.1%}")
