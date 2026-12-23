"""v7 리플레이: 실제 봇 build()(나스닥+SOXL)를 날짜별로 이어서 돌린 결과 == simulate7(mode=adj) 비트 단위 비교
사용: python bot/replay_test7.py <grid_dir> <시작일> <일수>"""
import os, sys, tempfile, json, warnings
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
tmp = tempfile.mkdtemp(); os.environ["NASDAQ_STATE_DIR"] = tmp
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import numpy as np, pandas as pd
import nasdaq_bot as NB, exec_bt as X, final_engine as E
gd, start, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
G = X.load_grids(gd); m = E.market("NDX"); idx = m["idx"]
days = [d for d in idx if d >= pd.Timestamp(start)][:n]
fx = float(NB.raw_close("KRW%3DX")["close"].iloc[-1]); cash0 = NB.CAPITAL_KRW / fx
df, tr, tk = X.simulate7(G, idx, "adj", cash0=cash0, start=days[0], end=days[-1], keep=True)
bad = 0; soxl_days = 0
for d in days:
    b = NB.build(as_of=str(d.date())); NB.save_state(b["st"])
    pre = json.load(open(os.path.join(tmp, "nasdaq_state.json")))
    ht, hp, cash, hs, sx, orders, sorders, budget = tk[d]
    st = b["st"]
    same_o = [tuple(o) for o in pre["ticket"]["orders"]] == [tuple(o) for o in orders]
    same_s = [list(o) for o in pre["ticket"]["soxl"]] == [list(o) for o in sorders] and abs(pre["ticket"]["budget"] - budget) < 1e-9
    same_h = (st["ht"], st["hp"], st["hs"]) == (ht, hp, hs) and abs(st["cash"] - cash) < 1e-9 and st["sx"]["k"] == sx["k"] and abs(st["sx"]["avg"] - sx["avg"]) < 1e-9
    soxl_days += bool(sorders) or hs > 0
    if not (same_o and same_s and same_h):
        bad += 1
        print("DIFF", d.date(), same_o, same_s, same_h, (st["ht"], st["hp"], st["hs"], round(st["cash"], 4), st["sx"]), (ht, hp, hs, round(cash, 4), sx))
        print("  bot soxl:", pre["ticket"]["soxl"]); print("  sim soxl:", sorders)
        print("  bot orders:", pre["ticket"]["orders"]); print("  sim orders:", orders)
        if bad > 3: break
print(f"리플레이 v7 {len(days)}일 (SOXL 주문·보유 있던 날 {soxl_days}일): 다른 날 {bad}일 (나스닥 주문·SOXL 주문·보유·현금·평단 전부 비교)")
