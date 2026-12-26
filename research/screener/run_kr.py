"""국장 태그. 규칙은 scan.py 그대로. 결과 보기 전 정함: 20일 평균 거래대금 10억 원 이상, 스팩·우선주 뺌, 비용 0.23%(거래세 0.20%+수수료)."""
import sys, os, json, glob, numpy as np, pandas as pd; from multiprocessing import Pool; sys.dont_write_bytecode = True; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from scan import tag; SP = sys.argv[1]; K = f"{SP}/kr"
if __name__ == "__main__":
    N = json.load(open(f"{K}/names.json")); A = {}; [A.update(pd.read_pickle(f)) for f in glob.glob(f"{K}/d[0-9].pkl")]; last = A["005930"][1].index[-1]; D = {c: d for c, (m, d) in A.items() if d.index[-1] == last and len(d) >= 130 and "스팩" not in N[c] and "기업인수목적" not in N[c] and d.v.iloc[-1] > 0}; print("받은 종목", len(A), "오늘 거래된 종목", len(D), last.date()); Q = list(D)
    with Pool(4) as p: G = dict(zip(Q, p.map(tag, [D[s] for s in Q], chunksize=50)))
    pd.to_pickle(G, f"{K}/tags.pkl"); O = []
    for s, g in G.items():
        x = g.iloc[-1]; w = (g.c * g.v).tail(20).mean() / 1e8
        if x.tag and w >= 10: O.append((x.tag, s, N[s][:14], {"KS": "코스피", "KQ": "코스닥"}[A[s][0]], x.c, x.c / g.c.iloc[-2] - 1, x.g, x.c / x.pk - 1, str(g.index[x.f].date())[5:], x.c / g.c.iloc[x.f] - 1, g.tag.iloc[-2], w))
    O = pd.DataFrame(O, columns="태그 코드 이름 시장 종가 오늘 이격 고점 발견일 발견후 어제 대금억".split()).sort_values(["태그", "대금억"], ascending=[True, False]); O.to_pickle(f"{K}/today.pkl"); print(O.태그.value_counts().to_dict()); Z = O.assign(**{c: (O[c] * 100).round(1) for c in ("오늘", "이격", "고점", "발견후")}, 대금억=O.대금억.round(0)); pd.set_option("display.width", 250)
    for t, z in Z.groupby("태그"): print(z.head(22).drop(columns="태그").to_string(index=False) if 0 else f"## {t}\n" + z.head(22).drop(columns="태그").to_string(index=False))
    if "476830" in A: d = A["476830"][1]; g = tag(d); m = d.c.rolling(20).mean(); y = pd.DataFrame({"종가": d.c, "변동": d.c.pct_change() * 100, "이격": (d.c / m - 1) * 100, "고점대비": (d.c / g.pk - 1) * 100, "태그": g.tag}).round(2); print("476830 상장", d.index[0].date(), "\n", y[(y.변동 + 3.74).abs() < .02].to_string(), "\n", y.tail(8).to_string())
