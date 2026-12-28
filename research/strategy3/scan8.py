"""전략 3 찾기(12/28): 볼린저와 다른 성격의 단기 규칙 여덟 가지를 숫자 하나씩만 정해 한꺼번에 시험. 아래는 전부 결과를 보기 전에 정함.
[자료] 미국 개별 주식 일봉, 최근 3년(2023-12-26~2026-12-24, 사용자 뜻). 종목은 그날까지 20일 평균 거래대금 3억 달러 이상, 60일 하루 평균 움직임 3% 이상, 5달러 이상, 상장 250일 이상. 비용 0.2%.
[사는 때] 신호가 난 날 다음 날 시가.
[후보] 1 갭상승 유지: 시가가 전날 종가보다 8% 이상 높고, 종가가 시가 이상, 거래량 20일 평균의 2배 이상
 2 신고가 돌파: 종가가 앞 60일 최고가 위(10일 안 처음), 거래량 1.5배
 3 장대양봉: 하루 +10% 이상, 거래량 2배, 종가가 그날 폭의 위 20% 안
 4 강한 종목 눌림 끝: 60일 +40% 이상 오른 종목이 5일 고가에서 10% 이상 밀린 뒤 전날 고가 위로 마감
 5 투매: 하루 -12% 이하, 거래량 2배
 6 투매 뒤 되살아남: 5일 안에 투매(5)가 있었고 종가가 전날 고가 위
 7 약한 장에 강한 종목: QQQ -1.5% 이하인 날 +2% 이상, 종가가 그날 폭의 위 절반
 8 조인 뒤 터짐: 앞 10일 고저 폭이 60일 중 가장 좁은 편(하위 20%)이었다가 +4% 이상 오르며 10일 고가 돌파
[파는 때] 1·2·3·4·7·8(추세) = 종가가 전날 저가 아래. 5·6(반등) = 종가가 전날 고가 위. 모두 손절 -10%(장중), 길어야 5거래일째 종가. 참고로 사흘째 종가에 그냥 파는 것도 봄.
[합격, 전부 만족] 종목 절반 A에서 한 번 +1.5% 이상, 들고 있는 하루당 +0.5% 이상, 주 t 2 이상. 안 본 절반 B에서 +1.0% 이상, 주 t 1.5 이상. 3년 모두 플러스. 같은 날 조건에 든 다른 종목을 산 것보다 +1% 이상 나음.
결과: 여덟 가지 모두 불합격. 추세·돌파는 A·B 어느 쪽도 꾸준하지 않음(갭상승 유지 -0.7%/-3.1%, 신고가 +0.9%/-0.5%). 투매만 둘 다 플러스(+1.1%/+0.5%)이나 기준 미달."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); from boll_rev import *; import json
CUT = pd.Timestamp("2023-12-26"); NAME = {1: "갭상승 유지", 2: "신고가 돌파", 3: "장대양봉", 4: "강한 종목 눌림 끝", 5: "투매", 6: "투매 뒤 되살아남", 7: "약한 장에 강한 종목", 8: "조인 뒤 터짐", 0: "아무 날"}
def qqq(): r = json.load(open(f"{SP}/v22b/stage/data/raw/yahoo/QQQ.json"))["chart"]["result"][0]; return pd.Series(r["indicators"]["quote"][0]["close"], pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna()
def sig8(d, q):
    o, h, l, c, v = (d[x] for x in "ohlcv"); pc = c.shift(1); av = v.rolling(20).mean().shift(1); rng = (h - l).replace(0, np.nan); pos = (c - l) / rng; ret = c / pc - 1; hh = h.rolling(60).max().shift(1); new = c > hh; w = (h.rolling(10).max() - l.rolling(10).min()) / c; tight = (w <= w.rolling(60).quantile(.2)).shift(1, fill_value=False); dump = (ret <= -.12) & (v >= 2 * av); qr = q.pct_change().reindex(d.index)
    return {1: (o / pc >= 1.08) & (c >= o) & (v >= 2 * av), 2: new & (v >= 1.5 * av) & ~(new.shift(1, fill_value=False).rolling(10).max() > 0), 3: (ret >= .1) & (v >= 2 * av) & (pos >= .8),
            4: (c / c.shift(60) >= 1.4) & (l.rolling(3).min() <= h.rolling(5).max() * .9) & (c > h.shift(1)), 5: dump, 6: (dump.shift(1, fill_value=False).rolling(5).max() > 0) & (c > h.shift(1)), 7: (qr <= -.015) & (ret >= .02) & (pos >= .5), 8: tight & (ret >= .04) & (c > h.rolling(10).max().shift(1))}
def exits(d, S, kind, st=.1, mx=5):
    o, h, l, c = (d[x].values for x in "ohlc"); n = len(c); R = []; last = -1; t = d.index.values
    for i in S:
        a = i + 1
        if a <= last or a >= n: continue
        p = o[a]; lim = p * (1 - st); x, w = c[-1], "보유"; j = a
        for j in range(a, min(n, a + mx)):
            if l[j] <= lim: x, w = (min(o[j], lim) if j > a else lim), "손절"; break
            if kind == "추세" and c[j] < l[j - 1] and j > a: x, w = c[j], "신호"; break
            if kind == "반등" and c[j] > h[j - 1] and j > a: x, w = c[j], "신호"; break
            if j == a + mx - 1: x, w = c[j], "기간"
        k3 = min(a + 2, n - 1); R.append((t[i], t[a], t[j], x / p - 1 - FEE, w, c[k3] / p - 1 - FEE)); last = j
    return R
def job(a):
    s, d, q = a
    if len(d) < 260: return []
    I = ind(d); ok = ((I["dv"] >= 3e8) & (I["mv"] >= .03) & (d.c.values >= 5) & (np.arange(len(d)) >= 250) & (d.index >= CUT)); R = []
    if not ok.any(): return R
    for k, x in sig8(d, q).items(): R += [(s, k, *r) for r in exits(d, np.flatnonzero(x.values & ok), "반등" if k in (5, 6) else "추세")]
    for z in ("추세", "반등"):
        for off in range(5): R += [(s, 0 if z == "추세" else -1, *r) for r in exits(d, np.flatnonzero(ok)[off::5], z)]
    return R
def fr(L): x = pd.DataFrame([r for q in L for r in q], columns="s k sig d e r why r3".split()); x["d"] = pd.to_datetime(x.d); x["e"] = pd.to_datetime(x.e); x["sig"] = pd.to_datetime(x.sig); x["day"] = (x.e - x.d).dt.days + .27; return x
def data(): D = load(); D.update(pd.read_pickle(f"{SP}/bb/fill.pkl")[1]); return D
if __name__ == "__main__":
    D = data(); q = qqq(); L = sorted(D); A = set(L[::2])
    with Pool(4) as p: X = fr(p.map(job, [(s, D[s], q) for s in L], chunksize=20))
    X.to_pickle(f"{SP}/bb/S8.pkl"); base = {k: X[X.k == k].groupby("d").r.mean() for k in (0, -1)}; print("아무 날 추세식", desc(X[X.k == 0])); print("아무 날 반등식", desc(X[X.k == -1]))
    for k in range(1, 9):
        x = X[X.k == k].copy(); x["ex"] = x.r - base[-1 if k in (5, 6) else 0].reindex(x.d).values; print(f"\n## {k} {NAME[k]}")
        for n, z in (("A", x[x.s.isin(A)]), ("B", x[~x.s.isin(A)])): print(f"  {n}: {desc(z)} | 같은 날 다른 종목보다 {z.ex.mean():+.2%} | 사흘 {z.r3.mean():+.2%} | 해마다", {int(a): f"{b.mean():+.1%}({len(b)})" for a, b in z.groupby(z.d.dt.year).r if a > 2023})
