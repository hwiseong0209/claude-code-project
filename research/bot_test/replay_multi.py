"""master_v3 봇(bot/multi_signal.py) 다시 돌리기 시험.
가격 자료 한 벌(snap.pkl: 야후 15분봉 60일, 한국 야후 1시간봉·일봉, 네이버 1분봉)을 '그 시각에 봤을 자료'로 잘라 1분(또는 5분)마다 봇에 넣고,
봇이 낸 매매(1차·2차·매도·손절, 통장의 삼/갈아탐/안 삼)를 같은 자료로 한 번에 계산한 기준과 비교한다. 다른 것 0이어야 통과.
- 만들어지는 중인 하위 봉(15분봉·1분봉)의 종가는 일부러 엉뚱한 값(가끔 손절가 밑)으로 넣음: 봇이 덜 끝난 봉을 쓰면 다른 것이 생김.
- 네이버 1분봉이 없는 옛날 날은 야후 1시간봉으로 1분봉을 지어냄(정시, 30분(가끔 깊은 꼬리), 59분, 15:30 동시호가 = 공식 종가).
- 속슬은 soxl_signal 대신 같은 규칙(sig_core.half)으로 사건을 만들어 soxl_trades로 넣음(속슬 봇 자체는 signal_replay.py로 따로 검증됨).
- mode down: 서버가 가끔 5분~3시간 멈춤.
쓰기: python3 replay_multi.py SNAP 시작(뉴욕) 끝(뉴욕) full|down 씨앗"""
import sys, random, json, pickle, time as _t
import numpy as np, pandas as pd
sys.path.insert(0, "/home/user/claude-code-project/bot"); import multi_signal as M, sig_core as S
SNAP, A, B, MODE, SEED = sys.argv[1], pd.Timestamp(sys.argv[2]), pd.Timestamp(sys.argv[3]), sys.argv[4], int(sys.argv[5])
R = random.Random(SEED); D0 = pickle.load(open(SNAP, "rb")); KEND = pd.Timestamp("2026-12-29")      # 한국 자료는 12/28까지만(시험 끝 뒤 것은 안 씀)
US5 = M.US + ["SOXL"]; M.US = US5                  # 시험에서는 속슬 15분봉도 같은 곳에서 받음


def synth(code):
    h, d, mn = D0[code]; first = mn.index[0].normalize(); rows = []
    lastof = pd.Series(h.index, index=h.index).groupby(h.index.normalize()).max()
    for t, o, c in zip(h.index, h.o, h.c):
        day = t.normalize()
        if day >= first or t.hour < 9 or t.hour > 15:
            continue
        rng = random.Random(hash((code, t.value)) & 0xffffffff); mid = min(o, c) * (.75 if rng.random() < .1 else .995)
        rows += [(t, o, o), (t + pd.Timedelta("30min"), mid, mid), (t + pd.Timedelta("59min"), c, c)]
        if t == lastof[day]:                                   # 그날 마지막 1시간봉 뒤에 15:30 동시호가(공식 종가, 없으면 그 봉 종가)
            x = float(d[day]) if day in d.index else c; rows.append((day + pd.Timedelta(hours=15, minutes=30), x, x))
    z = pd.DataFrame(rows, columns=["t", "o", "c"]).set_index("t"); z = pd.concat([z, mn]); z = z[~z.index.duplicated(keep="last")].sort_index()
    return z[z.index < KEND]


KM = {c: synth(c) for c in ("233740", "KOSPI")}
NOW = [0]


def mins(sym):
    """15분봉 하나를 1분봉 셋으로: 시작(시가), 7분(가끔 깊은 꼬리), 14분(종가)"""
    z = D0[sym]; rows = []
    for t, o, c in zip(z.index, z.o, z.c):
        rng = random.Random(hash((sym, t.value)) & 0xffffffff); mid = min(o, c) * (.7 if rng.random() < .1 else .998)
        end = 11 if sym == "UPRO" and rng.random() < .5 else 14          # UPRO는 마지막 1분에 거래가 없는 때가 많음
        rows += [(t, o, o), (t + pd.Timedelta("7min"), mid, mid), (t + pd.Timedelta(minutes=end), c, c)]
    return pd.DataFrame(rows, columns=["t", "o", "c"]).set_index("t")


UM = {s: mins(s) for s in US5}


class Fake:
    def us15(s, sym, now):
        z = D0[sym]; return z[(z.index + M.M1 <= now) & (z.index >= now - pd.Timedelta(days=60))].copy()

    def us1m(s, sym, a_s, b_s):
        now = M.ny(min(b_s - 60, NOW[0])); a = M.ny(a_s); z = UM[sym]; z = z[(z.index >= a) & (z.index <= now)].copy()
        if len(z) and z.index[-1] + M.M1 > now:                   # 만들어지는 중인 1분: 종가는 엉뚱한 값
            z.iloc[-1, z.columns.get_loc("c")] = z.c.iloc[-1] * R.choice([.7, .95, 1.0, 1.05])
        return z

    def kr_yahoo(s, code):
        h, d, _ = D0[code]; return h[h.index < KEND], d[d.index < KEND]

    def kr_min(s, code, since, now_k):
        z = KM[code]; z = z[(z.index >= since + pd.Timedelta(hours=9)) & (z.index <= now_k)].copy()
        if len(z) and z.index[-1] + M.M1 > now_k:
            z.iloc[-1, z.columns.get_loc("c")] = z.c.iloc[-1] * R.choice([.7, .97, 1.03])
        return z


def soxl_stub(sst, D, now):
    """속슬: 같은 규칙으로 계산해 soxl_signal 모양의 사건을 만들어 soxl_trades로"""
    o = M.product("UPRO", {"UPRO": D["SOXL"], "lastmin": {"UPRO": D["lastmin"].get("SOXL")}}, now, None); o["k"] = "SOXL"; T = list(o["T"]); ev = []
    if T and T[-1]["w"] == "보유":
        hit = M.live_stop(o)
        if hit:
            T[-1] = dict(T[-1], w="손절", x=hit[1], e=hit[0], live=True)
    done = sst.setdefault("done", [])
    for x in T:
        if x["d"] < sst["t0"]:
            continue
        b = f"{x['d']}"
        for kind, key, s_, xx in [("1차", b + "1", x["d"], x["p1"])] + ([("추매", b + "2", x["legs"][1][0], x["p2"])] if x["p2"] else []) + \
                ([(x["w"], b + "3", x["e"], x["x"])] if x["w"] != "보유" else []):
            if key in done:
                continue
            done.append(key); ev.append(dict(kind=kind, s=(pd.Timestamp(s_) - pd.Timedelta(hours=4)).isoformat(), x=float(xx), t=int(pd.Timestamp(now).tz_localize("America/New_York", ambiguous=True).timestamp()) if kind == "손절" else None))
    if o["st"]["pos"] is not None and T and T[-1]["w"] == "손절":
        o["st"] = dict(pos=None, arm=False)
    return ev, o


def times():
    """돌릴 시각(초): 4시간 경계·한국 봉 끝 앞뒤 12분은 1분마다, 나머지는 5분마다"""
    u = int(A.tz_localize("America/New_York").timestamp()); end = int(B.tz_localize("America/New_York").timestamp()); out = []
    while u <= end:
        t, k = M.ny(u), M.kst(u); m = t.hour * 60 + t.minute; near = (m % 240 >= 228 or m % 240 <= 12)
        km = k.hour * 60 + k.minute; near |= any(abs(km - x) <= 12 for x in (13 * 60, 15 * 60 + 30))
        if near or t.minute % 5 == 0:
            out.append(u)
        u += 60
    return out


def main():
    st = dict(t0=A.isoformat(), ev=[], post=[], pre=[], outbox=[], fail={}); store = M.Store(None); net = Fake(); sst = dict(t0=A); msgs = []; n = 0; T0 = _t.time(); skip_to = None
    for now_s in times():
        t = M.ny(now_s)
        if MODE == "down":
            if skip_to and t < skip_to:
                continue
            if R.random() < 1 / 300:
                skip_to = t + pd.Timedelta(minutes=R.choice([5, 15, 40, 90, 180])); continue
        NOW[0] = now_s; D, err = M.gather(net, store, now_s); assert not err, err
        ev, sv = soxl_stub(sst, D, t); sv["T"] = M.soxl_trades(st, ev)
        for m_ in M.run(st, D, now_s, sv):
            msgs.append((t.isoformat(), m_))
        n += 1
        if n % 2000 == 0:
            st = json.loads(json.dumps(st, default=str)); print("…", t, n, f"{_t.time() - T0:.0f}초", flush=True)
    # 기준: 끝난 자료 전부로 한 번에
    tt = B + pd.Timedelta("15min"); now_s = tt.tz_localize("America/New_York").timestamp()
    Dt = dict(D); Dt.update({s: D0[s][D0[s].index + M.Q15 <= B] for s in US5})
    P = {k: M.product(k, Dt, tt, None) for k in M.PRI if k != "SOXL"}
    so = M.product("UPRO", {"UPRO": Dt["SOXL"]}, tt, None); so["k"] = "SOXL"; P["SOXL"] = so
    TR = {k: [x for x in P[k]["T"] if pd.Timestamp(x["d"]) >= A and (x["w"] != "보유" or True)] for k in M.PRI}
    dec, cur = S.account(TR, M.RANK, A); hold = [(pd.Timestamp(t), k) for t, w, k, prev in dec if w in ("삼", "갈아탐")]
    want = set()
    for t, w, k, prev in dec:
        x = next(y for y in TR[k] if pd.Timestamp(y["d"]) == pd.Timestamp(t)); want.add(("1차", k, pd.Timestamp(t).isoformat(), round(float(x["p1"]), 4), w + ("" if prev is None else "|" + prev)))
        if w == "안 삼":
            continue
        if x.get("p2") and M.held(hold, pd.Timestamp(x["legs"][1][0]), k, x, False):
            want.add(("2차", k, pd.Timestamp(x["d"]).isoformat(), round(float(x["p2"]), 4), ""))
        if x["w"] in ("매도", "손절") and M.held(hold, pd.Timestamp(x["e"]), k, x, True):
            want.add((x["w"], k, pd.Timestamp(x["d"]).isoformat(), round(float(x["x"]), 4), ""))
    got, late = set(), []
    for kind, k, t, x, d_, seen, trd in st["rec"]:
        if kind in ("1차", "2차", "매도", "손절"):
            got.add((kind, k, (t if kind == "1차" else trd), round(float(x), 4), d_ if kind == "1차" else ""))
            late.append(((pd.Timestamp(seen) - pd.Timestamp(t)).total_seconds() / 60, kind, k, t))
    print(MODE, SEED, A.date(), "~", B.date(), "| 돌린 횟수", n, f"| {(_t.time() - T0) / max(n, 1):.2f}초/번", "| 기준", len(want), "봇", len(got), "다른 것", len(want ^ got))
    for x in sorted(want - got):
        print("  기준에만", x)
    for x in sorted(got - want):
        print("  봇에만", x)
    L = sorted(late)
    print("  늦은 정도(분) 최대", [f"{a:.0f} {b} {c} {d}" for a, b, c, d in L[-4:]], "| 미리 나온 것", [x for x in L if x[0] < 0][:3])
    from collections import Counter
    print("  글 종류", Counter(m_.split("\n")[0][:2] for _, m_ in msgs), "| 상품별 1차", Counter(k for (kind, k, *_r) in want if kind == "1차"))
    pickle.dump(dict(msgs=msgs, rec=st["rec"], want=sorted(want)), open(SNAP.replace(".pkl", f"_out_{MODE}_{SEED}.pkl"), "wb"))


if __name__ == "__main__":
    main()
