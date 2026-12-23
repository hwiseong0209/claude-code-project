"""스레드 글의 주장 검증.

1) 비트 롱 줄청산 -> 이더 숏이 비트 숏보다 낫다 (이더가 더 많이 움직인다)
4) 물리면 물타기 -> 평단 근처 오면 탈출
+) 15분봉 마감 2분 전에 확 떨구거나 확 올리는 경우가 많다
"""
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, __file__.rsplit("/", 1)[0])
from backtest import stats  # noqa: E402
from common import detect_events, load_1m  # noqa: E402

TAKER = 0.0007
MAKER = 0.0002

feat = pd.read_parquet(__file__.rsplit("/", 2)[0] + "/data/BTC_5m_feat.parquet")
B, E = load_1m("BTCUSDT"), load_1m("ETHUSDT")
ev = detect_events(feat, 4, 3)
ll = ev[ev.side == "long_liq"].reset_index(drop=True)
entry_ts = ll["ts"] + pd.Timedelta(minutes=1)


# ---------- 1) ETH vs BTC ----------
def fwd(k, ts, h):
    i = k.index.get_indexer(ts)
    o, c = k["open"].to_numpy(), k["close"].to_numpy()
    return c[i + h - 1] / o[i] - 1


print("=== 1) 비트 롱 줄청산 직후: 숏 포지션 손익 (비용 차감 전, %) ===")
for h in [15, 60, 240]:
    rb, re = -fwd(B, entry_ts, h), -fwd(E, entry_ts, h)
    print(f"{h:>4}분 | BTC숏 평균 {rb.mean()*100:+.3f} 표준편차 {rb.std()*100:.3f} 승률 {(rb>0).mean()*100:.1f}%"
          f" | ETH숏 평균 {re.mean()*100:+.3f} 표준편차 {re.std()*100:.3f} 승률 {(re>0).mean()*100:.1f}%"
          f" | ETH/BTC 움직임 크기 비율 {np.median(np.abs(re))/np.median(np.abs(rb)):.2f}x")


# ---------- 4) 물타기 ----------
def martingale(k, ts, step=0.01, max_adds=4, tp=0.005, max_hold=1440, conservative=True):
    """이벤트 때 1단위 숏. 불리하게 step만큼 갈 때마다 1단위 추가(최대 max_adds회).
    추가 전엔 +tp에서 익절, 추가 후엔 평단 복귀 시 탈출. max_hold분 지나면 시장가 정리.
    수익률은 '계좌 대비' (1단위 = 계좌 100%, 최대 5배까지 노출)."""
    o, h, l, c = (k[x].to_numpy() for x in ["open", "high", "low", "close"])
    idx = k.index.get_indexer(ts)
    out = []
    for i0 in idx:
        units, cost_basis = 1, o[i0]
        entries = [o[i0]]
        fees = TAKER
        res = None
        for j in range(i0, min(i0 + max_hold, len(o))):
            avg = np.mean(entries)
            added = False
            # 불리(가격 상승) -> 물타기
            while units < 1 + max_adds and h[j] >= entries[-1] * (1 + step):
                entries.append(entries[-1] * (1 + step))
                units += 1
                fees += MAKER
                avg = np.mean(entries)
                added = True
            if added and conservative:
                continue  # 같은 1분봉 안에서 고가->저가 순서를 알 수 없으므로 이 봉에선 탈출 불가
            target = avg * (1 - tp) if units == 1 else avg * (1 - 0.0005)  # 평단 근처(0.05% 아래)
            if l[j] <= target:
                pnl = units * (1 - target / avg) - fees - units * MAKER
                res = (pnl, units, "TP" if units == 1 else "본전탈출", j - i0)
                break
        if res is None:
            j = min(i0 + max_hold, len(o)) - 1
            avg = np.mean(entries)
            pnl = units * (1 - c[j] / avg) - fees - units * TAKER
            res = (max(pnl, -1.0), units, "시간초과 손절", j - i0)
        out.append(res)
    return pd.DataFrame(out, columns=["pnl", "units", "why", "mins"])


print("\n=== 4) 물타기 (ETH 숏, 1%마다 추가 최대 4회, 평단 오면 탈출, 24시간 제한) ===")
m = martingale(E, entry_ts)
st = stats(m["pnl"])
print(f"거래 {st['n']}회 | 승률 {st['win']*100:.1f}% | 평균 {st['avg']*100:+.2f}% | 평균이익 {st['avg_win']*100:+.2f}%"
      f" | 평균손실 {st['avg_loss']*100:+.2f}% | 최악 {m.pnl.min()*100:+.1f}% | 누적 {st['total']*100:+.1f}%")
print(m.groupby("why").agg(횟수=("pnl", "size"), 평균손익=("pnl", lambda s: round(s.mean() * 100, 2)),
                           최악=("pnl", lambda s: round(s.min() * 100, 1))).to_string())
m.to_csv(__file__.rsplit("/", 2)[0] + "/reports/martingale_trades.csv", index=False)

# 물타기 없이 같은 진입 + 같은 익절, 손절 -2%
print("\n(비교) 물타기 없이: 같은 진입, +0.5% 익절 / 손절 없음 / 24시간 뒤 정리")
m2 = martingale(E, entry_ts, step=0.02, max_adds=0)
st2 = stats(m2["pnl"])
print(f"거래 {st2['n']}회 | 승률 {st2['win']*100:.1f}% | 평균 {st2['avg']*100:+.2f}% | 최악 {m2.pnl.min()*100:+.1f}%")


# ---------- +) 15분봉 마감 직전 ----------
print("\n=== +) 15분봉 안에서 몇 번째 1분봉이 가장 크게 움직이나 (BTC, 2022~2026) ===")
for name, k in [("BTC", B), ("ETH", E)]:
    absret = (k["close"] / k["open"] - 1).abs()
    rng = k["high"] / k["low"] - 1
    pos = k.index.minute % 15
    g = pd.DataFrame({"abs": absret, "rng": rng, "pos": pos}).groupby("pos").mean()
    g = g / g.mean()
    print(name, "1분 변동폭(평균=1.00): " + " ".join(f"{p}:{v:.2f}" for p, v in g["rng"].items()))
