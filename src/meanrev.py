"""단기 되돌림(평균회귀) 전략 검증 + 터틀과의 조합.

조건: 선물이 실제로 있던 기간만, 일봉 종가 신호 -> 다음날 시가 체결, 편도 비용 0.07%, 실제 펀딩비.
기간: 앞(2019.10~2023.12)으로 보고, 뒤(2024.01~2026.10)로 검증.

규칙 (교과서 값 고정, 몇 개만)
1) 시계열 되돌림(TS): 하루 수익률이 평소 변동성의 k배 이상 급락 -> 롱 / 급등 -> 숏, H일 보유.
   크기: 코인별 하루 변동성 1% 목표(변동성 역가중).
2) 코인 간 되돌림(XS): 매일 최근 L일 수익률 순위, 하위 20% 롱 + 상위 20% 숏(롱숏 같은 금액), H일 보유.
"""
import os
import sys

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import trend_checks as TC  # noqa: E402
import trend_portfolio as T  # noqa: E402

SPLIT = pd.Timestamp("2024-01-01", tz="UTC")
MAJ = ["BTC", "ETH", "XRP", "SOL"]


def hold(sig, H):
    """신호를 H일 동안 유지(겹치면 평균)."""
    return sum(sig.shift(j).fillna(0) for j in range(H)) / H


def ts_reversal(C, perp, cols, k, H, only_long=False):
    r = C[cols].pct_change(fill_method=None)
    vol = r.rolling(20).std().shift(0)
    z = r / vol
    sig = (z < -k).astype(float) - (0 if only_long else (z > k).astype(float))
    size = (0.01 / vol).clip(upper=3)
    return hold(sig * size, H).where(perp[cols], 0)


def xs_reversal(C, perp, L, H, q=0.2):
    r = C.pct_change(L, fill_method=None).where(perp)
    rank = r.rank(axis=1, pct=True)
    n = perp.sum(axis=1)
    longs = (rank <= q).astype(float)
    shorts = (rank > 1 - q).astype(float)
    w = longs.div(longs.sum(axis=1).replace(0, np.nan), axis=0).fillna(0) - \
        shorts.div(shorts.sum(axis=1).replace(0, np.nan), axis=0).fillna(0)
    w = w.where(n >= 8, 0)      # 코인이 8개 이상일 때만
    return hold(w, H)


def stat(net, name):
    out = dict(전략=name)
    for p, m in (("앞", net.index < SPLIT), ("뒤", net.index >= SPLIT)):
        d = net[m]
        eq = (1 + d).cumprod()
        out[f"{p}_연수익"] = round((eq.iloc[-1] ** (365 / len(d)) - 1) * 100, 1)
        out[f"{p}_샤프"] = round(d.mean() / d.std() * np.sqrt(365), 2) if d.std() > 0 else np.nan
        out[f"{p}_낙폭"] = round((eq / eq.cummax() - 1).min() * 100)
    return out


if __name__ == "__main__":
    O, H, L, C, perp, F = TC.setup()
    LB = [10, 15, 20, 30, 40, 55]
    turtle = pd.concat([TC.run(T.turtle(H[MAJ], L[MAJ], C[MAJ], O[MAJ], N, 0.01), O[MAJ], F[MAJ], perp[MAJ], 10)[0]
                        for N in LB], axis=1).mean(axis=1)
    rows, nets = [stat(turtle, "(기준) 메이저4 터틀 위험1%")], {}
    for cols_name, cols in (("메이저4", MAJ), ("전체", list(C.columns))):
        for k in (2.0, 2.5):
            for Hd in (1, 3, 5):
                for ol in (False, True):
                    W = ts_reversal(C, perp, cols, k, Hd, ol)
                    net, _ = TC.run(W.reindex(columns=C.columns, fill_value=0), O, F, perp, 3)
                    nm = f"TS {cols_name} k={k} {Hd}일 {'롱만' if ol else '롱숏'}"
                    nets[nm] = net
                    rows.append(stat(net, nm))
    for Lb in (1, 3, 7):
        for Hd in (1, 3, 7):
            W = xs_reversal(C, perp, Lb, Hd)
            net, _ = TC.run(W, O, F, perp, 3)
            nm = f"XS 전체 최근{Lb}일 {Hd}일보유"
            nets[nm] = net
            rows.append(stat(net, nm))
    res = pd.DataFrame(rows)
    pd.set_option("display.width", 250)
    print(res.to_string(index=False))
    both = res[(res["앞_샤프"] > 0) & (res["뒤_샤프"] > 0)]
    print(f"\n앞·뒤 모두 플러스: {len(both)} / {len(res) - 1}")
    # 터틀과의 상관 및 조합 (앞·뒤 모두 플러스인 것만)
    print("\n[터틀과 상관관계 / 50:50 조합(변동성 맞춤)]")
    for nm in both["전략"]:
        if nm.startswith("(기준)"):
            continue
        a, b = turtle, nets[nm].reindex(turtle.index).fillna(0)
        corr = a.corr(b)
        scale = a.std() / b.std() if b.std() > 0 else 0
        combo = 0.5 * a + 0.5 * b * scale
        s = stat(combo, f"터틀+{nm}")
        print(f"{nm}: 상관 {corr:+.2f} | 조합 앞 샤프 {s['앞_샤프']} 뒤 샤프 {s['뒤_샤프']} | 조합 연수익 앞 {s['앞_연수익']}% 뒤 {s['뒤_연수익']}%")
    res.to_csv(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "reports", "meanrev.csv"), index=False)
