"""boll_ma3.py의 '일봉 20일선이 5일 동안 2.3% 넘게 내려가는 중'을 안 본 자료로 확인(12/28). 안 본 자료 = 규칙을 찾을 때 뺀 시총 100억 달러 미만 종목(2.5표준편차, 같은 규칙).
결과 보기 전 정함: 가파른 내림이 나머지보다 +1%p 이상이고 2024~25·2026 둘 다 나으면 합격. 속슬 거래와 겹치는 비율도 셈.
결과: 합격이지만 약함. 100억 미만 가파른 내림 +3.63%(82번 승 57%), 나머지 +1.55%. 승률 차이는 없음(57% 대 57%). 가파른 내림 신호의 79%가 속슬 거래와 겹침(나머지 48%)이라 통장에서는 이득이 없음."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy3", "/home/user/claude-code-project/research/strategy2"]; import numpy as np, pandas as pd; SP = sys.argv[1]
if __name__ == "__main__":
    T = pd.read_pickle(f"{SP}/bb/ma.pkl")[2.5]; f = lambda x: f"{x.r.mean():+.2%}({len(x)}, 승{(x.r > 0).mean():.0%})" if len(x) else "없음"; c = -.023; print("시총 모름", int(T.cap.isna().sum()))
    for n, X in (("안 본 것: 100억 미만", T[T.cap < 1e10]), ("찾은 자료: 100억 이상", T[T.cap >= 1e10])):
        s = X["일봉 20"] <= c; u = X["일봉 20"] > 0; v = X.v5 >= .59; print(f"\n[{n}] 전체 {f(X)}\n   가파른 내림 {f(X[s])} | 완만한 내림 {f(X[~s & ~u])} | 오름 {f(X[u])}"); print("  ", " | ".join(f"{k} 가파른 내림 {f(X[m & s])} 나머지 {f(X[m & ~s])}" for k, m in (("24~25", X.d < "2026"), ("26", X.d >= "2026")))); print("   거래량 조건 안", f"가파른 내림 {f(X[v & s])} 나머지 {f(X[v & ~s])}")
    X = T[(T.cap >= 1e10) & (T.d >= "2024-12-24")]; T1 = pd.read_pickle(f"{SP}/bb/alt3.pkl")[0]; W = [(q[0][3], max(z[4] for z in q)) for q in T1.values()]; e = X.e if "e" in X else X.d + pd.Timedelta("3D"); o = np.array([any(a <= y and b >= d for a, b in W) for d, y in zip(X.d, e)]); s = (X["일봉 20"] <= c).values; print("\n속슬 거래와 겹침:", f"가파른 내림 {o[s].mean():.0%} 나머지 {o[~s].mean():.0%}")
