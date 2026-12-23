"""'승률 높은 전략'들의 누적 손익 비교 차트."""
import io
import contextlib
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
from matplotlib import font_manager  # noqa: E402
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402

sys.path.insert(0, __file__.rsplit("/", 1)[0])
with contextlib.redirect_stdout(io.StringIO()):
    import claims_check as cc  # noqa: E402
from backtest import PathSet  # noqa: E402
from common import REPORTS  # noqa: E402

for f in font_manager.findSystemFonts():
    if "NanumGothic.ttf" in f:
        font_manager.fontManager.addfont(f)
        plt.rcParams["font.family"] = "NanumGothic"
plt.rcParams["axes.unicode_minus"] = False

SURFACE, INK, INK2, GRID = "#fcfcfb", "#0b0b0b", "#5f5e58", "#e6e5e0"
C1, C2, C3 = "#2a78d6", "#eb6834", "#1baf7a"

ts = cc.entry_ts
# A) +0.5% 익절 / 손절 없음 / 24시간 뒤 정리
a = cc.martingale(cc.E, ts, step=0.02, max_adds=0)
# B) 물타기 1% 간격 최대 4회 + 본전 탈출 (보수적 체결)
b = cc.martingale(cc.E, ts, step=0.01, max_adds=4, tp=0.005, conservative=True)
# C) 청산 따라 숏, 시장가, 15분 보유
ps = PathSet(cc.E, ts, np.full(len(ts), -1))
c = ps.run(None, None, 15)

series = [
    ("익절 +0.5%, 손절 없음", a["pnl"].to_numpy(), C1, (a.pnl > 0).mean()),
    ("물타기 + 본전 탈출", b["pnl"].to_numpy(), C2, (b.pnl > 0).mean()),
    ("청산 따라 숏 15분", c["ret"].to_numpy(), C3, (c.ret > 0).mean()),
]

fig, ax = plt.subplots(figsize=(10, 5.2), dpi=200)
fig.patch.set_facecolor(SURFACE)
ax.set_facecolor(SURFACE)
x = ts.dt.tz_localize(None).to_numpy()
for name, r, col, win in series:
    eq = (np.cumprod(1 + np.maximum(r, -1)) - 1) * 100  # 복리(실제 계좌처럼)
    ax.plot(x, eq, color=col, lw=2, label=f"{name} (승률 {win*100:.0f}%)")
    ax.annotate(f"{name}\n승률 {win*100:.0f}% → 계좌 {eq[-1]:+.0f}%", xy=(x[-1], eq[-1]),
                xytext=(8, 0), textcoords="offset points", va="center", fontsize=8.5, color=INK)
ax.axhline(0, color=INK2, lw=0.8)
oos = np.datetime64("2025-01-01")
ax.axvline(oos, color=INK2, lw=0.8, ls=(0, (3, 3)))
ax.text(oos, ax.get_ylim()[1], "  검증 구간(2025~) →", va="top", fontsize=8.5, color=INK2)
ax.set_title("승률이 높다고 돈을 버는 게 아니다 — BTC 롱 줄청산 직후 ETH 숏 (2022.01~2026.10, 수수료 포함)",
             loc="left", fontsize=11, color=INK, pad=12)
ax.set_ylabel("계좌 손익 (복리, 레버리지 1배 기준 %)", color=INK2, fontsize=9)
ax.grid(axis="y", color=GRID, lw=0.6)
for s in ["top", "right"]:
    ax.spines[s].set_visible(False)
for s in ["left", "bottom"]:
    ax.spines[s].set_color(GRID)
ax.tick_params(colors=INK2, labelsize=8.5)
ax.legend(loc="lower left", frameon=False, fontsize=8.5, labelcolor=INK)
ax.set_xlim(x[0], x[-1] + np.timedelta64(320, "D"))
ax.set_xticks([np.datetime64(f"{y}-01-01") for y in range(2022, 2027)], [str(y) for y in range(2022, 2027)])
fig.tight_layout()
out = f"{REPORTS}/high_winrate_trap.png"
fig.savefig(out, facecolor=SURFACE)
print(out)
for name, r, col, win in series:
    print(name, f"win={win:.3f}", f"total={r.sum()*100:+.1f}%", f"worst={r.min()*100:+.1f}%", len(r))
