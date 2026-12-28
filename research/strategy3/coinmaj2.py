"""coinmaj.py의 D(공포 점수)를 배율만 낮춰 다시 봄(12/28, 다섯 번째 시도). 결과를 본 뒤 떠올린 것이라 판정은 한 번도 안 본 코인 10개로만 함: DOT UNI ATOM ETC BCH FIL NEAR TRX XLM AAVE(2022년 이전부터 선물이 있던 큰 것, 성적 안 봄).
바꾼 것은 배율 하나: 1배(손절은 코인 -20%). 2배(손절 코인 -10%)는 이웃으로 적음. 점수·경계 비율(위 11%)·매도 방법은 그대로.
합격(결과 보기 전, 안 본 코인 1배, 2024-12-24~2026-11): (1) 한 번 +1.5% 이상이고 점수 낮은 나머지보다 +1%p 이상 (2) 우연 1% 아래 (3) 2025·2026 모두 플러스 (4) 제일 좋은 주를 빼도 플러스, 주 t 2 이상 (5) 돈을 3등분해 따로 굴린 통장이 비트코인 보유와 현금보다 낫고 낙폭 -30%보다 얕음.
결과: 불합격. 안 본 코인 1배 182번 +1.06%(기준 +1.5%), 나머지 -0.05%, 우연 1.6%, 2025 +3.7% 2026 -2.2%, 통장 +8%/-40%(비트코인 보유 -37%/-56%). 2배 +2.01%(214번). 먼저 본 코인 1배는 +0.08%."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3"]; import coinmaj as M; from coinmaj import *
def port(B, k=3):
    eq = 1.; cash = 1.; H = []; V = [1.]
    for r in B.sort_values(["d", "점수"], ascending=[True, False]).itertuples():
        for o in sorted([o for o in H if o[0] <= r.d]): cash += o[1] * (1 + o[2]); H.remove(o); V.append(cash + sum(q[1] for q in H))
        eq = cash + sum(q[1] for q in H)
        if len(H) < k and r.s not in [q[3] for q in H]: m = min(eq / k, cash); cash -= m; H.append((r.e, m, r.r, r.s))
    for o in sorted(H): cash += o[1] * (1 + o[2]); H = [q for q in H if q is not o]; V.append(cash + sum(q[1] for q in H))
    V = np.array(V); return V[-1] - 1, (V / np.maximum.accumulate(V) - 1).min()
if __name__ == "__main__":
    T1 = pd.read_pickle(f"{SP}/bb/alt3.pkl")[0]; u = lambda t: pd.Timestamp(t, tz="America/New_York").tz_convert("UTC").tz_localize(None); WU = [(u(min(q[3] for q in v)), u(max(q[4] for q in v))) for v in T1.values()]; g = np.random.default_rng(6)
    for nm, fl in (("안 본 코인 10개(판정)", "maj2"), ("먼저 본 코인 10개(참고)", "maj")):
        O = pd.read_pickle(f"{SP}/coin/{fl}.pkl"); names = sorted(O); bs = {s: b4(O[s]) for s in names}; PX = {s: pd.Series(b.c.values, b.index + pd.Timedelta("4h")) for s, b in bs.items()}
        for lv in (1, 2):
            M.LV, M.CO, M.FU = lv, .0008 * lv, .0003 * lv; X = score(pd.concat([D1(O[s], bs[s]).assign(s=s) for s in names]).dropna(subset=F4)); t = X.점수.quantile(.89); G = once(X[X.점수 >= t]); L = once(X[(X.점수 < t) & (X.d >= "2024-12-24")])
            if lv == 1: judge(f"{nm} 1배", G, PX, WU, g, names); print("나머지", f(L)); B = G[G.d >= "2024-12-24"]; print("통장 3등분 %+.0f%% 낙폭(끝난 거래 기준) %.0f%%" % tuple(100 * q for q in port(B)))
            else: print(f"{nm} 2배: {f(G[G.d >= '2024-12-24'])} 나머지 {f(L)}")
    b = pd.read_pickle(f"{SP}/coin/maj.pkl")["BTCUSDT"].c["2024-12-24":]; print("비트코인 보유", f"{b.iloc[-1] / b.iloc[0] - 1:+.0%} 낙폭 {(b / b.cummax() - 1).min():.0%}")
