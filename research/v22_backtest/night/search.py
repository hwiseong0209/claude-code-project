"""밤샘 무작위 탐색: 전략 숫자 + 상승장 위험 규칙 + 옆 자산 섞기. 결과는 CSV에 계속 추가.
선택 = 2000~12, 확인 = 2013~ + 나스닥종합·S&P. 사용: search.py <출력csv> <시드>"""
import os, sys, time, json, random, warnings; warnings.filterwarnings("ignore")
from multiprocessing import Pool
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
sys.path[:0] = [f"{SP}/night/eng", "/home/user/quant/bot"]
import numpy as np, pandas as pd
import final_engine as E, nasdaq_bot as NB
OUT, SEED = sys.argv[1], int(sys.argv[2])
MK = {}; SL = None; CASH = None
def init():
    global MK, SL, CASH
    E.LOADER = NB.live_loader
    MK = {k: E.market(k) for k in ("NDX", "IXIC", "SPX")}
    dat = pd.read_pickle(f"{SP}/rot/data.pkl"); B, L = dat["B"], dat["L"]; CASH = dat["cash"]
    SL = {"현금": CASH, "금1": B.GOLD, "금2": L.GOLD, "금채": (B.GOLD + B.BOND) / 2}
def st(r):
    e = (1 + r).cumprod(); y = (e.index[-1] - e.index[0]).days / 365.25
    return ((e.iloc[-1]) ** (1 / y) - 1) * 100 if e.iloc[-1] > 0 else -100.0, (e / e.cummax() - 1).min() * 100
def sample(rng):
    o = dict(NB.PARAMS["ovl"]); u = rng.uniform; ch = rng.choice
    o.update(er=round(u(0.3, 0.5), 2), ext=round(u(1.1, 1.3), 2), ext_k=round(u(0.3, 1.0), 2), vol=round(u(1.2, 2.2), 2), vol_k=round(u(0.3, 1.0), 2),
             vts_k=round(u(0.2, 1.0), 2), rate=round(u(0.6, 1.4), 2), rate_k=round(u(0.2, 1.0), 2), adx=float(ch([15, 20, 25, 30])),
             short_k=float(ch([0.0, 1.0, 1.5, 2.0])), floor=float(ch([0.0, 3.0])), santa=bool(ch([True, False])))
    sp = list(o["spike"]); sp[4] = round(u(0.0, 1.0), 2); o["spike"] = tuple(sp)
    p = dict(NB.PARAMS, ovl=o, vt=round(u(0.35, 0.7), 2), band=float(ch([0.1, 0.25, 0.4, 0.6])))
    rm = ch(["v21", "v13", "off"])
    if rm == "v13": p.update(bear_full=False, gate_off=False)
    if rm == "off": p.update(rsi=False)
    p.update(rsi_thr=float(ch([20, 25, 30, 35])), rsi_stop=float(ch([0.15, 0.2, 0.3, 0.4])), tp=float(ch([0.05, 0.07, 0.1, 0.15])))
    if ch([True, True, False]): p["bounce"] = dict(NB.PARAMS["bounce"], hold=int(ch([20, 40, 60])))
    else: p.pop("bounce", None)
    if not ch([True, True, False]): p.pop("semi", None)
    nx = {}
    if ch([True, False]): nx["cap"] = float(ch([1.5, 2.0, 2.5]))
    if ch([True, False]): nx.update(n50=int(ch([20, 50, 100, 150])), k50=round(u(0.2, 0.9), 2))
    if ch([True, False]): nx.update(dd=float(ch([0.05, 0.08, 0.1, 0.15])), kdd=round(u(0.2, 0.9), 2))
    if ch([True, False]): nx.update(r20=float(ch([0.04, 0.06, 0.08, 0.1])), rn=int(ch([5, 10, 20])), kr=round(u(0.2, 0.9), 2))
    if nx: p["nx"] = nx
    return p, rm
def work(arg):
    i, p, rm = arg
    try:
        rows = []; R = {}
        for k, m in MK.items():
            e = E.run(m, **p)[0]; R[k] = e.pct_change()["2000-01-03":].fillna(0)
        base = dict(i=i, rsi=rm, cfg=json.dumps({k: v for k, v in p.items() if k not in ("instr", "exec_mode", "dist_lag", "rsi_exit")}, default=str))
        for k in ("IXIC", "SPX"):
            base[f"{k}_c"], base[f"{k}_m"] = st(R[k])
        r = R["NDX"]; ix = r.index
        for sn, s in SL.items():
            s = s.reindex(ix).fillna(0)
            for w in (1.0, 0.9, 0.8, 0.7, 0.6, 0.5):
                if w == 1.0 and sn != "현금": continue
                x = w * r + (1 - w) * s
                a, b, c = st(x), st(x[:"2012-12-31"]), st(x["2013-01-01":])
                rows.append(dict(base, sleeve=sn if w < 1 else "-", w=w, c00=a[0], m00=a[1], c0012=b[0], m0012=b[1], c13=c[0], m13=c[1]))
        return rows
    except Exception as ex:
        return [dict(i=i, err=str(ex)[:200])]
if __name__ == "__main__":
    rng = np.random.default_rng(SEED)
    def gen():
        i = 0
        while True:
            p, rm = sample(rng); yield (SEED * 10**7 + i, p, rm); i += 1
    n, t0, buf = 0, time.time(), []
    with Pool(3, initializer=init) as pool:
        for rows in pool.imap_unordered(gen_ := gen(), chunksize=4) if False else pool.imap_unordered(work, gen(), chunksize=4):
            buf += rows; n += 1
            if n % 50 == 0:
                df = pd.DataFrame(buf); df.to_csv(OUT, mode="a", header=not os.path.exists(OUT), index=False); buf = []
                print(f"{n}개 {time.time()-t0:.0f}초", flush=True)
