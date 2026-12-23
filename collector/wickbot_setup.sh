#!/usr/bin/env bash
# 꼬리 잡기 실시간 가상 매매 설치 (오라클 클라우드 셸에서):  bash wickbot_setup.sh
# 수집 서버(liq-collector)에 설치, 24시간 실행 + 매일 한국시간 09:15 텔레그램 요약 (기존 가상매매 봇 텔레그램 설정 재사용)
set -euo pipefail
NAME=liq-collector
KEY=~/.ssh/liq
[ -f "$KEY" ] || { echo "접속 키(~/.ssh/liq)가 없어요."; exit 1; }
echo "[1/3] 서버 찾기"
T="${OCI_TENANCY:-$(grep -m1 '^tenancy' ~/.oci/config 2>/dev/null | cut -d= -f2 | tr -d ' ')}"
INST=$(oci compute instance list --compartment-id "$T" --display-name "$NAME" --lifecycle-state RUNNING --query 'data[0].id' --raw-output)
IP=$(oci compute instance list-vnics --instance-id "$INST" --query 'data[0]."public-ip"' --raw-output)
echo "  서버 IP: $IP"
SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o BatchMode=yes ubuntu@$IP"
echo "[2/3] 프로그램 설치"
F=$(mktemp)
cat > "$F" <<'WICKCODE_EOF'
#!/usr/bin/env python3
"""꼬리 잡기 실시간 가상 매매 (실제 주문 없음).

청산(바이낸스+바이비트) 10초 합계가 기준을 넘으면 -> 1초 뒤 가격 기준 0.3%/0.5% 떨어진 곳에 가상 지정가
  롱청산 몰림 -> 아래에 매수 / 숏청산 몰림 -> 위에 매도 (5분 유효)
체결·청산 판정은 바이낸스 선물 실제 체결(aggTrade) 하나하나로:
  일반 체결 = 가격이 지정가를 뚫음 / 엄격 체결 = 0.05% 더 뚫음
청산 조합 12개(익절 +0.3/+0.5/+1%/감지가 복귀 x 손절 0.5/1/2%), 최대 1시간 보유
비용: 지정가 0.02%, 시장가(손절·시간) 0.07%
기록: data/wick/trades.csv  /  매일 UTC 00:15 텔레그램 요약
"""
import argparse
import asyncio
import collections
import csv
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import websockets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "wick")
SYMS = ["ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "BNBUSDT", "BTCUSDT"]
WINDOW_MS = 10_000
THRESHOLDS = [100_000, 250_000]
OFFSETS = [0.003, 0.005]
VALID_MS = 300_000
COOLDOWN_MS = 600_000
STRICT = 0.0005
HOLD_MS = 3_600_000
MAKER, TAKER = 0.0002, 0.0007
SLS = [0.005, 0.01, 0.02]
FIELDS = ["detect_ms", "sym", "dir", "T", "X", "strict", "fill_ms", "fill_px", "tp", "sl", "exit_ms", "exit_px", "reason", "ret"]

liq = {(s, side): collections.deque() for s in SYMS for side in ("long", "short")}
liq_sum = collections.defaultdict(float)
last_px = {}
cooldown = {}
orders = []        # 대기 지정가
positions = []     # 체결된 가상 포지션
stats = {"liq": 0, "trades": 0, "signals": 0}


def write_trade(row):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "trades.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


def on_liq(sym, side, usd, ts_ms):
    if sym not in SYMS:
        return
    stats["liq"] += 1
    dq = liq[(sym, side)]
    dq.append((ts_ms, usd))
    liq_sum[(sym, side)] += usd
    while dq and dq[0][0] < ts_ms - WINDOW_MS:
        liq_sum[(sym, side)] -= dq.popleft()[1]
    for T in THRESHOLDS:
        key = (sym, side, T)
        if liq_sum[(sym, side)] >= T and ts_ms - cooldown.get(key, -10**15) >= COOLDOWN_MS:
            cooldown[key] = ts_ms
            stats["signals"] += 1
            asyncio.get_running_loop().call_later(1.0, place_orders, sym, side, T, ts_ms)


def place_orders(sym, side, T, detect_ms):
    p0 = last_px.get(sym)
    if not p0:
        return
    d = 1 if side == "long" else -1       # 롱청산 -> 매수(+1), 숏청산 -> 매도(-1)
    now = int(time.time() * 1000)
    for X in OFFSETS:
        lim = p0 * (1 - d * X)
        for strict in (False, True):
            orders.append(dict(sym=sym, d=d, T=T, X=X, strict=strict, lim=lim, p0=p0, detect_ms=detect_ms, expire=now + VALID_MS))


def on_trade(sym, p, ts_ms):
    last_px[sym] = p
    # 1) 포지션 청산 판정 (체결 직후 같은 체결에선 익절 판정 안 함)
    for pos in positions[:]:
        if pos["sym"] != sym:
            continue
        d, lim = pos["d"], pos["lim"]
        move = d * (p / lim - 1)
        done = []
        for v in pos["open"]:
            tp, sl = v
            reason = None
            if -move >= sl:
                ret, reason = -sl - MAKER - TAKER, "손절"
            elif move >= tp and ts_ms > pos["fill_ms"]:
                ret, reason = tp - 2 * MAKER, "익절"
            elif ts_ms - pos["fill_ms"] >= HOLD_MS:
                ret, reason = move - MAKER - TAKER, "시간"
            if reason:
                done.append(v)
                write_trade(dict(detect_ms=pos["detect_ms"], sym=sym, dir="롱청산→매수" if d > 0 else "숏청산→매도", T=pos["T"],
                                 X=pos["X"], strict=pos["strict"], fill_ms=pos["fill_ms"], fill_px=round(lim, 6), tp=round(tp, 5),
                                 sl=sl, exit_ms=ts_ms, exit_px=p, reason=reason, ret=round(ret, 6)))
                stats["trades"] += 1
        for v in done:
            pos["open"].remove(v)
        if not pos["open"]:
            positions.remove(pos)
    # 2) 대기 지정가 체결/만료
    for o in orders[:]:
        if o["sym"] != sym:
            continue
        if ts_ms > o["expire"]:
            orders.remove(o)
            continue
        edge = o["lim"] * (1 - o["d"] * (STRICT if o["strict"] else 0))
        filled = p < edge if o["d"] > 0 else p > edge
        if filled:
            orders.remove(o)
            back = o["X"] / (1 - o["d"] * o["X"])
            variants = [(tp, sl) for tp in (0.003, 0.005, 0.01, back) for sl in SLS]
            positions.append(dict(o, fill_ms=ts_ms, open=variants))


async def binance_liq():
    url = "wss://fstream.binance.com/market/ws/!forceOrder@arr"
    while True:
        try:
            async with websockets.connect(url, ping_interval=60, max_size=2**20) as ws:
                async for m in ws:
                    o = json.loads(m).get("o", {})
                    if o:
                        px, q = float(o.get("ap") or o["p"]), float(o.get("z") or o["q"])
                        on_liq(o["s"], "long" if o["S"] == "SELL" else "short", px * q, int(o["T"]))
        except Exception as e:  # noqa: BLE001
            print("[binance liq] 재접속:", repr(e)[:120], flush=True)
            await asyncio.sleep(5)


async def bybit_liq():
    url = "wss://stream.bybit.com/v5/public/linear"
    while True:
        try:
            async with websockets.connect(url, ping_interval=None, max_size=2**20) as ws:
                await ws.send(json.dumps({"op": "subscribe", "args": [f"allLiquidation.{s}" for s in SYMS]}))

                async def ping():
                    while True:
                        await asyncio.sleep(20)
                        await ws.send(json.dumps({"op": "ping"}))
                pt = asyncio.create_task(ping())
                try:
                    async for m in ws:
                        x = json.loads(m)
                        if str(x.get("topic", "")).startswith("allLiquidation"):
                            for dd in x.get("data", []):
                                on_liq(dd["s"], "long" if dd["S"] == "Buy" else "short", float(dd["p"]) * float(dd["v"]), int(dd["T"]))
                finally:
                    pt.cancel()
        except Exception as e:  # noqa: BLE001
            print("[bybit liq] 재접속:", repr(e)[:120], flush=True)
            await asyncio.sleep(5)


async def binance_trades():
    streams = "/".join(f"{s.lower()}@aggTrade" for s in SYMS)
    url = f"wss://fstream.binance.com/market/stream?streams={streams}"
    while True:
        try:
            async with websockets.connect(url, ping_interval=60, max_size=2**22) as ws:
                async for m in ws:
                    x = json.loads(m).get("data", {})
                    if x.get("e") == "aggTrade":
                        on_trade(x["s"], float(x["p"]), int(x["T"]))
        except Exception as e:  # noqa: BLE001
            print("[binance trades] 재접속:", repr(e)[:120], flush=True)
            await asyncio.sleep(5)


def summary(since_ms=None):
    path = os.path.join(OUT, "trades.csv")
    if not os.path.exists(path):
        return "아직 기록된 가상 거래가 없어요."
    rows = list(csv.DictReader(open(path)))
    if since_ms:
        rows = [r for r in rows if int(r["exit_ms"]) >= since_ms]
    groups = collections.defaultdict(list)
    fills = collections.defaultdict(set)
    for r in rows:
        k = (r["sym"].replace("USDT", ""), r["dir"], int(float(r["T"])) // 1000, float(r["X"]) * 100, r["strict"] == "True")
        groups[k].append(float(r["ret"]))
        fills[k].add(r["fill_ms"])
    lines = []
    for k in sorted(groups):
        rs = groups[k]
        avg = sum(rs) / len(rs) * 100
        win = sum(1 for x in rs if x > 0) / len(rs) * 100
        lines.append(f"{k[0]} {k[1]} ${k[2]}K {k[3]:.1f}%{' 엄격' if k[4] else ''}: 체결 {len(fills[k])}번, 평균 {avg:+.3f}%, 승률 {win:.0f}%")
    return "\n".join(lines) if lines else "해당 기간 가상 거래 없음"


def send_telegram(text):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        print(text, flush=True)
        return
    data = urllib.parse.urlencode(dict(chat_id=chat, text=text[:4000])).encode()
    try:
        urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data), timeout=30)
    except Exception as e:  # noqa: BLE001
        print("텔레그램 전송 실패:", repr(e)[:120], flush=True)


async def daily_report():
    sent_day = None
    while True:
        now = datetime.now(timezone.utc)
        if now.hour == 0 and now.minute >= 15 and sent_day != now.date():
            sent_day = now.date()
            day_ms = int(time.time() * 1000) - 86_400_000
            send_telegram("🪝 꼬리 잡기 가상 매매 (최근 24시간, 익절·손절 12조합 평균)\n" + summary(day_ms) +
                          "\n\n[시작 이후 누적]\n" + summary())
        await asyncio.sleep(30)


async def status():
    while True:
        await asyncio.sleep(300)
        print(f"[{datetime.now(timezone.utc):%m-%d %H:%M}Z] 청산 {stats['liq']} / 신호 {stats['signals']} / 대기주문 {len(orders)} / "
              f"보유 {len(positions)} / 종료기록 {stats['trades']}", flush=True)


async def main(seconds):
    tasks = [asyncio.create_task(f()) for f in (binance_liq, bybit_liq, binance_trades, daily_report, status)]
    if seconds:
        await asyncio.sleep(seconds)
        print(f"테스트 종료: 청산 {stats['liq']} / 신호 {stats['signals']} / 대기주문 {len(orders)} / 보유 {len(positions)} / "
              f"종료기록 {stats['trades']} / 가격 수신 {sorted(last_px)}", flush=True)
        for t in tasks:
            t.cancel()
    else:
        await asyncio.gather(*tasks)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=0)
    ap.add_argument("--test-threshold", type=float, default=0, help="테스트용: 기준 금액을 낮춰서 동작 확인")
    ap.add_argument("--summary", action="store_true", help="지금까지 기록 요약 출력")
    a = ap.parse_args()
    if a.summary:
        print(summary())
    else:
        if a.test_threshold:
            THRESHOLDS[:] = [a.test_threshold]
            VALID_MS, HOLD_MS = 60_000, 60_000
        asyncio.run(main(a.seconds))
WICKCODE_EOF
$SSH 'sudo tee /opt/liqcollector/collector/wick_paper.py >/dev/null' < "$F"
$SSH 'sudo bash -s' <<'REMOTE_EOF'
set -e
ENVF=/opt/paperbot/.env
[ -f "$ENVF" ] || { echo "  (텔레그램 설정 없음: 요약은 로그로만 남아요)"; ENVF=; }
cat > /etc/systemd/system/wickpaper.service <<UNIT
[Unit]
Description=Wick-catching paper trading (liquidation cascades)
After=network-online.target
Wants=network-online.target
[Service]
WorkingDirectory=/opt/liqcollector
${ENVF:+EnvironmentFile=$ENVF}
Environment=PYTHONUNBUFFERED=1
ExecStart=/opt/liqcollector/venv/bin/python /opt/liqcollector/collector/wick_paper.py
Restart=always
RestartSec=10
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now wickpaper >/dev/null
systemctl restart wickpaper
REMOTE_EOF
echo "[3/3] 동작 확인 (20초 대기)"
sleep 20
$SSH 'sudo systemctl is-active wickpaper; sudo journalctl -u wickpaper -n 5 --no-pager'
echo
echo "완료! 매일 한국시간 09:15쯤 텔레그램으로 꼬리 잡기 가상 매매 요약이 와요."
echo "지금까지 기록 보기:  $SSH '/opt/liqcollector/venv/bin/python /opt/liqcollector/collector/wick_paper.py --summary'"
