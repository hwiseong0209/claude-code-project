"""12/28 사용자: "승률 90 넘는 애들 다 쓰면 되는거 아니냐? 원트 TECL TQQQ 유프로 코루, 대신 우선순위를 두면 되잖아".
한 통장, 전략 1 규칙 그대로(상품마다 자기 4시간봉 RSI). 우선순위가 높은 신호가 오면 낮은 것을 팔고 갈아탐, 낮은 신호는 무시. 비중은 지금처럼 1차 50%·2차 50%.
가. 사용자 목록: 속슬 > KORU > UPRO > TQQQ > TECL > WANT (하루당 순서), 최근 2년.
나. 미리 정한 공정한 시험(판정은 이것으로): 2025년 거래만 보고 하루당 상위 5개를 고르고 그 순서로 우선순위, 2026년 통장만 잼. 합격 = 2026년 수익이 속슬만(2026)보다 높고 최대 낙폭이 3%p 넘게 안 깊어짐.
다. 참고: 3배 20개 전부를 2025년 하루당 순서로.
결과: 불합격. 승률 90% 이상은 20개 중 17개(규칙이 작은 이익에 팔아서 생기는 것, 상품을 가려 주지 못함). 가. 2년 +764%/-46%(속슬>KORU +923%/-38%보다 나쁨), KORU 빼면 +551%/-46%(속슬만 +618%/-36%보다 나쁨). 나. 2025 상위 5개(NUGT KORU UPRO NAIL WANT)로 2026: +87%/-47% vs 속슬만 +204%/-26%. 다. 20개 전부 2026: +75%/-43%, 월 9.8번. 사용자 목록 2026 +264%/-27%는 2026까지 보고 고른 것이라 판정에 못 씀. 상품을 늘리면 거래는 늘지만 갈아타며 판 손해와 약한 상품의 손절이 쌓임.
12/28 사용자 "포지션중이면 안갈아타는조건으로"(sw=False, 동시면 우선순위): 모두 더 나쁨. 2년: 속슬+KORU +532%, 속슬+UPRO +335%, 6개 +191%/-46%(속슬 43번 중 19번만 삼), KORU 빼고 +255%. 2026: 속슬+KORU +269%(갈아탐 +301%), 6개 +52%/-43%, 2025 상위 5개 -46%/-67%, 20개 -38%/-57%. 약한 상품을 들고 있느라 속슬 신호를 놓침.
12/28 사용자 "코루 대신 유프로 넣으면 안정성이 추가되나"(갈아탐, 2년): 속슬만 +618%/-36% 가장 나쁜 달 -11.6% 쉰 달 7 월 출렁임 17.7%. +KORU +923%/-38% -16.7% 쉰 달 4 19.3%. +UPRO +692%/-36% -12.6% 쉰 달 3 16.9%. +KORU+UPRO +944%/-38% -17.6% 쉰 달 2 18.5%. 손해 본 달은 모두 2/24(25-03, 26-10). UPRO는 쉬는 달을 작은 이익으로 메울 뿐 큰 낙폭은 못 줄임.
12/28 사용자 "속슬>유프로>코루 순서": 2년 +685%/-38% 가장 나쁜 달 -17.6% 쉰 달 2, 2026 +230%/-27%. 속슬>UPRO(+692%/-36%, -12.6%)보다 나쁨: 맨 뒤 KORU는 13번만 사는데 26-10 손절이 들어가 나쁜 달만 깊어짐. 속슬>KORU>UPRO는 +944%/-38%, 2026 +320%."""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()): from tqqq import *
from stop_common import U20
def macct(TR, C, pri, t0="2024-12-24", sw=True):
    ev = sorted([(x.d, x.e, s, x.legs) for s, X in TR.items() for x in X[X.d >= t0].itertuples()], key=lambda a: (a[0], pri[a[2]])); E = 1.; cur = None; out = []; cut = 0; used = {s: 0 for s in TR}
    def done(h, t=None):
        nonlocal E; a = .5 * h[4]; g = 0; q = C[h[2]]
        for d, e, r, p in h[3]:
            if t is not None and d >= t: continue
            if t is not None and e > t: r = q.iloc[q.index.searchsorted(t, side="right") - 1] / p - 1 - FEE; e = t
            g += .5 * r; out.append((d, e, a, r, h[2], p))
        E = h[4] * (1 + g)
    for h in ev:
        if cur and cur[1] <= h[0]: done(cur); cur = None
        if cur is None: cur = (*h, E); used[h[2]] += 1
        elif sw and pri[h[2]] < pri[cur[2]]: done(cur, h[0]); cut += 1; cur = (*h, E); used[h[2]] += 1
    if cur: done(cur)
    T = pd.DataFrame(out, columns="d e a r s p".split()); v = mtm(T, C); v = v[v.index >= t0]; v = v / v.iloc[0]; return E - 1, (v / v.cummax() - 1).min(), used, cut, v
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    R = pd.read_pickle(f"{SP}/stop_trend.pkl"); TR = {k: R[k][0] for k in R}; C0 = pd.read_pickle(f"{SP}/bb/alt3.pkl")[3]; C = {"SOXL": C0["SOXL"], **{k: pd.Series(O[(k, "h")].c.values, O[(k, "h")].index + pd.Timedelta("1h")) for k in U20}}
    pd_ = lambda X: X.r.mean() / ((X.e - X.d).dt.total_seconds() / 86400).mean(); show = lambda n, r, t0="2024-12-24": print(f"{n}: {r[0]:+.0%} 낙폭 {r[1]:.0%} | 산 것 {sum(r[2].values())}번(월 {sum(r[2].values()) / (24 if t0 < '2025' else 12):.1f}) {{{', '.join(f'{k} {v}' for k, v in r[2].items() if v)}}} | 갈아탐 {r[3]}번")
    print("승률 90% 이상인 3배 상품 수(최근 2년):", sum((TR[k].r > 0).mean() >= .9 for k in U20), "/ 20")
    for n, L in (("속슬만", ["SOXL"]), ("속슬 > KORU", ["SOXL", "KORU"]), ("가. 속슬 > KORU > UPRO > TQQQ > TECL > WANT", ["SOXL", "KORU", "UPRO", "TQQQ", "TECL", "WANT"]), ("KORU 빼고", ["SOXL", "UPRO", "TQQQ", "TECL", "WANT"])): show(n + " (2년)", macct({k: TR[k] for k in L}, C, {k: i for i, k in enumerate(L)}))
    y5 = {k: pd_(TR[k][TR[k].d.dt.year == 2025]) for k in U20}; top = sorted(y5, key=y5.get, reverse=True); print("2025년만 보고 고른 순서:", [(k, f"{y5[k]:+.2%}") for k in top[:8]])
    for n, L in (("속슬만", ["SOXL"]), ("나. 2025 상위 5개", ["SOXL"] + top[:5]), ("사용자 목록", ["SOXL", "KORU", "UPRO", "TQQQ", "TECL", "WANT"]), ("다. 20개 전부", ["SOXL"] + top)): show(n + " (2026년만)", macct({k: TR[k] for k in L}, C, {k: i for i, k in enumerate(L)}, t0="2026-01-01"), "2026")
