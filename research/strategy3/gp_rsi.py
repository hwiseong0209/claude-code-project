"""12/29 사용자: "120분봉기준 rsi 33언더이면서 골드포켓일때 백테스팅해봐 속슬".
규칙(결과 보기 전에 정함). 자료 = 폴리곤 15분봉(뉴욕 4~20시) -> 120분봉(짝수 시 시작, 토스와 같은 맞춤. 토스의 밤 주간거래 봉은 없음).
  RSI(14, 와일더) = 120분봉 종가.
  파동: 바로 앞 봉까지 80봉(약 10거래일) 안의 가장 높은 고가 H, 그 H 앞쪽(같은 80봉 안)의 가장 낮은 저가 L. 오름 H/L-1 >= 20%여야 함.
  골든 포켓 = H - 0.65(H-L) ~ H - 0.618(H-L).
  매수 = 120분봉 종가가 골든 포켓 안이고 RSI < 33 -> 그 종가에 삼.
  매도(흔한 관습 그대로): 이전 고점 H에 지정가 익절(봉 고가가 H 이상이면 H에 팔림), 종가가 0.786 아래면 그 종가에 손절,
       5거래일(40봉) 지나면 그 종가에. 수수료 왕복 0.2%. 한 번에 하나.
  참고(합격 판단에는 안 씀): 전략 1처럼 'RSI 40 이상 + 이익'에 파는 판.
기간 = 2025-01-01 ~ 2026-12-24 (폴리곤 무료 자료가 2024-12-30부터라 앞 며칠은 RSI 준비).
합격 기준(결과 전에 적음):
  1 보유 하루당 +1% 이상(한 번 평균 / 평균 보유 달력 일수).
  2 거래 20번 이상(아니면 '확실하지 않음').
  3 아무 봉에서 같은 봉 수만큼 들고 있던 것 1000번의 95%보다 나음.
  4 2025, 2026 각각 평균 플러스.
  5 이웃 8개(RSI 30/36, 포켓 넓게 0.5~0.786, 봉 안에서 포켓에 닿기만, 80봉 대신 60/100, 오름 15%/30%) 중 7개 이상 플러스.
  6 안 본 3배 8개(KORU UPRO TQQQ TECL TNA FAS LABU NAIL): 평균 플러스, 절반 이상 플러스.
  7 (통과 때만) 전략 1(속슬 4시간 RSI)과 겹치는 정도와 통장.
결과(RSI 33): 2년 3번, 이웃 5/8 -> 확실하지 않음/불합격.
12/29 사용자 "그러면 rsi규칙 빼봐" -> 인자 norsi: RSI 조건 없이 골든 포켓만. 기준은 위와 같고, 이웃은 RSI 둘을 빼 6개 중 5개 이상 플러스.
"""
import sys, numpy as np, pandas as pd
SP = sys.argv[1]; FEE = .002; A0, A1 = pd.Timestamp("2025-01-01"), pd.Timestamp("2026-12-24 20:00")
def load():
    Z = pd.read_pickle(f"{SP}/gp/m15.pkl"); Z.update({k: v for k, v in pd.read_pickle(f"{SP}/pg/m15.pkl").items() if k[0] in ("KORU", "UPRO", "TQQQ")}); return {k[0]: v for k, v in Z.items()}
def bars120(z):
    z = z[(z.index.hour >= 4) & (z.index.hour < 20) & (z.index.weekday < 5)]; g = z.groupby(z.index.floor(pd.Timedelta(hours=2)))
    return pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last()})
def rsi(c, n=14):
    d = np.diff(c, prepend=c[0]); up, dn = np.maximum(d, 0), np.maximum(-d, 0); a, b = np.zeros(len(c)), np.zeros(len(c)); a[n], b[n] = up[1:n + 1].mean(), dn[1:n + 1].mean()
    for i in range(n + 1, len(c)): a[i] = (a[i - 1] * (n - 1) + up[i]) / n; b[i] = (b[i - 1] * (n - 1) + dn[i]) / n
    r = 100 - 100 / (1 + a / np.where(b == 0, 1e-12, b)); r[:n + 1] = 50; return r
def trades(b, rb=33, z0=.618, z1=.65, W=80, rise=.2, touch=False, exit_="fib"):
    o, h, l, c, t = b.o.values, b.h.values, b.l.values, b.c.values, b.index; R = rsi(c); T = []; i = W
    while i < len(c) - 1:
        if not (A0 <= t[i] <= A1): i += 1; continue
        w0 = i - W; hi = w0 + int(np.argmax(h[w0:i])); H = h[hi]; lo = w0 + int(np.argmin(l[w0:hi + 1])); L = l[lo]
        if H / L - 1 < rise or not (R[i] < rb): i += 1; continue
        top, bot, s786 = H - z0 * (H - L), H - z1 * (H - L), H - .786 * (H - L)
        inz = (l[i] <= top and c[i] >= bot) if touch else (bot <= c[i] <= top)
        if not inz: i += 1; continue
        p = c[i]; j = i + 1; end = min(i + 40, len(c) - 1); out = None
        while j <= end:
            if exit_ == "fib":
                if h[j] >= H: out = (j, H, "익절"); break
                if c[j] < s786: out = (j, c[j], "손절"); break
            else:
                if R[j] >= 40 and c[j] > p * (1 + FEE): out = (j, c[j], "익절"); break
                if c[j] <= p * .8: out = (j, c[j], "손절"); break
            j += 1
        if out is None: out = (end, c[end], "시간")
        j, x, w = out; T.append(dict(d=t[i], e=t[j] + pd.Timedelta(hours=2), i=i, n=j - i, r=x / p - 1 - FEE, w=w, H=H, L=L, p=p)); i = j + 1
    return pd.DataFrame(T)
def stat(X):
    if not len(X): return "0번"
    dd = ((X.e - X.d).dt.total_seconds() / 86400).mean(); y = {k: f"{g.r.mean():+.1%}({len(g)})" for k, g in X.groupby(X.d.dt.year)}
    return f"{len(X)}번 승 {(X.r > 0).mean():.0%} 한 번 {X.r.mean():+.2%} 보유 {dd:.1f}일 하루당 {X.r.mean() / dd:+.2%} | {dict(X.w.value_counts())} | 해마다 {y}"
if __name__ == "__main__":
    Z = load(); B = {k: bars120(v) for k, v in Z.items()}; b = B["SOXL"]; print("속슬 120분봉", b.index[0], "~", b.index[-1], len(b))
    if "norsi" in sys.argv:
        _t = trades; trades = lambda bb, **k: _t(bb, **{"rb": 101, **k}); print("RSI 조건 없음")
    X = trades(b); print("속슬:", stat(X))
    if len(X): print("   거래:", [(f"{d:%y-%m-%d %H}", f"{r:+.1%}", w) for d, r, w in zip(X.d, X.r, X.w)])
    print("참고 RSI 40 익절판:", stat(trades(b, exit_="rsi")))
    c = b.c.values; ok = np.flatnonzero((b.index >= A0) & (b.index <= A1)); g = np.random.default_rng(3); M = []
    if len(X):
        for _ in range(1000):
            s = g.choice(ok[ok < len(c) - 41], len(X)); M.append(np.mean(c[s + X.n.values] / c[s] - 1 - FEE))
        print(f"아무 봉 같은 봉 수: 중간 {np.median(M):+.2%} 95% {np.quantile(M, .95):+.2%} | 신호가 위인 비율 {(np.array(M) < X.r.mean()).mean():.1%}")
    nb = {} if "norsi" in sys.argv else {"RSI 30": dict(rb=30), "RSI 36": dict(rb=36)}
    nb.update({"포켓 0.5~0.786": dict(z0=.5, z1=.786), "닿기만": dict(touch=True), "60봉": dict(W=60), "100봉": dict(W=100), "오름 15%": dict(rise=.15), "오름 30%": dict(rise=.3)})
    pos = 0
    for n, k in nb.items():
        Y = trades(b, **k); pos += bool(len(Y)) and Y.r.mean() > 0; print(f"   이웃 {n}: {stat(Y)}")
    print("이웃 플러스", pos, "/", len(nb))
    U = {k: trades(B[k]) for k in ("KORU", "UPRO", "TQQQ", "TECL", "TNA", "FAS", "LABU", "NAIL") if k in B}; A = pd.concat([v.assign(s=k) for k, v in U.items() if len(v)], ignore_index=True)
    print("안 본 3배:", stat(A) if len(A) else "0번", "| 상품별", {k: f"{v.r.mean():+.1%}({len(v)})" if len(v) else "0번" for k, v in U.items()})
