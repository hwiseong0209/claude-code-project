"""볼린저를 한 종목 전액이 아니라 k종목에 나눠서 속슬과 번갈아 쓰기(12/28). 규칙은 alternate.py '나'와 같음(속슬 1차 신호가 오면 볼린저를 전부 팔고 갈아탐). 전략 3을 나눠 시험하다 비교로 본 것이 더 좋아서 확인함.
결과: 1종목 +1,206%/-42%, 2종목 +1,073%/-40%, 3종목 +1,161%/-40%(월 10.2번), 4종목 +985%, 5종목 +897%. 3종목은 무작위로 골라도 중간 +1,144%, 하위 10% +1,044%로 전략 1만(+618%)보다 100% 나음. 볼린저 몫 1.83배, 제일 좋은 3번을 빼도 1.35배(1종목은 0.89배). 2026 하반기는 0.71배로 약함. 새벽 신호를 아침 7시에 처리하면 3종목 +831%/-40%(무작위 중간 +863%)."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy3"); from alt3k import *
if __name__ == "__main__":
    T1, V, X2, C, O_ = pd.read_pickle(f"{SP}/bb/alt3.pkl"); _, _, Y, _, _ = pd.read_pickle(f"{SP}/bb/alt.pkl"); Y = Y.assign(st=2, p=[C[s].iloc[max(C[s].index.searchsorted(d, side="right") - 1, 0)] for s, d in zip(Y.s, Y.d)]); g = np.random.default_rng(7); base = altk(T1, X2.iloc[:0], "dv", C, O_)[1]
    for n, X in (("제때", X2), ("새벽은 아침 7시", Y)):
        for k in (1, 2, 3, 4, 5):
            T, e = altk(T1, X, "dv", C, O_, k); repk(f"{n} {k}종목", T, e, C); b = np.sort(T[T.st == 2].r.values / k); w = np.array([altk(T1, X.assign(z=g.random(len(X))), "z", C, O_, k)[1] for _ in range(25)]); print(f"     볼린저 몫 {np.prod(1 + b):.2f}배, 제일 좋은 3번 빼면 {np.prod(1 + b[:-3]):.2f}배 | 무작위 중간 {np.median(w) - 1:+.0%} 하위10% {np.quantile(w, .1) - 1:+.0%} 나음 {(w > base).mean():.0%}")
