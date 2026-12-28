"""12/28 사용자 질문: 속슬 30분봉 RSI 21 이하와 60분봉 RSI 26 이하가 겹쳤을 때. 롱(SOXL)과 숏(SOXS, short.py에서 만든 값) 둘 다. 30분봉이 끝날 때, 그때까지 끝난 마지막 60분봉 RSI로 판단하고 둘 다 맞기 시작한 순간에 매수. 비용 0.2%.
합격(결과 보기 전): 한 번 평균이 +0.5% 이상이고 이웃 숫자 대부분이 플러스.
결과: 둘 다 불합격. 롱(1% 익절, 손절 -20%) 54번 승 96% +0.20%, 숏 61번 승 93% -0.39%. 롱 이웃 10개 중 플러스는 3개."""
import sys, io, contextlib; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/rsi/m30"); sys.argv = sys.argv[:2]
with contextlib.redirect_stdout(io.StringIO()): from short import *; import short as SH
b3, b6 = bars(m, "30min"), bars(m, "60min"); r3, r6 = rsi(b3.c), rsi(b6.c); e3 = b3.index + pd.Timedelta("30min"); r6b = pd.Series(r6.values, b6.index + pd.Timedelta("60min")).reindex(e3, method="ffill").values; r3 = r3.values
def sig(a, c): x = (r3 <= a) & (r6b <= c); return e3[np.flatnonzero(x & ~np.r_[False, x[:-1]])]
def side(d):
    for n, c in zip(("H", "L_", "O_", "C_"), "hloc"): setattr(SH, n, d[c].values)
def full(x): return f"{len(x)}번 승 {(x.r > 0).mean():.0%} 평균 {x.r.mean():+.2%} 진 것 {(x.r <= 0).sum()}"
S = sig(21, 26); A = e3[np.sort(np.random.default_rng(1).choice(np.arange(200, len(e3) - 300), 1200, replace=False))]; print("겹친 순간", len(S), "해마다", pd.Series(1, S).groupby(S.year).sum().to_dict())
for n, d in (("롱 SOXL", m), ("숏 SOXS", s)):
    side(d); assert go.__globals__["C_"][0] == d.c.values[0]; print("##", n)
    for st in (.2, .1, .05, .03, 9): x = go(S, .01, st); print(f"1% 익절 손절 {'없음' if st > 1 else f'-{st:.0%}'}: {full(x)} 전액 {np.prod(1 + x.r) - 1:+.0%} | 아무 때 {f(go(A, .01, st, one=False))}")
    x = go(S, .01, .2); print("  진 날", [str(t)[:10] for t, v in zip(x.d, x.r) if v < 0], "해마다", {int(k): f"{(v > 0).mean():.0%} {v.mean():+.2%}({len(v)})" for k, v in x.groupby(x.d.dt.year).r})
    for cap in ("1h", "4h", "1D", "3D", "5D"): print(f"  {cap} 뒤 매도: {f(go(S, 0, .2, cap))} | 아무 때 {f(go(A, 0, .2, cap, one=False))}")
    print("  이웃(1% 익절, 손절 -20% / -5%):", " ".join(f"{a}&{c}: {len(p)}번 {(p.r > 0).mean():.0%} {p.r.mean():+.2%}/{q.r.mean():+.2%};" for a, c in ((19, 26), (20, 25), (20, 26), (21, 24), (21, 25), (21, 27), (21, 28), (22, 26), (23, 26), (24, 28)) for p, q in [(go(sig(a, c), .01, .2), go(sig(a, c), .01, .05))]))
# 롱: 60분봉 RSI 50 이상 + 수익에 매도
o = [];  t6 = b6.index + pd.Timedelta("60min"); free = T[0]; c6, l6, o6, v6 = b6.c.values, b6.l.values, b6.o.values, r6.values
for a in (40, 50):
    o = []; free = T[0]
    for t in S:
        if t < free: continue
        p = m.c.values[T.searchsorted(t) - 1]; i = t6.searchsorted(t, side="right"); w = "보유"; x = c6[-1]
        for j in range(i, len(c6)):
            if l6[j] <= p * .8: x, w = min(o6[j], p * .8), "손절"; break
            if v6[j] >= a and c6[j] / p - 1 > FEE: x, w = c6[j], "매도"; break
        o.append((t, x / p - 1 - FEE, w)); free = t6[min(j, len(t6) - 1)]
    x = pd.DataFrame(o, columns="d r w".split()); print(f"롱, 60분봉 RSI {a} 이상+수익 매도, 손절 -20%: {full(x)} 손절 {(x.w == '손절').sum()} 전액 {np.prod(1 + x.r) - 1:+.0%}")
