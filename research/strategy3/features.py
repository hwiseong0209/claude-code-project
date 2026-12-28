"""전략 3 찾기 4(12/28): 최근 3년, 돈 몰리고 많이 움직이는 미국 종목(scan8.py와 같은 조건)에서 어떤 특징이 3·5거래일 뒤 수익과 이어지나.
고르기 = 이름 순서 절반 A이면서 홀수 달. 확인 = 나머지 절반 B이면서 짝수 달(종목도 때도 안 겹침). 다음 날 시가 매수, 사흘째·닷새째 종가 매도, 비용 0.2%.
합격(결과 보기 전): 고르기에서 위 또는 아래 10% 묶음의 5일 평균이 +1.5% 이상이고 날짜로 묶은 t 2 이상, 확인에서도 +1.0% 이상·t 1.5 이상·같은 날 전체 평균보다 +0.7% 이상 나음.
결과: 합격 없음. 양쪽에서 같이 플러스로 큰 것은 '20일 수익 아래 10%'(-29% 이하) 하나(+2.8%/+2.7%, t 1.6/1.9) -> drop20.py."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy3"); from scan8 import *
def feat(a):
    s, d, q, sx = a
    if len(d) < 260: return None
    o, h, l, c, v = (d[x] for x in "ohlcv"); I = ind(d); r = c.pct_change(); ok = (I["dv"] >= 3e8) & (I["mv"] >= .03) & (c.values >= 5) & (np.arange(len(d)) >= 250) & (d.index >= CUT)
    if not ok.any(): return None
    qr, sr = q.pct_change().reindex(d.index), sx.pct_change().reindex(d.index); b = r.rolling(60).cov(qr) / qr.rolling(60).var(); e = r - b * qr; sg = r.rolling(60).std(); up = r.clip(lower=0).rolling(2).mean(); rng = (h - l).replace(0, np.nan)
    F = {"1일 수익": r, "3일 수익": c / c.shift(3) - 1, "5일 수익": c / c.shift(5) - 1, "10일 수익": c / c.shift(10) - 1, "20일 수익": c / c.shift(20) - 1, "60일 수익": c / c.shift(60) - 1, "120일 수익": c / c.shift(120) - 1, "250일 수익": c / c.shift(249) - 1, "1일 수익÷변동": r / sg, "5일 수익÷변동": (c / c.shift(5) - 1) / sg, "시장 뺀 1일": e, "시장 뺀 5일": e.rolling(5).sum(), "시장 뺀 5일÷변동": e.rolling(5).sum() / e.rolling(60).std(), "변동 크기": pd.Series(I["mv"], d.index), "변동 줄어듦": r.rolling(5).std() / sg, "거래대금": np.log(pd.Series(I["dv"], d.index)), "거래량 급증 1일": v / v.rolling(20).mean(), "거래량 급증 5일": v.rolling(5).mean() / v.rolling(60).mean(), "52주 고가와 거리": c / h.rolling(250).max(), "20일선과 거리": c / c.rolling(20).mean() - 1, "50일선과 거리": c / c.rolling(50).mean() - 1, "200일선과 거리": c / c.rolling(200).mean() - 1, "종가 위치": (c - l) / rng, "밤사이 움직임": o / c.shift(1) - 1, "장중 움직임": c / o - 1, "5일 밤사이 합": (o / c.shift(1) - 1).rolling(5).sum(), "5일 장중 합": (c / o - 1).rolling(5).sum(), "연속 하락일": (r < 0).astype(int).groupby((r >= 0).cumsum()).cumsum(), "베타": b, "60일 가장 큰 상승": r.rolling(60).max(), "앞 5일 고가 대비": c / h.rolling(5).max()}
    x = pd.DataFrame(F); p = o.shift(-1); x["f3"] = c.shift(-3) / p - 1 - FEE; x["f5"] = c.shift(-5) / p - 1 - FEE; x["s"] = s; return x[ok]
if __name__ == "__main__":
    D = data(); q = qqq(); L = sorted(D); A = set(L[::2])
    with Pool(4) as p: X = pd.concat([x for x in p.map(feat, [(s, D[s], q, q) for s in L], chunksize=20) if x is not None]).dropna(subset=["f5"])
    X.index.name = "t"; X.to_pickle(f"{SP}/bb/feat.pkl"); X["m5"] = X.f5 - X.groupby(level=0).f5.transform("mean"); odd = X.index.month % 2 == 1; a = X.s.isin(A).values; P, C = X[a & odd], X[~a & ~odd]; print("고르기", len(P), f"5일 평균 {P.f5.mean():+.2%}", "확인", len(C), f"{C.f5.mean():+.2%}"); t = lambda z, k: (lambda m: m.mean() / m.std() * len(m) ** .5 / 5 ** .5)(z.groupby(level=0)[k].mean()); R = []
    for f in X.columns[:31]:
        for side in ("위", "아래"):
            k = P[f].quantile(.9 if side == "위" else .1); g = (lambda z: z[z[f] >= k] if side == "위" else z[z[f] <= k]); u, w = g(P), g(C); R.append((f, side, round(float(k), 3), len(u), u.f3.mean(), u.f5.mean(), t(u, "f5"), u.m5.mean(), len(w), w.f3.mean(), w.f5.mean(), t(w, "f5"), w.m5.mean()))
    R = pd.DataFrame(R, columns="특징 쪽 경계 n f3 f5 t 초과 n2 f3b f5b tb 초과b".split()).sort_values("f5", ascending=False); pd.set_option("display.width", 220); f = lambda x: f"{x:+.2%}"; print(R.head(22).to_string(index=False, formatters={k: f for k in ("f3", "f5", "초과", "f3b", "f5b", "초과b")})); print("고르기와 확인 순위 상관", round(R.초과.corr(R.초과b, method="pearson"), 2)); print("합격", R[(R.f5 >= .015) & (R.t >= 2) & (R.f5b >= .01) & (R.tb >= 1.5) & (R.초과b >= .007)][["특징", "쪽"]].values.tolist())
