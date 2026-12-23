"""텔레그램 'Degen's liquidations' 채널 페이지(HTML) -> 청산 표 (CSV).

글 형식 예:  🟢 ETH 1,707 / Binance Short liquidated $49K
- 🟢 = 숏 청산, 🔴 = 롱 청산 (본문 'Long/Short liquidated'로 판별)
"""
import glob
import html
import os
import re
import sys

import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA  # noqa: E402

PAGES = os.path.join(DATA, "raw", "telegram", "pages")
MSG_RE = re.compile(r'data-post="degensliquidations/(\d+)".*?tgme_widget_message_text[^>]*>(.*?)</div>.*?<time datetime="([^"]+)"', re.S)
BODY_RE = re.compile(r"(?P<sym>[A-Za-z0-9.\-][A-Za-z0-9.\- ]*?)\s+(?P<px>[\d,\.]+)\s+(?P<ex>[A-Za-z]+)\s+(?P<side>Long|Short)\s+liquidated\s+\$(?P<amt>[\d\.]+)(?P<unit>[KMB]?)")
UNIT = {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}


def parse():
    rows, bad = [], 0
    for f in glob.glob(os.path.join(PAGES, "*.html")):
        h = open(f, encoding="utf-8").read()
        for pid, body, ts in MSG_RE.findall(h):
            text = html.unescape(re.sub(r"<[^>]+>", " ", body))
            text = re.sub(r"\s+", " ", text)
            m = BODY_RE.search(text)
            if not m:
                bad += 1
                continue
            rows.append(dict(id=int(pid), ts=ts, symbol=m["sym"], price=float(m["px"].replace(",", "")),
                             exchange=m["ex"], liq=m["side"].lower(),
                             usd=float(m["amt"]) * UNIT[m["unit"]]))
    df = pd.DataFrame(rows).drop_duplicates("id").sort_values("id")
    df["ts"] = pd.to_datetime(df["ts"], utc=True)
    df.to_csv(os.path.join(DATA, "telegram_liqs.csv"), index=False)
    return df, bad


if __name__ == "__main__":
    df, bad = parse()
    print(f"파싱 {len(df):,}건 (형식 안 맞음 {bad}건), {df.ts.min()} ~ {df.ts.max()}")
    print(df.groupby(["exchange", "liq"]).usd.agg(["count", "sum"]).round(0))
    print(df.groupby("symbol").usd.agg(["count", "sum"]).sort_values("sum", ascending=False).head(12).round(0))
