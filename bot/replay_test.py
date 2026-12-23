"""리플레이 검증: 실제 봇 build()를 날짜별로 상태 파일과 함께 이어서 돌린 결과 == 실행 백테스트(simulate, mode=adj) 인지 비트 단위 비교
사용: python bot/replay_test.py <grid_dir> <시작일> <일수>"""
import os, sys, tempfile, json, warnings
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
tmp = tempfile.mkdtemp()
os.environ["NASDAQ_STATE_DIR"] = tmp
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import numpy as np, pandas as pd
import nasdaq_bot as NB, exec_bt as X, final_engine as E

gd, start, n = sys.argv[1], sys.argv[2], int(sys.argv[3])
G = X.load_grids(gd)
m = E.market("NDX"); idx = m["idx"]
days = [d for d in idx if d >= pd.Timestamp(start)][:n]
fx = float(NB.raw_close("KRW%3DX")["close"].iloc[-1])
cash0 = NB.CAPITAL_KRW / fx
df, tk = X.simulate(G, idx, "adj", cash0=cash0, start=days[0], end=days[-1], keep_orders=True)
bad = 0
for i, d in enumerate(days):
    b = NB.build(as_of=str(d.date()))
    NB.save_state(b["st"])
    # 1) 격자 동일
    g0 = G[d]
    same_g = np.array_equal(b["g"]["x"], g0["x"]) and np.array_equal(b["g"]["tw"], g0["tw"]) and np.array_equal(b["g"]["pw"], g0["pw"])
    # 2) 주문 전 보유·주문 동일
    ht, hp, cash, orders = tk[d]
    pre = json.load(open(os.path.join(tmp, "nasdaq_state.json")))
    same_o = [tuple(o) for o in pre["ticket"]["orders"]] == [tuple(o) for o in orders]
    st = b["st"]
    same_h = (st["ht"], st["hp"]) == (ht, hp) and abs(st["cash"] - cash) < 1e-9
    if not (same_g and same_o and same_h):
        bad += 1
        print("DIFF", d.date(), same_g, same_o, same_h, (st["ht"], st["hp"], st["cash"]), (ht, hp, cash))
        print("  bot:", pre["ticket"]["orders"]); print("  sim:", orders)
        if bad > 3:
            break
    if i == len(days) - 1:
        print(NB.message(b))
print(f"리플레이 {len(days)}일: 다른 날 {bad}일 (격자·보유·현금·주문 전부 비교)")
