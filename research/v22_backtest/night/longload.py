"""긴 역사 로더: ETF 상장 전은 지수로 이어 붙임 (QQQ←^NDX, SPY←^GSPC, SMH←^SOX). 지수는 1927~ 전체. 디스크 캐시."""
import os, json, time, copy
SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad"
CD = f"{SP}/night/longjson"; os.makedirs(CD, exist_ok=True)
STITCH = {"QQQ": "%5ENDX", "SPY": "%5EGSPC", "SMH": "%5ESOX"}
_mem = {}
def _fetch(t):
    f = f"{CD}/{t}.json"
    if os.path.exists(f): return json.load(open(f))
    import sys; sys.path.insert(0, "/home/user/quant/bot"); import nasdaq_bot as NB
    j = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?period1=-1420070400&period2={int(time.time())}&interval=1d&events=div%2Csplit")
    json.dump(j, open(f, "w")); return j
def _stitch(j, p):
    r = j["chart"]["result"][0]; rp = p["chart"]["result"][0]
    ts, q = r["timestamp"], r["indicators"]["quote"][0]
    adj = r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]
    t0 = ts[0]; k0 = next(i for i in range(len(ts)) if q["close"][i] is not None and adj[i] is not None)
    tsp, qp = rp["timestamp"], rp["indicators"]["quote"][0]
    # 이음 날짜: 상장 첫날과 같은 날 지수 종가
    day = lambda s: time.strftime("%Y-%m-%d", time.gmtime(s - 5 * 3600))
    dp = {day(s): i for i, s in enumerate(tsp)}
    i0 = dp.get(day(ts[k0]))
    if i0 is None: return j
    fc, fa = q["close"][k0] / qp["close"][i0], adj[k0] / qp["close"][i0]
    pre = [i for i in range(len(tsp)) if tsp[i] < t0 and day(tsp[i]) < day(ts[k0]) and qp["close"][i] is not None]
    out = copy.deepcopy(j); ro = out["chart"]["result"][0]; qo = ro["indicators"]["quote"][0]
    ro["timestamp"] = [tsp[i] for i in pre] + ts
    for key in ("open", "high", "low", "close"):
        qo[key] = [(qp[key][i] if qp[key][i] is not None else qp["close"][i]) * fc for i in pre] + q[key]
    qo["volume"] = [qp["volume"][i] or 0 for i in pre] + q["volume"]
    ro["indicators"]["adjclose"] = [{"adjclose": [qp["close"][i] * fa for i in pre] + adj}]
    return out
def loader(t):
    if t not in _mem:
        j = _fetch(t)
        if t in STITCH: j = _stitch(j, _fetch(STITCH[t]))
        _mem[t] = j
    return _mem[t]
