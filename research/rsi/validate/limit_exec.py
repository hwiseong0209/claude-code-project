"""12/28 사용자: "가격을 기준으로해 1차매수같은것도 싹다 가격기준으로 매도도 가격기준으로 걸어놓게해줘 지정가매수든지 매도던지".
전략 1은 봉이 끝날 때 종가로 판단. RSI는 종가에 따라 한 방향으로만 움직이므로 'RSI 30 이하로 끝남' = '종가가 X30 이하로 끝남'이고, X30은 봉이 시작될 때 이미 정해짐.
지정가로 하면 봉 중간에 가격이 X30을 한 번이라도 건드리면 체결됨(끝에 다시 올라가도). 그래서 결과가 달라질 수 있어 따로 시험.
지정가판: 봉 시작 때 X30(1차), X2 = min(1차 RSI가 되는 값, 1차 가격, 그 봉 시가)(2차), S = max(X40, 평단x(1+수수료))(매도), 손절가 = 1차 x0.8.
1시간봉 저가·고가로 체결 확인(시가가 이미 넘어 있으면 시가에 체결). 같은 1시간봉 안에서는 손절 > 2차 > 매도 순. 매도 뒤 바로 다시 살 수 있음, 손절 뒤에는 종가 RSI가 30 위로 가야 다시.
같은 야후 60분봉으로 종가판(tqqq.trades)과 나란히. 최근 2년, 비용 0.2%.
합격(결과 보기 전): (1) 속슬: 지정가판 한 번 평균이 종가판보다 1%p 넘게 나쁘지 않고 손절이 1번 넘게 늘지 않음 (2) 다른 3배 20개: 한 번 평균 차이(지정가-종가)의 중간값이 -0.5%p 위.
결과: 속슬 종가판 49번 +4.06% 손절 5 하루당 +1.91% -> 지정가판 82번 +1.25% 손절 8 하루당 +0.89% (1) 불합격. UPRO +1.67% -> +0.21%. KORU 지정가판 +19.71%는 야후 1시간봉 가짜 가격(2026-07-14 16시 시가·저가 1.20, 앞뒤 24) 때문(그 한 번 +953%); 빼면 약 +1.0%로 종가판 +4.51%보다 나쁨. 다른 20개 차이 중간 -0.66%p, 나은 것 7/20 -> (2) 불합격. 지정가로 미리 걸면 봉 중간에 잠깐 찍고 올라간 것까지 사고, 매도는 너무 일찍 됨. 손절만 미리 걸어 두는 건 원래 규칙(1분봉)과 거의 같음."""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()): from tqqq import *
from many_pri import U20
def ws(c, n=14):
    x = np.diff(c, prepend=c[0]); u, w = np.clip(x, 0, None), np.clip(-x, 0, None); U = np.full(len(c), np.nan); W = U.copy(); U[n], W[n] = u[1:n + 1].mean(), w[1:n + 1].mean()
    for i in range(n + 1, len(c)): U[i], W[i] = (U[i - 1] * (n - 1) + u[i]) / n, (W[i - 1] * (n - 1) + w[i]) / n
    return U, W
def px(U, W, c, t):
    """다음 봉 종가가 얼마면 RSI가 t가 되나(U, W, c는 앞 봉까지)"""
    now = 100 * U / (U + W) if U + W else 50
    return c + 13 * (W * t / (100 - t) - U) if t >= now else c - 13 * (U * (100 - t) / t - W)
def rsi_at(U, W, c, x): u, w = (13 * U + max(x - c, 0)) / 14, (13 * W + max(c - x, 0)) / 14; return 100 * u / (u + w) if u + w else 50
def lim(p, z, buy=30, sell=40):
    U, W = ws(p.c); c, r, H, n = p.c, p.r, p.h, p.n; zo, zh, zl = z.o.values, z.h.values, z.l.values; zt = z.index.values; st = np.searchsorted(zt, p.t.values); en = np.searchsorted(zt, p.e.values)
    T = []; arm = True; pos = None
    for j in range(31, n):
        if not H[j]:
            continue
        a, b = st[j], en[j]; cp = c[j - 1]
        if pos is None and arm:
            X = px(U[j - 1], W[j - 1], cp, buy)
            for k in range(a, b):
                if zl[k] <= X: f = min(zo[k], X); pos = dict(p1=f, r1=rsi_at(U[j - 1], W[j - 1], cp, f), p2=0, av=f, d=p.t[j], j=j, k=k); break
            if pos is None:
                arm |= r[j] > buy; continue
            a = pos["k"] + 1
        elif pos is None:
            arm |= r[j] > buy; continue
        if pos["j"] < j or a > st[j]:
            L = pos["p1"] * .8; X2 = min(px(U[j - 1], W[j - 1], cp, pos["r1"]), pos["p1"], zo[st[j]]) if pos["j"] < j else -1; out = None
            for k in range(a, b):
                if zl[k] <= L: out = (min(zo[k], L), "손절", k); break
                if not pos["p2"] and X2 > 0 and zl[k] <= X2: pos["p2"] = min(zo[k], X2); pos["av"] = 2 / (1 / pos["p1"] + 1 / pos["p2"]); continue
                S = max(px(U[j - 1], W[j - 1], cp, sell), pos["av"] * (1 + FEE) * 1.0001)
                if zh[k] >= S: out = (max(zo[k], S), "매도", k); break
            if out:
                x, w, k = out; v = .5 * (x / pos["p1"] - 1 - FEE) + (.5 * (x / pos["p2"] - 1 - FEE) if pos["p2"] else 0); T.append((pos["d"], z.index[k], v, w, pos["p2"] > 0)); arm = w == "매도"; pos = None
                if w == "손절": arm = r[j] > buy
    X = pd.DataFrame(T, columns="d e r w two".split()); return X[X.d >= "2024-12-24"].reset_index(drop=True)
if __name__ == "__main__":
    O = {}
    for fl in ("pairs", "pairs2"): O.update(pd.read_pickle(f"{SP}/bb/{fl}.pkl")[1])
    D = []
    for s in ["SOXL"] + [u for u in U20 if u != "SOXL"]:
        z = O[(s, "h")]; p = P(z); A = trades(p, p.r, p.c, p.o); B = lim(p, z)
        D.append((s, len(A), A.r.mean(), (A.w == "손절").sum(), len(B), B.r.mean(), (B.w == "손절").sum()))
        if s in ("SOXL", "KORU", "UPRO"): print(f"## {s} 종가판: {f(A)}\n   지정가판: {f(B)}")
    D = pd.DataFrame(D, columns="s n1 a1 s1 n2 a2 s2".split()).set_index("s"); D["차"] = D.a2 - D.a1; print(D.round(4).to_string()); print("다른 20개 차이 중간", f"{D.차.drop('SOXL').median():+.2%}", "평균", f"{D.차.drop('SOXL').mean():+.2%}", "지정가판이 나은 것", f"{(D.차.drop('SOXL') > 0).sum()}/20")
