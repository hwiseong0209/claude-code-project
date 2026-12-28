"""12/28 사용자 질문: 속슬 30분봉 RSI(14) 25 이하일 때 승률. 1분봉 2년을 30분봉으로 묶음, 비용 0.2%. 신호 = RSI가 25 이하로 처음 내려온 봉의 종가에 매수(들고 있는 동안 새 신호는 안 셈).
파는 법: (1) 정해진 시간 뒤 (2) RSI 40·50 이상이고 수수료 빼고 수익이면 매도, 손절 -20%(전략 1과 같은 방식). 비교 = 아무 때나 산 것.
결과: 시간으로 팔면 승률 46~53%로 아무 때와 같음. RSI 40 이상+수익 매도·손절 -20%는 94번 승 88%인데 평균 -0.17%."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; m = pd.read_pickle(f"{SP}/x/soxl1m.pkl"); FEE = .002
if "-v" in sys.argv: print(type(m), getattr(m, "columns", None), len(m), m.index[0], m.index[-1]); print(m.head(3)); print(m.groupby(m.index.hour).size().to_dict()); sys.exit()
def bars(m, f): g = m.groupby(m.index.floor(f)); return pd.DataFrame({"o": g.o.first(), "h": g.h.max(), "l": g.l.min(), "c": g.c.last()})
def rsi(c, n=14): d = c.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean(); w = (-d).clip(lower=0).ewm(alpha=1 / n, adjust=False, min_periods=n).mean(); return 100 - 100 / (1 + u / w)
def first(r, k): return np.flatnonzero((r <= k) & ~(np.r_[np.nan, r[:-1]] <= k))
def hold(b, S, td):
    t, c = b.index, b.c.values; R = []; last = t[0]
    for i in S:
        if t[i] < last: continue
        j = t.searchsorted(t[i] + td)
        if j < len(t): R.append((t[i], c[j] / c[i] - 1 - FEE)); last = t[j]
    return pd.DataFrame(R, columns=["d", "r"])
def rule(b, r, S, out, st=.2):
    t, c, l, o = b.index, b.c.values, b.l.values, b.o.values; R = []; e = -1
    for i in S:
        if i <= e: continue
        lim = c[i] * (1 - st); x, w = c[-1], "보유"
        for j in range(i + 1, len(c)):
            if l[j] <= lim: x, w = min(o[j], lim), "손절"; break
            if r[j] >= out and c[j] / c[i] - 1 > FEE: x, w = c[j], "매도"; break
        else: j = len(c) - 1
        R.append((t[i], x / c[i] - 1 - FEE, w, (t[j] - t[i]).total_seconds() / 86400)); e = j
    return pd.DataFrame(R, columns="d r w day".split())
f = lambda x: f"{len(x)}번 승 {(x.r > 0).mean():.0%} 평균 {x.r.mean():+.2%} 중간 {x.r.median():+.2%} (이길 때 {x.r[x.r > 0].mean():+.1%} 질 때 {x.r[x.r <= 0].mean():+.1%})"
b = bars(m, "30min"); r = rsi(b.c).values; g = np.random.default_rng(0); print("기간", b.index[0], b.index[-1], "봉", len(b), "RSI 25 이하 봉 비율", f"{np.nanmean(r <= 25):.1%}")
for n, td in (("1시간", "1h"), ("4시간", "4h"), ("하루", "1D"), ("3일", "3D"), ("5일", "5D")):
    x = hold(b, first(r, 25), pd.Timedelta(td)); a = pd.DataFrame({"r": b.c.reindex(b.index + pd.Timedelta(td), method="bfill").values / b.c.values - 1 - FEE}).dropna(); print(f"{n} 뒤: {f(x)} | 아무 때 승 {(a.r > 0).mean():.0%} 평균 {a.r.mean():+.2%}")
for out in (40, 50):
    for k in (20, 25, 30): x = rule(b, r, first(r, k), out); y = x.groupby(x.d.dt.year).r.agg(["size", "mean"]); print(f"RSI {k} 이하 매수, {out} 이상+수익 매도, 손절 -20%: {f(x)} 보유 {x.day.mean():.1f}일 손절 {(x.w == '손절').sum()} 월 {len(x) / 24:.1f}번 | 해마다", {int(i): f"{v['mean']:+.1%}({int(v['size'])})" for i, v in y.iterrows()}, f"전액 {np.prod(1 + x.r) - 1:+.0%}")
