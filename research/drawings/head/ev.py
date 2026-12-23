import sys, numpy as np, pandas as pd; SP = sys.argv[1]; YR = 28; exec(open(f"{SP}/ma5/day.py").read().split('if __name__')[0].replace("86400*365*7", "86400*365*28")); X = get("^IXIC"); s0 = get("SOXX"); c = X.c; m2, m6 = c.rolling(200).mean(), c.rolling(60).mean(); sx = s0.c.reindex(X.index)
bl = c < m2; hd = bl & (bl.shift().rolling(10).sum() == 10) & (X.h >= m2 * .99) & (X.index >= "2000"); ev = []; last = None
for d in X.index[hd]:
    i = X.index.get_loc(d)
    if last is not None and i - last <= 20: continue        # 20거래일 안은 한 사건
    last = i; f = lambda s, k: s.iloc[i + k] / s.iloc[i] - 1 if i + k < len(s) else np.nan; brk = next((k for k in range(1, 61) if i + k < len(c) and c.iloc[i+k] > m2.iloc[i+k]), None); lo = sx.iloc[i+1:i+21].min() / sx.iloc[i] - 1 if i + 1 < len(sx) else np.nan; ev.append((d, c.iloc[i] < m6.iloc[i], f(c, 5), f(c, 20), f(sx, 5), f(sx, 20), lo, brk))
E = pd.DataFrame(ev, columns=["d", "60아래", "나5", "나20", "속5", "속20", "속20저", "돌파"]); print(E.assign(d=E.d.dt.strftime("%y-%m-%d")).round(3).to_string(index=False)); Z = E.dropna(subset=["나20"])
for n, a in (("전체", Z), ("60일선도 아래", Z[Z["60아래"]])): print(n, len(a), "사건 | 나스닥 20일", f"{a.나20.mean():+.1%} 하락 {(a.나20<0).mean():.0%} | 속스 5일 {a.속5.mean():+.1%} 하락 {(a.속5<0).mean():.0%} | 20일 {a.속20.mean():+.1%} 하락 {(a.속20.dropna()<0).mean():.0%} 20일 안 최저 중간값 {a.속20저.median():.1%} | 5일 안 돌파 {(a.돌파<=5).mean():.0%} 20일 안 돌파 {(a.돌파<=20).mean():.0%}")
all_ = X[(X.index >= "2000")].index; r = (sx.shift(-20) / sx - 1)[all_]; lo = (sx[::-1].rolling(20).min()[::-1].shift(-1) / sx - 1)[all_]; print("아무 날 속스 20일", f"{r.mean():+.1%} 하락 {(r.dropna()<0).mean():.0%} 최저 중간값 {lo.median():.1%}"); u = ((sx.shift(-20) / sx - 1)[all_])[bl[all_]]; print("200일선 아래 아무 날", f"{u.mean():+.1%} 하락 {(u.dropna()<0).mean():.0%} 최저 중간값 {lo[bl[all_]].median():.1%}")
w = X.iloc[-1]; q = s0.iloc[-1]; print("지금 나스닥", round(w.c, 1), "200일선", round(m2.iloc[-1], 1), "60일선", round(m6.iloc[-1], 1), "속스", q.round(2).to_dict())
