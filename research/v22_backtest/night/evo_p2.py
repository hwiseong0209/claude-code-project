"""파레토 진화 탐색: 연수익은 높을수록, MDD는 낮을수록. 매번 λ(MDD 무게)를 0.5~4 중 하나로 골라 그 기준 상위에서 변이 → 전선 전체를 넓힘.
선택은 2000~12(나스닥100) + 종합 MDD 벌점, 확인(2013~·S&P·옛 시대)은 기록만. 사용: evo_p.py <이름> <시드> <일꾼>"""
import os, sys, json, time, glob, warnings; warnings.filterwarnings("ignore")
from multiprocessing import Pool
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path.insert(0, f"{SP}/night")
import numpy as np, pandas as pd, lib2 as lib
NAME, SEED, NW = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
CSV, CFG = f"{SP}/night/{NAME}.csv", f"{SP}/night/{NAME}_cfg.jsonl"
LAMS = (0.5, 1.0, 1.5, 2.0, 3.0, 4.0)
def work(arg):
    i, g = arg
    try: return i, g, lib.evaluate(g)
    except Exception as ex: return i, g, [dict(err=str(ex)[:200])]
def vec(rows): return tuple(max(lib.score_lam(r, l) for r in rows) for l in LAMS)
if __name__ == "__main__":
    rng = np.random.default_rng(SEED); pop = []      # (점수 벡터, i, g)
    for f in glob.glob(f"{SP}/night/evo5*.csv"):
        if f == CSV: continue
        try:
            d = pd.read_csv(f); d = d[d["err"].isna()] if "err" in d else d
            keep = set()
            for l in LAMS:
                d["s"] = d.c0012 + l * d.m0012 - 0.5 * np.maximum(0, -d.IXIC_m - 50)
                keep |= set(d.groupby("i").s.max().sort_values(ascending=False).head(60).index)
            cfg = {}
            for line in open(f.replace(".csv", "_cfg.jsonl")):
                z = json.loads(line)
                if z["i"] in keep: cfg[z["i"]] = z["g"]
            for k_ in keep:
                if k_ in cfg:
                    rows = d[d.i == k_].to_dict("records"); pop.append((vec(rows), int(k_), {**lib.D0, **cfg[k_]}))
        except Exception as ex: print("seed skip", f, ex)
    print("시작 개체", len(pop), flush=True)
    i = SEED * 10**7; n = 0; t0 = time.time(); buf = []
    def nxt():
        global i
        while True:
            i += 1
            if len(pop) < 200 or rng.random() < 0.12: g = lib.rand(rng) if rng.random() < 0.7 else lib.mutate(lib.D0, rng)
            else:
                j = int(rng.integers(len(LAMS))); top = sorted(pop, key=lambda z: -z[0][j])[:30]
                a = top[int(rng.integers(len(top)))][2]
                if rng.random() < 0.2:      # 교차: 두 부모 키 섞기
                    b = top[int(rng.integers(len(top)))][2]; a = {k: (a[k] if rng.random() < 0.5 else b.get(k, a[k])) for k in a}
                g = lib.mutate(a, rng)
            yield i, g
    with Pool(NW, initializer=lib.init) as pool, open(CFG, "a") as fc:
        for j, g, rows in pool.imap_unordered(work, nxt(), chunksize=2):
            n += 1; fc.write(json.dumps(dict(i=j, g=g)) + "\n")
            ok = [r for r in rows if "err" not in r]
            if ok:
                pop.append((vec(ok), j, g))
                if len(pop) > 5000:
                    keep = set()
                    for jj in range(len(LAMS)): keep |= set(id(z) for z in sorted(pop, key=lambda z: -z[0][jj])[:400])
                    pop = [z for z in pop if id(z) in keep]
            buf += [dict(r, i=j) for r in rows]
            if n % 100 == 0:
                pd.DataFrame(buf).to_csv(CSV, mode="a", header=not os.path.exists(CSV), index=False); buf = []; fc.flush()
                print(f"{n}개 {time.time()-t0:.0f}초 λ별 최고 " + " ".join(f"{max(z[0][jj] for z in pop):.1f}" for jj in range(len(LAMS))), flush=True)
