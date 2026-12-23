"""워크포워드용 후보 전략들의 일별 자산 곡선(연구 엔진, 나스닥100) 계산 -> cands.pkl"""
import sys, random, pickle, warnings; warnings.filterwarnings("ignore")
sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot", "/home/user/quant/monitor"]
import numpy as np, pandas as pd, final_engine as E, nasdaq_bot as NB, monthly_check as MC
from multiprocessing import Pool
B = dict(NB.PARAMS); BO = dict(B["bounce"])
C = [("v21", B)] + [(n, kw) for n, kw in MC.V[1:]]                      # ① 숫자 하나씩 바꾼 변형 108개
for u in (0.07, 0.10, 0.13):                                            # ② 반등 규칙 격자 + 끄기
    for N in (15, 20, 30):
        for g in (-0.15, -0.20, -0.25, -0.30):
            for h in (20, 40, 60):
                for sl in (None, -0.005):
                    cfg = dict(BO, u=u, N=N, g=g, hold=h, slope=sl)
                    if cfg == BO: continue
                    C.append((f"반등 u{u} N{N} g{g} h{h} s{sl}", dict(B, bounce=cfg)))
C.append(("반등 끔", dict(B, bounce=None)))
TOG = dict(semi=None, bm=None, ovl=False, bear_full=False, gate_off=False, kill_short=False)   # ③ 모듈 켜기/끄기 조합
import itertools
for bits in itertools.product((0, 1), repeat=len(TOG)):
    if not any(bits): continue
    kw = dict(B); nm = []
    for (k, v), b in zip(TOG.items(), bits):
        if b: kw[k] = v; nm.append(f"{k}끔")
    C.append(("구조 " + "+".join(nm), kw))
random.seed(7)                                                           # ④ 무작위 조합 2000개 (여러 숫자 동시에)
keys1 = list(MC.P1); keys2 = list(MC.P2)
for i in range(2000):
    kw = dict(B); kw["ovl"] = dict(B["ovl"]); nm = []
    for k in random.sample(keys1, random.randint(1, 4)):
        v = random.choice(MC.P1[k]); kw[k] = v; nm.append(f"{k}={v}")
    for k in random.sample(keys2, random.randint(0, 3)):
        v = random.choice(MC.P2[k]); kw["ovl"][k] = v; nm.append(f"ovl.{k}={v}")
    if random.random() < 0.5:
        cfg = dict(BO, u=random.choice((0.07, 0.10, 0.13)), N=random.choice((15, 20, 30)), g=random.choice((-0.15, -0.20, -0.25, -0.30)),
                   hold=random.choice((20, 40, 60)), slope=random.choice((None, -0.005)))
        kw["bounce"] = cfg; nm.append(f"반등 u{cfg['u']} N{cfg['N']} g{cfg['g']} h{cfg['hold']} s{cfg['slope']}")
    if random.random() < 0.2:
        k = random.choice(list(TOG)); kw[k] = TOG[k]; nm.append(f"{k}끔")
    C.append(("조합 " + ", ".join(nm), kw))
M = None
def init():
    global M; M = E.market("NDX")
def work(c):
    nm, kw = c
    try:
        e = E.run(M, **kw)[0]; return nm, e.to_numpy(dtype=float)
    except Exception as ex:  # noqa: BLE001
        return nm, repr(ex)
if __name__ == "__main__":
    idx = E.market("NDX")["idx"]
    print("후보", len(C), flush=True)
    out, bad = {}, []
    with Pool(4, initializer=init) as p:
        for i, (nm, e) in enumerate(p.imap(work, C, chunksize=8)):
            if isinstance(e, str): bad.append((nm, e))
            else: out[nm] = e
            if i % 500 == 0: print(i, flush=True)
    print("실패", len(bad), bad[:3])
    pickle.dump(dict(idx=idx, eq=out, names=[n for n, _ in C]), open("/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/wf/cands.pkl", "wb"))
    print("CANDS_DONE", len(out))
