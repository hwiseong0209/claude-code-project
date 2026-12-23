"""봇 코드에 1분씩 자료를 흘려보내 기준 백테스트와 신호 비교. mode: full | down(서버가 가끔 몇 시간 멈춤)"""
import sys, bisect, random, json, numpy as np, pandas as pd; from multiprocessing import Pool; SP = sys.argv[1]; MODE = sys.argv[2]; sys.path[:0] = [f"{SP}/sig", f"{SP}/rsi"]; import soxl_signal as B; from ref import day, ref
z = pd.read_pickle(f"{SP}/sig/J.pkl"); z.index = z.index.as_unit("ns"); M = list(zip((z.index.view("int64") // 10**9).tolist() if z.index.unit == "ns" else z.index.as_unit("s").asi8.tolist(), z.o.tolist(), z.c.tolist())); TS = [x[0] for x in M]; b, E, _ = ref(z); REF = [(d.isoformat(), k, round(float(x), 6)) for d, k, x in E]; bi = b.reset_index(names="s")
import datetime as dt; MAY = dt.datetime(2026, 5, 15)
def part(a):
    k0, k1 = a; bars = [[r.s.isoformat(), float(r.o), float(r.c), int(r.trd)] for r in bi.iloc[max(0, k0 - 600):k0].itertuples()]; s0 = bi.s[k0]; inside = [e for e in REF if e[0] < s0.isoformat()]; assert not inside or inside[-1][1] in ("매도", "손절"), "보유 중에 시작"
    arm = True
    if inside and inside[-1][1] == "손절": arm = bool((b.r[(b.index > pd.Timestamp(inside[-1][0])) & (b.index < s0)] > 30).any())
    st = dict(bars=bars, next=s0.isoformat(), pos=None, armed=arm, seen_min=0, skip=False, sim=1); t0, t1 = B.epoch(s0.to_pydatetime()), B.epoch(bi.s[k1 - 1].to_pydatetime()) + 4 * 3600 + 900; ev, pre, msg, n = [], [], [], 0; rng = random.Random(k0); t = t0 + 20; off = 0
    while t <= t1:
        w = B.wall(t)
        if MODE == "down" and rng.random() < 1 / 400: t += 60 * rng.randint(5, 900); continue
        if (w.weekday() < 5 and w.hour < 21 or w.weekday() == 6 and w.hour >= 20) and (w >= MAY or w.hour >= 4 and w.hour < 21 or w.minute % 10 == 0) or w >= MAY and w.weekday() < 5:
            j = bisect.bisect_right(TS, t); i = bisect.bisect_left(TS, t - (5 if MODE == "down" else 1.2) * 86400); m = M[i:j]; n += 1
            for e in B.advance(st, m, t):
                if e["kind"] == "빈봉": continue
                ev.append((e["s"], e["kind"], round(e["x"], 6), t - e["t"])); msg.append(B.text(e, st))
            p = B.preview(st, m, t)
            if p: pre.append((B.wall(p["b"] - 1).replace(minute=0).isoformat(), p["kind"]))
        t += 60
        if n % 5000 == 0: st = json.loads(json.dumps(st))
    return ev, pre, msg, n, [(x[0], x[2]) for x in st["bars"][-300:]]
if __name__ == "__main__":
    flat = [k for k in range(200, len(bi)) if bi.s[k].hour == 4 and not any(a <= bi.s[k].isoformat() <= c for a, c in zip([e[0] for e in REF if e[1] == "1차"], [e[0] for e in REF if e[1] in ("매도", "손절")]))]; K = [15] + [min(flat, key=lambda k: abs(k - q)) for q in np.linspace(0, len(bi), 9)[1:-1]] + [len(bi)]
    with Pool(4) as p: R = p.map(part, list(zip(K, K[1:])), chunksize=1)
    ev = [e for r in R for e in r[0]]; got = [e[:3] for e in ev if e[1] != "추매없음"]; ref_ = [e for e in REF if e[0] >= bi.s[K[0]].isoformat()]; print(MODE, "실행", sum(r[3] for r in R), "회 | 기준 신호", len(ref_), "봇 신호", len(got), "다른 것", len(set(ref_) ^ set(got)), "순서까지 같음", got == ref_, {k: sum(e[1] == k for e in ev) for k in ("1차", "추매", "추매없음", "매도", "손절")}); d = np.array([e[3] for e in ev]); print("신호까지 걸린 초: 중앙", np.median(d), "최대", d.max()); print([x for x in set(ref_) ^ set(got)][:6])
    pre = [x for r in R for x in r[1]]; real = {(e[0], e[1]) for e in ev}; P = set((pd.Timestamp(a).floor("4h").isoformat(), k) for a, k in pre); print("예고", len(P), "그중 실제로 나온 것", len(P & real), "| 예고 없이 나온 신호", len([e for e in real if e[1] in ("1차", "추매", "매도") and e not in P])); json.dump([m for r in R for m in r[2]], open(f"{SP}/sig/msgs_{MODE}.json", "w"), ensure_ascii=False)
