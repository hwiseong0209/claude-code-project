"""전략 3 찾기 2(12/28): 장 끝에 사서 다음 날 장 시작에 파는 밤사이 보유. 최근 3년 일봉, 종목 조건은 scan8.py와 같음(거래대금 3억, 움직임 3%). 비용 0.2%. 신호는 그날 종가로 판단하므로 실제로는 장 끝 직후 애프터에서 사는 것으로 봄.
[후보, 미리 정함] 아무 날 / 그날 -5% 이하 / 그날 +5% 이상 / 종가가 그날 폭의 아래 20% / 위 20% / QQQ가 -1.5% 이하인 날. 비교로 장 시작에 사서 장 끝에 파는 것도 봄.
[합격] A와 B 모두 한 번 +0.5% 이상, 날짜로 묶은 t 2 이상, 3년 모두 플러스.
결과: 모두 불합격. 밤사이 -0.2~+0.25%."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy3"); from scan8 import *
D = data(); q = qqq().pct_change(); L = sorted(D); A = set(L[::2]); R = []
for s in L:
    d = D[s]
    if len(d) < 260: continue
    I = ind(d); ok = (I["dv"] >= 3e8) & (I["mv"] >= .03) & (d.c.values >= 5) & (np.arange(len(d)) >= 250) & (d.index >= CUT); r = d.c / d.c.shift(1) - 1; pos = (d.c - d.l) / (d.h - d.l).replace(0, np.nan)
    if ok.any(): R.append(pd.DataFrame(dict(s=s, on=d.o.shift(-1) / d.c - 1 - FEE, day=d.c.shift(-1) / d.o.shift(-1) - 1 - FEE, r=r, pos=pos, q=q.reindex(d.index)))[ok])
X = pd.concat(R).dropna(subset=["on"]); X = X[X.on.abs() < .6]; print("종목·날", len(X), "하루 평균 종목", round(X.groupby(level=0).size().mean()))
def t(z, c): m = z.groupby(level=0)[c].mean(); return m.mean() / m.std() * len(m) ** .5
for n, k in (("아무 날", X.r > -9), ("-5% 이하", X.r <= -.05), ("+5% 이상", X.r >= .05), ("종가 아래 20%", X.pos <= .2), ("종가 위 20%", X.pos >= .8), ("QQQ -1.5% 이하", X.q <= -.015)):
    for g, z in (("A", X[k & X.s.isin(A)]), ("B", X[k & ~X.s.isin(A)])): print(f"{n} {g}: {len(z)}번 밤사이 승 {(z.on > 0).mean():.0%} {z.on.mean():+.2%} t {t(z, 'on'):.1f} | 다음 날 장중 {z.day.mean():+.2%} t {t(z, 'day'):.1f} | 해마다 밤사이", {int(y): f"{v.on.mean():+.2%}" for y, v in z.groupby(z.index.year) if y > 2023})
