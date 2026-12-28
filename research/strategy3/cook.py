"""전략 3 끓이기(12/28 사용자: "됐고 전략 끓여와"). 아직 안 해 본 네 가지를 한꺼번에, 미국 지수·업종 레버리지만(코인·개별 잡주 없음). 비용 0.2%. 최근 3년(2024-01~2026-12-24).
A 월말 효과: 그달 마지막 거래일 종가에 TQQQ, 다음 달 셋째 거래일 종가에 매도. 이웃 = UPRO·TNA·SOXL.
B 3배 업종 주간 되돌림: 정해 둔 지수·업종 3배 상품 중 그 주(5거래일) 본주가 가장 많이 빠진 것을 금요일 종가에 사서 다음 주 마지막 거래일 종가에 매도. 이웃 = 3거래일 보유, 가장 빠진 2개 반씩.
C 반도체는 멀쩡한 나스닥 눌림: 전략 1 규칙(본주 QQQ 4시간봉 RSI 30↓ 50%, 더 낮은 음봉 50%, 40↑+이익 매도, -20% 손절)으로 TQQQ, 단 그 봉에 속스(SOXX) RSI가 30 위일 때만. 이웃 = QQQ RSI 28·32.
D FOMC 전날: 발표 전 거래일 종가에 TQQQ, 발표일 종가에 매도. 이웃 = UPRO·TNA·SOXL. (3년 24번이라 (1)을 못 넘음을 미리 적어 둠.)
합격(결과 보기 전, 모두): (1) 30번 이상, 한 번 +1.5% 이상, 거래 t 2.5 이상(네 개를 한꺼번에 보므로 높임) (2) 2024·2025·2026 모두 플러스 (3) 같은 상품을 아무 날 같은 기간 들고 있던 것보다 +1%p 이상 (4) 이웃 모두 플러스 (5) 속슬 전략 1 거래와 겹침 40% 이하(2년 구간). 통과한 것만 통장으로 봄.
결과: 넷 다 불합격(통장까지 안 감). A TQQQ 35번 +1.11% t 1.0(아무 날 +0.37%), D TQQQ 24번 -0.20%, B 154번 -0.05%(같은 주 전부 산 것 +0.48%보다 못함), C 38번 승 95% +1.29% t 1.6, 겹침 48%, 이웃 28·32는 +0.65·+0.57%. 이웃으로 본 속슬 월말 +2.23%(t 0.9)·속슬 FOMC 전날 +1.91%(24번, t 1.3)은 증거 부족, 지금 고르면 끼워맞추기."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/rsi/validate"]; from core import P, wilder, FEE, np, pd; SP = sys.argv[1]
A0 = pd.read_pickle(f"{SP}/bb/alltime.pkl"); PR, DD = {}, {}
for fl in ("pairs", "pairs2"): p, o = pd.read_pickle(f"{SP}/bb/{fl}.pkl"); PR.update({k: v[0] for k, v in p.items()}); DD.update(o)
day = lambda s: (A0[s] if s in A0 else DD[(s, "d")])["2023-06":"2026-12-24"]
T1 = pd.read_pickle(f"{SP}/bb/alt3.pkl")[0]; W = [(min(u[3] for u in v), max(u[4] for u in v)) for v in T1.values()]
def ov(d, e): m = d >= pd.Timestamp("2024-12-24"); x = np.array([any(a <= q and b >= p for a, b in W) for p, q in zip(d[m], e[m])]); return f"겹침 {x.mean():.0%}({m.sum()}번 중)" if m.sum() else ""
def f(r, d=None, e=None):
    r = pd.Series(np.asarray(r)); s = f"{len(r)}번 승 {(r > 0).mean():.0%} 평균 {r.mean():+.2%} t {r.mean() / r.std() * len(r) ** .5:.1f}" if len(r) > 1 else "0번"
    if d is not None: y = pd.Series(r.values, pd.DatetimeIndex(d)); s += " | " + " ".join(f"{k} {v.mean():+.1%}({len(v)})" for k, v in y.groupby(y.index.year)) + " | " + ov(pd.Series(pd.DatetimeIndex(d)), pd.Series(pd.DatetimeIndex(e)))
    return s
def hold(s, k, pick):
    d = day(s); c = d.c.values; ix = d.index; R = [(ix[i], ix[i + k], c[i + k] / c[i] - 1 - FEE) for i in pick(ix) if i + k < len(c) and ix[i] >= pd.Timestamp("2024-01-01")]; rnd = [c[i + k] / c[i] - 1 - FEE for i in range(len(c) - k) if ix[i] >= pd.Timestamp("2024-01-01")]; return pd.DataFrame(R, columns="d e r".split()), np.mean(rnd)
mend = lambda ix: [i for i in range(len(ix) - 1) if ix[i].month != ix[i + 1].month]
FOMC = pd.to_datetime("2024-01-31 2024-03-20 2024-05-01 2024-06-12 2024-07-31 2024-09-18 2024-11-07 2024-12-18 2025-01-29 2025-03-19 2025-05-07 2025-06-18 2025-07-30 2025-09-17 2025-10-29 2025-12-10 2026-01-28 2026-03-18 2026-04-29 2026-06-17 2026-07-29 2026-09-16 2026-10-28 2026-12-09".split())
fomc = lambda ix: [ix.get_loc(x) - 1 for x in FOMC if x in ix]
for nm, pk, k in (("A 월말 효과", mend, 3), ("D FOMC 전날", fomc, 1)):
    print(f"\n## {nm}")
    for s in ("TQQQ", "UPRO", "TNA", "SOXL"): t, rnd = hold(s, k, pk); print(f"  {s}: {f(t.r, t.d, t.e)} | 아무 날 {rnd:+.2%}")
print("\n## B 3배 업종 주간 되돌림"); U = {v: u for u, v in PR.items() if v in "SOXL TQQQ UPRO TNA FAS LABU ERX CURE NAIL DFEN UTSL DPST YINN KORU GUSH TECL MIDU UDOW EDC WANT RETL DRN".split()}; print("  상품", {v: u for v, u in U.items() if (u, "d") in DD or u in A0})
C = pd.DataFrame({v: day(v).c for v in U}); B = pd.DataFrame({v: (day(u) if (u in A0 or (u, "d") in DD) else day(v)).c for v, u in U.items()}).reindex(C.index); ix = C.index; we = [i for i in range(5, len(ix) - 1) if ix[i].isocalendar()[1] != ix[i + 1].isocalendar()[1] and ix[i] >= pd.Timestamp("2024-01-01")]
for lab, k, n in (("다음 주 끝까지, 1개", None, 1), ("3거래일, 1개", 3, 1), ("다음 주 끝까지, 2개 반씩", None, 2)):
    R = []; rnd = []
    for a, i in enumerate(we):
        j = we[a + 1] if k is None and a + 1 < len(we) else (i + k if k else None)
        if j is None or j >= len(ix): continue
        g = (B.iloc[i] / B.iloc[i - 5] - 1).dropna(); g = g[C.iloc[[i, j]].notna().all().reindex(g.index).fillna(False)]; w = g.nsmallest(n).index; R.append((ix[i], ix[j], np.mean([C[v].iloc[j] / C[v].iloc[i] - 1 - FEE for v in w]), ",".join(w))); rnd.append(np.mean([C[v].iloc[j] / C[v].iloc[i] - 1 - FEE for v in g.index]))
    t = pd.DataFrame(R, columns="d e r w".split()); print(f"  {lab}: {f(t.r, t.d, t.e)} | 같은 주 전부 산 것 {np.mean(rnd):+.2%}" + (f" | 자주 산 것 {t.w.value_counts().head(5).to_dict()}" if lab.startswith("다음 주 끝까지, 1") else ""))
print("\n## C 반도체는 멀쩡한 나스닥 눌림"); Y = dict(pd.read_pickle(f"{SP}/x/yh60.pkl")); pq, ps, pt = P(Y["QQQ"]), P(Y["SOXX"]), P(Y["TQQQ"]); al = lambda p, v: pd.Series(v, p.t).reindex(pt.t).ffill().values; rq, cq, oq, rs = al(pq, pq.r), al(pq, pq.c), al(pq, pq.o), al(ps, ps.r)
def runC(buy, need=True):
    c, H, K, Z = pt.c, pt.h, pt.K, pt.zc; T = []; i = 30; arm = True
    while i < pt.n - 1:
        arm |= rq[i] > buy
        if not (arm and H[i] and rq[i] <= buy and (rs[i] > 30 or not need)): i += 1; continue
        p1 = c[i]; p2 = 0; av = p1; lim = p1 * .8; w = "보유"; x = c[-1]; j = i
        while j + 1 < pt.n:
            j += 1; q = Z[K[j - 1]:K[j]]
            if len(q) and q.min() <= lim: x = q[np.argmax(q <= lim)]; w = "손절"; break
            if H[j]:
                if rq[j] >= 40 and c[j] / av - 1 - FEE > 0: x = c[j]; w = "매도"; break
                if not p2 and cq[j] < oq[j] and rq[j] <= buy and rq[j] < rq[i] and cq[j] < cq[i]: p2 = c[j]; av = 2 / (1 / p1 + 1 / p2)
        T.append((pt.e[i], pt.e[j], .5 * (x / p1 - 1 - FEE) + (.5 * (x / p2 - 1 - FEE) if p2 else 0), w)); arm = w == "매도" and rq[j] > buy; i = j + 1
    return pd.DataFrame(T, columns="d e r w".split())
for b in (30, 28, 32): t = runC(b); print(f"  QQQ RSI {b}: {f(t.r, t.d, t.e)} 손절 {(t.w == '손절').sum()}")
t = runC(30, False); print(f"  참고 속스 조건 없이: {f(t.r, t.d, t.e)}"); print("  자료", pt.t[0], pt.t[-1])
