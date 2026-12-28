"""koru.py에 이어(12/28). 통장을 나눠 보니 KORU를 먼저 샀다가 속슬 신호로 갈아타며 판 10번이 평균 -4.91%로 통장을 깎았고, 안 겹친 9번은 +10.97%. 이것을 본 뒤 떠올린 규칙이라 끼워맞추기 위험이 있음을 적어 둠.
규칙: KORU 1차 신호가 난 봉에 속슬 4시간봉 RSI가 40 이상(반도체는 아직 안 빠짐)일 때만 KORU를 삼. 나머지는 koru.py와 같음.
합격(결과 보기 전, 모두): (1) 통장이 거르지 않은 것(+923%)보다 +50%p 이상, 최대 낙폭이 더 깊지 않음 (2) 이웃 35·45도 +923%보다 높음 (3) 같은 거르기를 TQQQ에 써도 통장(+738%)이 좋아짐(안 본 상품) (4) 거른 KORU 거래가 아무 때 산 것(같은 매도 규칙) 40번의 95% 위.
결과: 불합격. RSI 40 이상만: 6번 +9.99%인데 통장 +923%로 같음, 35는 +800%, 45는 +770%, TQQQ에 쓰면 +738% -> +688%로 나빠짐. 거르면 횟수만 줄어듦. 거르지 않은 KORU 그대로가 나음."""
import sys, os; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from tqqq_luck import *
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    T1, _, _, C0, _ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); ps = P(pd.read_pickle(f"{SP}/x/J.pkl")); sr = pd.Series(ps.r, ps.e); g = np.random.default_rng(23); W = [(min(u[3] for u in v), max(u[4] for u in v)) for v in T1.values()]
    Y = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); zt = Y["TQQQ"]; zt = pd.DataFrame(zt.values, zt.index.tz_localize(None), columns=zt.columns)
    for nm, z in (("KORU", O[("KORU", "h")]), ("TQQQ(안 본 상품)", zt)):
        pk = P(z); C = {"SOXL": C0["SOXL"], "TQQQ": pd.Series(z.c.values, z.index + pd.Timedelta("1h"))}; X = trades(pk, pk.r, pk.c, pk.o); X["sx"] = sr.reindex(X.d, method="ffill").values; e0, d0, *_ = acct(T1, X, C); print(f"## {nm}: 거르지 않음 통장 {e0:+.0%} 낙폭 {d0:.0%} ({len(X)}번 {X.r.mean():+.2%})")
        for th in (35, 40, 45):
            x = X[X.sx >= th]; e, dd, used, cut, T = acct(T1, x, C); ov = np.array([any(a <= q and b >= p for a, b in W) for p, q in zip(x.d, x.e)]); print(f"   속슬 RSI {th} 이상일 때만: {len(x)}번 승 {(x.r > 0).mean():.0%} 평균 {x.r.mean():+.2%} 겹침 {ov.mean():.0%} | 통장 {e:+.0%} 낙폭 {dd:.0%} 산 것 {used} 갈아탐 {cut}")
        x = X[X.sx >= 40]; ok = np.flatnonzero(pk.h & (pk.e >= pd.Timestamp("2024-12-30")) & (pk.e <= pd.Timestamp("2026-11-24")) & (sr.reindex(pk.e, method="ffill").values >= 40)); M = [at(pk, pk.r, pk.c, pk.o, g.choice(ok, len(x), replace=False)).r.mean() for _ in range(40)]; print(f"   아무 때(속슬 RSI 40↑인 때) 산 것 한 번 중간 {np.median(M):+.2%} 95% {np.quantile(M, .95):+.2%} | 거른 신호 {x.r.mean():+.2%}")
