"""진화 탐색: 무작위로 시작 → 선택 점수(2000~12, 연 − 1.5|MDD|) 상위 개체를 변이. 확인(2013~·다른 시장)은 기록만.
사용: evo.py <출력이름> <시드> <일꾼 수>"""
import os, sys, json, time, warnings; warnings.filterwarnings("ignore")
from multiprocessing import Pool
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path.insert(0, f"{SP}/night")
import numpy as np, pandas as pd, lib
NAME, SEED, NW = sys.argv[1], int(sys.argv[2]), int(sys.argv[3])
CSV, CFG = f"{SP}/night/{NAME}.csv", f"{SP}/night/{NAME}_cfg.jsonl"
def work(arg):
    i, g = arg
    try:
        return i, g, lib.evaluate(g)
    except Exception as ex:
        return i, g, [dict(err=str(ex)[:200])]
if __name__ == "__main__":
    rng = np.random.default_rng(SEED); pop = []      # (점수, i, g)
    import glob                                        # 이전 탐색 상위 개체로 시작 (빠진 키는 기본값)
    for f in glob.glob(f"{SP}/night/evo*.csv"):
        if f == CSV: continue
        try:
            d = pd.read_csv(f); d = d[d.get("err").isna()] if "err" in d else d
            d["s"] = d.c0012 + 1.5 * d.m0012; best = d.groupby("i").s.max().sort_values(ascending=False).head(300)
            cfg = {}
            for line in open(f.replace(".csv", "_cfg.jsonl")):
                z = json.loads(line)
                if z["i"] in best.index: cfg[z["i"]] = z["g"]
            for k_, v_ in best.items():
                if k_ in cfg: pop.append((float(v_), int(k_), {**lib.D0, **cfg[k_]}))
        except Exception as ex: print("seed skip", f, ex)
    print("시작 개체", len(pop), flush=True)
    i = SEED * 10**7; n = 0; t0 = time.time(); buf = []
    def nxt():
        global i
        while True:
            i += 1
            if len(pop) < 200 or rng.random() < 0.15: g = lib.rand(rng) if rng.random() < 0.8 else lib.mutate(lib.D0, rng)
            else:
                top = sorted(pop, key=lambda z: -z[0])[:40]; g = lib.mutate(top[int(rng.integers(len(top)))][2], rng)
            yield i, g
    with Pool(NW, initializer=lib.init) as pool, open(CFG, "a") as fc:
        for j, g, rows in pool.imap_unordered(work, nxt(), chunksize=2):
            n += 1; fc.write(json.dumps(dict(i=j, g=g)) + "\n")
            ok = [r for r in rows if "err" not in r]
            if ok:
                best = max(lib.score_sel(r) for r in ok); pop.append((best, j, g))
                if len(pop) > 4000: pop = sorted(pop, key=lambda z: -z[0])[:2000]
            buf += [dict(r, i=j) for r in rows]
            if n % 100 == 0:
                pd.DataFrame(buf).to_csv(CSV, mode="a", header=not os.path.exists(CSV), index=False); buf = []; fc.flush()
                top = sorted(pop, key=lambda z: -z[0])[:1]
                print(f"{n}개 {time.time()-t0:.0f}초 최고 선택점수 {top[0][0]:.1f}" if top else n, flush=True)
