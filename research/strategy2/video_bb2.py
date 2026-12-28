"""video_bb.py에서 눈에 띈 '본주 스퀴즈 돌파 → 레버리지 롱'(4시간봉 +2.66%, 228번)과 추세선 롱(+2.95%, 323번)이 우연인지(12/28). 앞 시험에 안 쓴 레버리지 짝 약 40개(pairs2)로 확인.
합격(결과 보기 전): 안 본 짝에서 30번 이상, +2% 이상, 아무 때보다 +1%p 이상, 2025·2026 모두 플러스, 제일 좋은 5번을 빼도 플러스, 주로 묶은 t 2 이상, 이웃 설정(폭 15·35%, 고점 15·30봉) 넷 모두 플러스.
결과: 불합격. 안 본 40짝 스퀴즈 롱 +1.72%(320번 승 43%, 아무 때 +0.55%), 2025 +3.7% 2026 -0.2%, 주 t 0.5. 추세선 롱 +2.24%(549)는 아무 때 +2.03%와 같음. 이웃 설정은 모두 플러스지만 보유가 중간 7~10일로 길고 몇 번의 큰 거래에 기댐."""
import sys; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/research/strategy2"]; import video_bb as VB; from video_bb import *
def go(z): q, b, *y = z; VB.QT, VB.BOX = q, b; return job2(tuple(y))[0]
def show(n, X, k):
    y = X[X.k == k]; o = X[X.k == k + " 아무 때"]; w = y.groupby(y.d.dt.to_period("W")).r.mean(); b = np.sort(y.r)[:-5]; h = (y.e - y.d).dt.total_seconds() / 86400; print(f"{n} {k}: {fr(y)} | 아무 때 {fr(o)} | 25 {fr(y[y.d < '2026'])} 26 {fr(y[y.d >= '2026'])} | 좋은 5번 빼면 {b.mean():+.2%} 주 t {w.mean() / w.std() * len(w) ** .5:.1f} 주 평균 {w.mean():+.2%} | 보유 중간 {h.median():.1f} 평균 {h.mean():.1f}일 최악 {y.r.min():+.0%}")
if __name__ == "__main__":
    C = {}; 
    for nm, fl in (("쓴 짝", "pairs"), ("안 본 짝", "pairs2")): PS, O = pd.read_pickle(f"{SP}/bb/{fl}.pkl"); C[nm] = [(s, O[(s, "d")], O[(s, "h")], 4, "레버리지", {1: (O[(v[0], "h")], O[(v[0], "d")]), -1: (O[(v[0], "h")], O[(v[0], "d")])}, n) for n, (s, v) in enumerate(PS.items()) if all((x, i) in O for x in (s, v[0]) for i in "hd")]; print(nm, len(C[nm]))
    with Pool(4) as p:
        for q, b in ((.25, 20), (.15, 20), (.35, 20), (.25, 15), (.25, 30)):
            for nm, L in C.items():
                X = pd.concat(p.map(go, [(q, b, *z) for z in L], chunksize=4)); X = X[X.side == 1]; X["d"] = pd.to_datetime(X.d); X["e"] = pd.to_datetime(X.e); X["r"] = X.r.astype(float)
                if (q, b) == (.25, 20): show(nm, X, "스퀴즈"); show(nm, X, "추세선"); X.to_pickle(f"{SP}/bb/sq_{len(nm)}.pkl"); y = X[X.k == "스퀴즈"]; print("   많이 번 것", [(a.s, f"{a.d:%y-%m-%d}", f"{a.r:+.0%}") for a in y.nlargest(6, "r").itertuples()], "| 석 달씩", {str(t): f"{v.mean():+.1%}({len(v)})" for t, v in y.groupby(y.d.dt.to_period("Q")).r})
                else: y = X[X.k == "스퀴즈"]; print(f"이웃 폭 {q:.0%} 고점 {b}봉 {nm}: {fr(y)}")
