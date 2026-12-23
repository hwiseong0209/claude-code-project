"""(1) 수수료 0일 때(그로스) 성과  (2) 4시간봉/일봉으로 늘렸을 때 성과."""
import sys
import numpy as np, pandas as pd
sys.path.insert(0, __file__.rsplit("/", 1)[0])
import trend_lib as T

COINS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "UNIUSDT"]
TFH = {"15min": .25, "1h": 1, "4h": 4, "1D": 24}

def run(kind, tf, a, b_, cost):
    T.COST_SIDE, T.FUNDING_PER_H = cost, (0.0001 / 8 if cost > 0 else 0)
    dd, tt = [], []
    for s in COINS:
        b = T.bars(s, tf)
        pos = T.donchian(b, a, b_) if kind == "돈치안" else T.ema_trend(b, a, b_)
        net, pos = T.pnl_from_position(b, pos, TFH[tf])
        dd.append(net.groupby(net.index.floor("1D")).sum())
        tt.append(T.trades_from_position(b, pos, net))
    port = pd.concat(dd, axis=1).fillna(0).mean(axis=1)
    trs = pd.concat(tt)
    out = {}
    for sp, md, mt in (("IS", port.index < T.IS_END, trs.start < T.IS_END), ("OOS", port.index >= T.IS_END, trs.start >= T.IS_END)):
        p, t = T.perf(port[md]), T.trade_stats(trs[mt])
        out[sp] = f"CAGR {p['cagr']*100:6.1f}% 샤프 {p['sharpe']:5.2f} MDD {p['mdd']*100:6.1f}% 승률 {t['win']*100:4.1f}% 거래 {t['n']:5d}"
    return out

rows = [("돈치안","15min",96,48),("돈치안","1h",96,48),("돈치안","1h",384,192),("EMA추세","1h",48,192)]
print("=== (1) 수수료 0 vs 기본 수수료 ===")
for kind, tf, a, b_ in rows:
    for cost in [0.0, 0.0007]:
        o = run(kind, tf, a, b_, cost)
        print(f"{kind} {tf} {a}/{b_} 비용{cost*100:.2f}% | IS {o['IS']} | OOS {o['OOS']}")
print("\n=== (2) 4시간봉 / 일봉 (기본 수수료) ===")
for kind, tf, a, b_ in [("돈치안","4h",30,15),("돈치안","4h",60,30),("돈치안","4h",120,60),("돈치안","1D",20,10),("돈치안","1D",50,25),
                        ("EMA추세","4h",12,48),("EMA추세","4h",24,96),("EMA추세","1D",10,40),("EMA추세","1D",20,80)]:
    o = run(kind, tf, a, b_, 0.0007)
    print(f"{kind} {tf} {a}/{b_} | IS {o['IS']} | OOS {o['OOS']}")
