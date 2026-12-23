"""텔레그램 청산 채널(11/18~11/22) 분석.

1) 채널이 청산을 빠짐없이 올리는지 (분당 글 수 상한)
2) BTC 줄청산(5분 합계) 직후 BTC/ETH 가격: 따라가기 vs 반대로 (수수료 0.14% 차감)
3) 가격 + 청산 차트
"""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS, load_1m  # noqa: E402

COST = 0.0014
END = pd.Timestamp("2026-11-23", tz="UTC")  # 가격 데이터가 있는 마지막 시점


def main():
    df = pd.read_csv(os.path.join(DATA, "telegram_liqs.csv"), parse_dates=["ts"])
    print(f"전체 {len(df):,}건 | {df.ts.min():%m-%d %H:%M} ~ {df.ts.max():%m-%d %H:%M} UTC")
    print("가장 작은 청산 금액(봇 기준선 추정): $", int(df.usd.min()))
    per_min = df.groupby(df.ts.dt.floor("1min")).size()
    print(f"분당 글 수: 평균 {per_min.mean():.1f}, 99% {per_min.quantile(.99):.0f}, 최대 {per_min.max()} "
          f"| 분당 18개 이상인 분: {(per_min >= 18).sum()}분")
    print(df.groupby(["exchange", "liq"]).usd.agg(["count", "sum"]).round(0).to_string())

    df = df[df.ts < END]
    btc = df[df.symbol == "BTC"]
    k = {s: load_1m(f"{s}USDT") for s in ["BTC", "ETH"]}
    grid = pd.date_range(df.ts.min().floor("1min"), END - pd.Timedelta(minutes=1), freq="1min", tz="UTC")
    m = btc.pivot_table(index=btc.ts.dt.floor("1min"), columns="liq", values="usd", aggfunc="sum").reindex(grid, fill_value=0).fillna(0)
    for c in ["long", "short"]:
        if c not in m:
            m[c] = 0.0
    m5 = m.rolling(5).sum()

    print("\n=== BTC 줄청산(직전 5분 합계) 직후 - 따라가기: 롱청산→숏, 숏청산→롱 ===")
    rows = []
    for side in ["long", "short"]:
        for thr in [200_000, 500_000, 1_000_000]:
            last = None
            for t in m5.index[(m5[side] >= thr).values]:
                if last is not None and t - last < pd.Timedelta(minutes=30):
                    continue
                last = t
                e = t + pd.Timedelta(minutes=1)
                for coin in ["BTC", "ETH"]:
                    kk = k[coin]
                    if e not in kk.index:
                        continue
                    i = kk.index.get_loc(e)
                    p0 = kk["open"].iat[i]
                    r = {h: kk["close"].iat[min(i + h - 1, len(kk) - 1)] / p0 - 1 for h in [5, 15, 60]}
                    rows.append(dict(side=side, thr=thr, coin=coin, ts=t, **{f"r{h}": v for h, v in r.items()}))
    ev = pd.DataFrame(rows)
    for (side, thr, coin), g in ev.groupby(["side", "thr", "coin"]):
        sign = -1 if side == "long" else 1
        parts = []
        for h in [5, 15, 60]:
            fol = sign * g[f"r{h}"] - COST
            fad = -sign * g[f"r{h}"] - COST
            parts.append(f"{h}분 따라 {(fol>0).mean()*100:3.0f}% {fol.mean()*100:+.2f} / 반대 {(fad>0).mean()*100:3.0f}% {fad.mean()*100:+.2f}")
        nm = "롱청산" if side == "long" else "숏청산"
        print(f"BTC {nm} ≥${thr/1e6:.1f}M → {coin} 매매 n={len(g):2d} | " + " | ".join(parts))
    ev.to_csv(os.path.join(REPORTS, "telegram_events.csv"), index=False)

    # ---------- 차트 ----------
    for f in font_manager.findSystemFonts():
        if "NanumGothic.ttf" in f:
            font_manager.fontManager.addfont(f)
            plt.rcParams["font.family"] = "NanumGothic"
    plt.rcParams["axes.unicode_minus"] = False
    SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#5f5e58", "#e6e5e0"
    C_LONG, C_SHORT = "#eb6834", "#2a78d6"
    px = k["BTC"]["close"].reindex(grid)
    b15 = m.resample("15min").sum() / 1e6
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(11, 6.2), dpi=200, sharex=True,
                                 gridspec_kw={"height_ratios": [2, 1.2]})
    fig.patch.set_facecolor(SURFACE)
    a1.plot(px.index, px.values, color=INK, lw=1.2)
    a1.set_title("BTC 가격과 텔레그램 채널 BTC 청산 (2026-11-18 ~ 11-22, UTC)", loc="left", fontsize=11, color=INK)
    a1.set_ylabel("BTC 가격 ($)", color=INK2, fontsize=9)
    w = pd.Timedelta(minutes=13)
    a2.bar(b15.index, b15["long"], width=w, color=C_LONG, label="롱 청산")
    a2.bar(b15.index, -b15["short"], width=w, color=C_SHORT, label="숏 청산")
    a2.axhline(0, color=INK2, lw=0.6)
    a2.set_ylabel("15분 청산액 (백만$)\n위=롱 / 아래=숏", color=INK2, fontsize=9)
    a2.legend(loc="lower left", frameon=False, fontsize=8.5)
    for a in (a1, a2):
        a.set_facecolor(SURFACE)
        a.grid(axis="y", color=GRID, lw=0.6)
        for s in ["top", "right"]:
            a.spines[s].set_visible(False)
        for s in ["left", "bottom"]:
            a.spines[s].set_color(GRID)
        a.tick_params(colors=INK2, labelsize=8.5)
    a2.yaxis.set_major_formatter(matplotlib.ticker.FuncFormatter(lambda v, _: f"{abs(v):.1f}"))
    fig.tight_layout()
    out = os.path.join(REPORTS, "telegram_btc_liq.png")
    fig.savefig(out, facecolor=SURFACE)
    print("\n차트:", out)


if __name__ == "__main__":
    main()
