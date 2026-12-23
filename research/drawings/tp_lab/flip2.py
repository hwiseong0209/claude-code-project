"""사용자 규칙(12/22): 저항선에선 기본 숏, 돌파하면 빠른 손절 + 롱으로 뒤집기.
선 2종: 하락선(지지 v5 거울, rlines_v5) / 깨진지지선(v5 지지선이 주봉 종가 -1% 깨진 뒤 26주)
숏: 선 -6% 밑에 있다가 -3% 안 → SQQQ 3분할(-3/-1.5/선). 익절 = 하락 1~2일. 손절 = 지수 선 x(1+b)
롱: 자리가 살아있는 동안(숏을 이미 익절했어도) 지수가 선 x(1+b) 닿는 순간 TQQQ 전량. 손절 = 돌파 당시 선(연장) -1%
수수료 편도 FEE. TQQQ/SQQQ = 지수 일간 x(+-3) - 연 1% 합성."""
import sys, numpy as np, pandas as pd
def top_lines(W):
    """앵커 = 하락 전 최고점(최근 260주 최고 고점, 8주 이상 지남). 닿은 고점은 앵커 뒤 고점들 중 기울기 최대(모든 고점이 선 아래), 좌우 4주 확정. 종가 선 +1% 위면 다음 고점이 확정될 때까지 무효"""
    H, L, C = W.h.values, W.l.values, W.c.values; n = len(H); out = [None] * n
    pt = np.array([i for i in range(4, n - 4) if H[i] == H[i - 4:i + 5].max()])
    for t in range(60, n):
        lo = max(0, t - 260); a = lo + int(np.argmax(H[lo:t]))
        if a + 8 > t - 1 or L[a:t].min() > H[a] * 0.9: continue
        ps = pt[(pt > a) & (pt + 4 <= t - 1)]
        ps = np.array([p for p in ps if H[p + 1:t].max() <= H[p]], dtype=int)
        if not len(ps): continue
        sl = (H[ps] - H[a]) / (ps - a); k = int(np.argmax(sl)); m = sl[k]; c = H[a] - m * a
        seg = np.arange(int(ps[k]) + 1, t)
        if len(seg) and (C[seg] > (m * seg + c) * 1.01).any(): continue
        out[t] = (m, c, a, int(ps[k]))
    return out
SP = sys.argv[1]; FEE = float(sys.argv[2])
W, LN = pd.read_pickle(f"{SP}/tp/lines_v5.pkl"); RN = top_lines(W)
C_ = W.c.values; n = len(W); RB = [None] * n; cur = None
for t in range(61, n):
    r = LN[t - 1]
    if r is not None and C_[t - 1] < (r[0] * (t - 1) + r[1]) * 0.99: cur = (r[0], r[1], t - 1)
    if cur and (t - cur[2] > 26 or C_[t - 1] > (cur[0] * (t - 1) + cur[1]) * 1.01): cur = None
    if cur: RB[t] = cur[:2]
D = pd.read_pickle(f"{SP}/tp/ixic_daily.pkl")["1986-01-01":]; O, H, L, C = D.o.values, D.h.values, D.l.values, D.c.values
pc = np.r_[np.nan, C[:-1]]; ret = np.nan_to_num(C / pc - 1); dates = D.index; N = len(D)
TQ = np.cumprod(1 + 3 * ret - 0.01 / 252) * 100; SQ = np.cumprod(1 - 3 * ret - 0.01 / 252) * 100
tp, sp = np.r_[np.nan, TQ[:-1]], np.r_[np.nan, SQ[:-1]]; wk = W.index.searchsorted(D.index); ma = D.c.rolling(250).mean().values
def val(r, i): return r[0] * (wk[i] + (dates[i] - W.index[wk[i]]).days / 7) + r[1]
def series(X): return np.array([val(X[wk[i]], i) if wk[i] < n and X[wk[i]] is not None else np.nan for i in range(N)])
net = lambda p, q: q * (1 - FEE) / (p * (1 + FEE)) - 1
def setups(LV):
    S, armed, i = [], False, 1
    while i < N:
        lv = LV[i]
        if np.isnan(lv): armed = False; i += 1; continue
        if C[i] <= lv * 0.94: armed = True
        if armed and H[i] >= lv * 0.97:
            S.append(i); armed = False; j = i
            while j < N - 1 and not np.isnan(LV[j]) and H[j] < LV[j] * 1.01 and C[j] > LV[j] * 0.94: j += 1
            i = j + 1; continue
        i += 1
    return S
def long_exit(i, lvl, stopf, rule, fill):
    """i일에 지수 lvl에서 TQQQ 매수(fill). stopf(j)=그 날 손절선. 같은 날은 종가로만 손절 판정"""
    tgt = H[max(0, i - 130):i].max(); pk = C[i]; b = None
    if C[i] <= stopf(i): return net(fill, TQ[i]), i, False
    for j in range(i + 1, min(N, i + 261)):
        s = stopf(j)
        if L[j] <= s: return net(fill, tp[j] * (1 + 3 * (min(O[j], s) / pc[j] - 1))), j, False
        if rule == "전고점" and tgt > lvl * 1.01 and H[j] >= tgt: return net(fill, tp[j] * (1 + 3 * (max(O[j], tgt) / pc[j] - 1))), j, False
        if rule == "TQ+30%" and TQ[j] >= fill * 1.3: return net(fill, TQ[j]), j, False
        if rule == "고점-5%" and C[j] <= pk * 0.95: return net(fill, TQ[j]), j, False
        if rule == "반등1~2일":
            if b is not None: return .5 * net(fill, TQ[b]) + .5 * net(fill, TQ[j]), j, False
            if C[j] > pc[j]: b = j
        pk = max(pk, C[j])
    return net(fill, TQ[j]) if i + 1 < N else net(fill, TQ[i]), min(N - 1, i + 260), i + 260 >= N
def one(LV, X, i0, buf, rule):
    pos, done, sh, b = [], set(), 0.0, None; closed = False; lr = None; r0 = X[wk[i0]]
    for i in range(i0, min(N, i0 + 260)):
        if not np.isnan(LV[i]): lr = X[wk[i]]
        lv = val(lr, i); S = lv * (1 + buf)
        if not closed and b is None:
            for k, f in enumerate((0.97, 0.985, 1.0)):
                if k not in done and H[i] >= lv * f: done.add(k); pos.append(sp[i] * (1 - 3 * (max(O[i], lv * f) / pc[i] - 1)))
        if H[i] >= S:
            x = max(O[i], S)
            if not closed: sh += sum((.5 if b is not None else 1) / 3 * net(p, sp[i] * (1 - 3 * (x / pc[i] - 1))) for p in pos)
            f = tp[i] * (1 + 3 * (x / pc[i] - 1)); fr = lr
            lg, e, op = long_exit(i, x, (lambda v: (lambda j: v))(S / (1 + buf) * 0.99), rule, f)
            return sh, lg, i, e, op
        if not closed:
            if b is not None: sh += sum(.5 / 3 * net(p, SQ[i]) for p in pos); closed = True
            elif i > i0 and pos and C[i] < pc[i]: b = i; sh += sum(.5 / 3 * net(p, SQ[i]) for p in pos)
        if closed and C[i] <= lv * 0.94: return sh, None, None, None, False       # 다시 멀어지면 자리 끝
        if np.isnan(LV[i]) and closed: return sh, None, None, None, False
    if not closed: sh += sum((.5 if b is not None else 1) / 3 * net(p, SQ[i]) for p in pos)
    return sh, None, None, None, True
RULES = ("반등1~2일", "전고점", "TQ+30%", "고점-5%", "보유")
rows = []
for nm, X in (("하락선", RN), ("깨진지지선", RB)):
    LV = series(X); S = setups(LV)
    for buf in (0.003, 0.005, 0.01):
        for rule in RULES:
            for i0 in S:
                sh, lg, ib, ie, op = one(LV, X, i0, buf, rule)
                rows.append((nm, buf, rule, dates[i0], sh, lg, None if ib is None else dates[ib], None if ie is None else dates[ie], op, bool(ib is not None and C[ib - 1] > ma[ib - 1])))
R = pd.DataFrame(rows, columns=["type", "buf", "rule", "d0", "sh", "lg", "db", "de", "open", "bull"]); R["lg"] = R.lg.astype(float); R["tot"] = R.sh + R.lg.fillna(0); R.to_pickle(f"{SP}/tp/flip2.pkl")
# 비교 기준: 아무 날 종가에 TQQQ 사고 지수 -2%(수평) 손절, 같은 익절
B = {}
for rule in RULES:
    B[rule] = pd.Series({dates[i]: long_exit(i, C[i], (lambda v: (lambda j: v))(C[i] * 0.98), rule, TQ[i])[0] for i in range(260, N - 1, 3)})
def line(x, c): return f"{(x[c] > 0).mean():4.0%} {x[c].mean()*100:+6.1f}"
for buf in (0.01, 0.005):
    for nm in ("하락선", "깨진지지선"):
        for per, a, z in (("2000~", "2000", "2100"), ("86~99", "1986", "2000"), ("2013~", "2013", "2100")):
            if buf != 0.01 and per != "2000~": continue
            print(f"\n[{nm} 컷·돌파 +{buf:.1%} {per}] 익절 | n | 숏(승률 평균) | 돌파수 롱(승률 평균 중앙) | 합계 | 아무날 롱(승률 평균)")
            for rule in RULES:
                x = R[(R.type == nm) & (R.buf == buf) & (R.rule == rule) & (R.d0 >= a) & (R.d0 < z)]; y = x[x.lg.notna()]; b = B[rule][a:z if z != "2100" else None]
                print(f"  {rule:8s} {len(x):3d} | {line(x,'sh')} | {len(y):3d} {line(y,'lg')} {y.lg.median()*100:+5.1f} | {line(x,'tot')} | {(b>0).mean():.0%} {b.mean()*100:+.1f}")
i = N - 1
for nm, X in (("하락선", RN), ("깨진지지선", RB)):
    v = series(X)[i]; print("마지막", dates[i].date(), nm, "없음" if np.isnan(v) else f"{v:,.0f} 돌파 {v*1.01:,.0f}", f"종가 {C[i]:,.0f} 고가 {H[i]:,.0f}")

X = R[(R.type == "하락선") & (R.buf == 0.01) & (R.rule.isin(["보유", "전고점"]))].pivot_table(index=["d0", "sh"], columns="rule", values="lg", dropna=False).reset_index()
print(X[X.d0 >= "2000"].assign(sh=lambda x: x.sh * 100, 보유=lambda x: x.보유 * 100, 전고점=lambda x: x.전고점 * 100).round({"sh": 1, "보유": 1, "전고점": 1}).to_string(index=False))
pd.to_pickle((W, RN), f"{SP}/tp/top_lines.pkl")
