"""bot/sig_core.py가 시험 코드(kr_fix.load)와 같은 거래를 내는지 확인. 하나라도 다르면 실패."""
import sys, os, io, contextlib; sys.dont_write_bytecode = True; sys.path[:0] = ["/home/user/claude-code-project/bot", os.path.dirname(os.path.abspath(__file__))]
with contextlib.redirect_stdout(io.StringIO()): import kr_fix; from tqqq import pd, np, SP
import sig_core as S; from many_pri import macct; import all6m
TR, C, pk, Y = kr_fix.load(); bad = 0
def cmp(name, A, B, tz=None):
    global bad
    a = pd.DataFrame([(x["d"], x["e"], round(x["r"], 10), x["w"]) for x in A], columns="d e r w".split())
    if tz: a["d"] = S.pd.DatetimeIndex(a.d).tz_localize("Asia/Seoul").tz_convert("America/New_York").tz_localize(None); a["e"] = S.pd.DatetimeIndex(a.e).tz_localize("Asia/Seoul").tz_convert("America/New_York").tz_localize(None)
    b = B[["d", "e", "r", "w"]].copy(); b["r"] = b.r.round(10); b = b.reset_index(drop=True)
    ok = len(a) == len(b) and (a.values == b.values).all(); bad += not ok; print(f"{name}: 새 코드 {len(a)}번 / 시험 {len(b)}번 -> {'같음' if ok else '다름!'}")
    if not ok: print(pd.concat([a.add_suffix('_새'), b.add_suffix('_시험')], axis=1).head(8).to_string())
Z = {k: all6m.m15(k) for k in ("KORU", "UPRO", "QQQ", "TQQQ")}; Q = pd.Timedelta("15min"); out = {}
for k in ("KORU", "UPRO"): out[k] = S.half(S.us_bars(Z[k]), .002)[0]; cmp(k, out[k], TR[k])
pq = S.us_bars(Z["QQQ"]); out["NQ"] = S.full(pq, Z["TQQQ"], .002, ts=pd.DatetimeIndex(pq.e), bl=Q)[0]; cmp("★나스닥->TQQQ", out["NQ"], TR["NQ"])
kk_ = S.kr_bars(Y[("^KS11", "h")], Y[("^KS11", "d")].c); out["KK"] = S.full(kk_, Z["KORU"], .002, ts=S.kr_ts(kk_), bl=Q)[0]; cmp("★코스피->KORU", out["KK"], TR["KK"])
kq = S.kr_bars(Y[("233740.KS", "h")], Y[("233740.KS", "d")].c); out["KQ"] = S.half(kq, .0023)[0]; cmp("★코스닥", out["KQ"], TR["KQ"], tz=True)
for x in out["KQ"]:
    f = lambda t: pd.DatetimeIndex([t]).tz_localize("Asia/Seoul").tz_convert("America/New_York").tz_localize(None)[0]; x["d"], x["e"] = f(x["d"]), f(x["e"])
R = pd.read_pickle(f"{SP}/stop_trend.pkl"); out["SOXL"] = [dict(d=r.d, e=r.e, w=r.w) for r in R["SOXL"][0].itertuples()]
L = ["KQ", "SOXL", "KORU", "KK", "NQ", "UPRO"]; pri = {k: i for i, k in enumerate(L)}; dec, cur = S.account(out, pri, "2024-12-24")
e, dd, used, cut, v = macct({k: TR[k] for k in L}, C, pri); u2 = {k: sum(1 for d in dec if d[2] == k and d[1] != "안 삼") for k in L}; c2 = sum(d[1] == "갈아탐" for d in dec)
ok = u2 == used and c2 == cut; bad += not ok; print("통장 결정: 새 코드", u2, "갈아탐", c2, "/ 시험", used, "갈아탐", cut, "->", "같음" if ok else "다름!")
print("결과:", "모두 같음" if bad == 0 else f"{bad}곳 다름"); sys.exit(bad)
