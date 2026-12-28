"""12/28 사용자: "그 4번의 공통된 부분을 찾아서 고치는건 전술의 변화지?" -> 속슬 최근 2년 손절 4번의 공통점을 찾고, 고친 규칙을 안 본 상품에서 시험.
보는 특징(미리 정한 8개, 더 늘리지 않음): 2차 샀나, 1차 RSI, 1차 전 5일·20일 하락, 200일 평균과의 거리, QQQ 5일 변화, 앞 거래가 끝난 뒤 며칠, 앞 거래가 손절이었나.
고친 규칙의 합격(결과 보기 전, 모두): (1) 안 본 3배 상품 20개(TQQQ TECL KORU FAS TNA UPRO LABU YINN CURE DFEN DPST EDC ERX GUSH MIDU NAIL NUGT UDOW UTSL WANT, 최근 2년)를 합친 한 번 평균이 지금 규칙보다 높고 손절이 줄어듦 (2) 20개 중 13개 이상에서 평균이 안 나빠짐 (3) 규칙의 숫자를 옆으로 바꿔도 (1)이 같은 방향 (4) 속슬 통장이 +618% 이상, 또는 낙폭이 3%p 넘게 얕아지면서 +556%(90%) 이상 (5) 그때 알 수 있는 정보만 씀.
특징을 본 뒤 고르는 규칙은 하나만 시험하고, 떨어지면 다른 특징으로 바꿔 다시 하지 않음(여러 번 하면 그게 끼워맞추기).
특징 결과(속슬 손절 4번): 뚜렷한 공통점 없음. 1차 RSI·5일·20일 하락·QQQ는 손절이 나머지 사이에 흩어짐. 2차는 3/4(나머지 21/39). 가장 가까운 것은 200일 평균보다 48~59% 아래가 3/4(26-10-12는 +8%), 나머지 39번 중 7번도 그 자리.
고른 규칙 하나(stop_trend.py): 그 봉 가격이 전날까지 200일 평균보다 40% 넘게 아래면 1차를 사지 않음(크게 무너지는 중에는 RSI 30이 바닥이 아니라는 생각). 이웃 30%·50%."""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
with contextlib.redirect_stdout(io.StringIO()): from tqqq import *
U20 = "TQQQ TECL KORU FAS TNA UPRO LABU YINN CURE DFEN DPST EDC ERX GUSH MIDU NAIL NUGT UDOW UTSL WANT".split()
def feat(X, day, qh):
    R = []; pe = None; ps = None
    for x in X.itertuples():
        t = x.d; p1 = x.legs[0][3]; dd = day[day.index < t.normalize()]; a = lambda n: dd.asof(t.normalize() - pd.Timedelta(f"{n}D"))
        R.append(dict(d=t, r=x.r, w=x.w, 차2=len(x.legs) > 1, d5=p1 / a(5) - 1, d20=p1 / a(20) - 1, m200=p1 / dd.iloc[-200:].mean() - 1 if len(dd) >= 200 else np.nan, q5=qh.asof(t) / qh.asof(t - pd.Timedelta("5D")) - 1, gap=(t - pe).total_seconds() / 86400 if pe is not None else np.nan, 앞손절=ps == "손절")); pe = x.e; ps = x.w
    return pd.DataFrame(R)
if __name__ == "__main__":
    Y = {k: pd.DataFrame(v.values, v.index.tz_localize(None), columns=v.columns) for k, v in dict(pd.read_pickle(f"{SP}/x/yh60.pkl")).items()}; qh = Y["QQQ"].c; ps = P(pd.read_pickle(f"{SP}/x/J.pkl")); X = trades(ps, ps.r, ps.c, ps.o); X["r1"] = [ps.r[np.searchsorted(ps.e, d)] for d in X.d]
    F = feat(X, Y["SOXL"].c.resample("1D").last().dropna(), qh); F["rsi1"] = X.r1.values; s = F.w == "손절"; pd.set_option("display.width", 250)
    print(F[s].round(3).to_string()); print()
    for k in "rsi1 d5 d20 m200 q5 gap".split(): v = F[k]; print(f"{k}: 손절 {[round(q, 3) for q in v[s]]} | 나머지 중간 {v[~s].median():.3f} 10% {v[~s].quantile(.1):.3f} 90% {v[~s].quantile(.9):.3f} | 손절이 나머지 중 몇 % 자리 {[f'{(v[~s] < q).mean():.0%}' for q in v[s]]}")
    for k in ("차2", "앞손절"): print(f"{k}: 손절 {int(F[k][s].sum())}/4, 나머지 {int(F[k][~s].sum())}/{int((~s).sum())}")
