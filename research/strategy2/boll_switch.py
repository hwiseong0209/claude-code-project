"""볼린저 규칙에 '트렌드가 끝나면 끄는 장치'(12/28 사용자 생각: 변하는 트렌드에 맞춘다). 규칙 신호는 계속 모의로 기록하고, 이미 끝난 최근 N번의 평균이 플러스일 때만 실제로 삼. 결과 보기 전 정함: 주 후보 N = 30, 이웃 20·50.
합격: 2010~2023 흉내 자료의 손실 합이 절반 이하로 줄고, 2024~2026 수익 합의 70% 이상이 남음.
결과: 불합격. 30번은 옛 손실 합 -418% -> -283%(절반이 안 됨). 20번·50번은 옛 손실은 줄지만 4시간봉 수익이 58%만 남음 -> 최근 성적으로 켜고 끄기보다 전략 2 몫의 손실 한도로 멈추는 편이 단순함."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/strategy2"); from boll_rev import *
def switch(X, N):
    X = X.sort_values("d"); e = X.sort_values("e"); et, er = e.e.values, e.r.values; cs = np.r_[0, np.cumsum(er)]; k = np.searchsorted(et, X.d.values, side="left"); return X[(k >= N) & ((cs[k] - cs[np.maximum(k - N, 0)]) > 0)]
if __name__ == "__main__":
    O = pd.read_pickle(f"{SP}/bb/old.pkl"); O = O[O.ent == 2.2]; C = pd.read_pickle(f"{SP}/bb/C5.pkl")
    for n, X in (("흉내 2010~2026", O), ("4시간봉 2024~2026", C)):
        print("##", n)
        for N in (0, 20, 30, 50):
            z = X if N == 0 else switch(X, N); a, b = z[z.d < "2024"], z[z.d >= "2024"]; s = lambda q: f"{len(q)}번 평균 {q.r.mean():+.2%} 합 {q.r.sum():+.0%}" if len(q) else "0번"; print(f"  {'늘 켬' if N == 0 else f'최근 {N}번'}: ~2023 {s(a)} | 2024~ {s(b)} | 해마다", {int(y): f"{v.mean():+.1%}({len(v)})" for y, v in z.groupby(z.d.dt.year).r if y >= 2020})
    print("4시간봉 석 달마다", {str(k): f"{v.mean():+.1%}({len(v)})" for k, v in C.groupby(C.d.dt.to_period("Q")).r})
