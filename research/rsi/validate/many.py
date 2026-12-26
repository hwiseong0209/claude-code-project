"""12/26 사용자 생각: 전략(또는 종목)을 여러 개 넣으면 매매 횟수가 늘어난다. 전략 1(2차 열어둠)을 여러 3배 상품에 같이 돌릴 때: 횟수, 겹치는 정도, 손절이 몰리는지, 돈을 똑같이 나눴을 때 결과. 2024-12-24~, 비중 기준, 수수료 뺌."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from mdd_mtm import *
A0 = pd.Timestamp("2024-12-24"); N = {"SOXL": L[0][1], **{n: p for n, p in L[2:]}}; nz = lambda x: x.tz_localize(None) if getattr(x, "tzinfo", None) else x
T, Q = {}, {}
for n, p in N.items():
    g = g3(p, 40, None, 999, 30); g["d"] = [nz(x) for x in g.d]; g["e"] = g.d + pd.to_timedelta(g.day, unit="D"); T[n] = g[g.d >= A0].reset_index(drop=True); q = path(p, 999, 30).e; q.index = pd.DatetimeIndex([nz(x) for x in q.index]); q = q.groupby(q.index.normalize()).last()[A0:]; Q[n] = q / q.iloc[0]
Q = pd.DataFrame(Q).ffill().dropna(); y = (Q.index[-1] - Q.index[0]).days / 365.25; f = lambda e: f"{e.iloc[-1] - 1:+.0%} 낙폭 {d_(e):.0%}"
for n, g in T.items(): print(f"{n}: {len(g)}번 (한 달 {len(g) / y / 12:.1f}번) 한 번 평균 {g.r.mean():+.2%} 손절 {(g.why == '손절').sum()} | {f(Q[n])}")
for S in (["SOXL"], ["SOXL", "KORU"], ["SOXL", "TQQQ"], ["SOXL", "KORU", "TECL", "TQQQ"]):
    z = Q[S].mean(axis=1); r = Q[S].pct_change().mean(axis=1).fillna(0); print("돈 똑같이 나눔", S, "거래", sum(len(T[s]) for s in S), f"한 달 {sum(len(T[s]) for s in S) / y / 12:.1f}번 |", f(z), "| 매일 다시 맞추면", f((1 + r).cumprod()))
a = T["SOXL"]
for n in ("KORU", "TECL", "TQQQ"): b = T[n]; o = [any((a.d <= e) & (a.e >= d)) for d, e in zip(b.d, b.e)]; print(n, f"거래 {len(b)}번 중 속슬도 들고 있던 것 {np.mean(o):.0%}")
s = pd.concat([g[g.why == "손절"].assign(n=k) for k, g in T.items()]).sort_values("e"); print("손절 날짜", [(str(x)[:10], k, f"{r:+.0%}") for x, k, r in zip(s.e, s.n, s.r)])
