#!/usr/bin/env bash
# 오라클 클라우드 셸 전용: 청산 수집 서버를 처음부터 끝까지 자동으로 만든다.
# 사용법: 클라우드 셸에 이 파일을 업로드한 뒤   bash oracle_setup.sh
# 하는 일: 접속 키 생성 -> 네트워크(VCN) 생성 -> 무료 서버(E2.1.Micro, Ubuntu) 생성 + 수집기 자동 설치 -> 동작 확인
set -euo pipefail
SHAPE=VM.Standard.E2.1.Micro
NAME=liq-collector

T="${OCI_TENANCY:-}"
if [ -z "$T" ]; then T=$(grep -m1 '^tenancy' ~/.oci/config 2>/dev/null | cut -d= -f2 | tr -d ' ' || true); fi
[ -n "$T" ] || { echo "테넌시 ID를 못 찾았어요. 이 화면을 캡처해서 보여주세요."; exit 1; }
empty() { [ -z "${1:-}" ] || [ "$1" = "null" ]; }

echo "[1/6] 접속 키 준비"
[ -f ~/.ssh/liq ] || ssh-keygen -t rsa -b 4096 -N "" -f ~/.ssh/liq -q  # 클라우드 셸은 FIPS 모드라 ed25519 불가

echo "[2/6] 가용 도메인 확인"
AD=$(oci iam availability-domain list --compartment-id "$T" --query 'data[0].name' --raw-output)

echo "[3/6] 네트워크 준비 (1~2분)"
VCN=$(oci network vcn list --compartment-id "$T" --display-name liq-vcn --query 'data[0].id' --raw-output 2>/dev/null || true)
if empty "$VCN"; then
  VCN=$(oci network vcn create --compartment-id "$T" --cidr-block 10.0.0.0/16 --display-name liq-vcn \
        --dns-label liqvcn --wait-for-state AVAILABLE --query data.id --raw-output 2>/dev/null)
  IGW=$(oci network internet-gateway create --compartment-id "$T" --vcn-id "$VCN" --is-enabled true \
        --display-name liq-igw --wait-for-state AVAILABLE --query data.id --raw-output 2>/dev/null)
  RT=$(oci network vcn get --vcn-id "$VCN" --query 'data."default-route-table-id"' --raw-output)
  oci network route-table update --rt-id "$RT" --force \
      --route-rules "[{\"destination\":\"0.0.0.0/0\",\"destinationType\":\"CIDR_BLOCK\",\"networkEntityId\":\"$IGW\"}]" >/dev/null
fi
SUB=$(oci network subnet list --compartment-id "$T" --vcn-id "$VCN" --display-name liq-subnet --query 'data[0].id' --raw-output 2>/dev/null || true)
if empty "$SUB"; then
  SUB=$(oci network subnet create --compartment-id "$T" --vcn-id "$VCN" --cidr-block 10.0.0.0/24 \
        --display-name liq-subnet --dns-label liqsub --wait-for-state AVAILABLE --query data.id --raw-output 2>/dev/null)
fi

echo "[4/6] 우분투 이미지 찾기"
IMG=""
for v in 24.04 22.04; do
  IMG=$(oci compute image list --compartment-id "$T" --operating-system "Canonical Ubuntu" --operating-system-version "$v" \
        --shape "$SHAPE" --sort-by TIMECREATED --sort-order DESC --all \
        --query 'data[?!contains("display-name", `Minimal`)] | [0].id' --raw-output 2>/dev/null || true)
  empty "$IMG" || break
done
empty "$IMG" && { echo "우분투 이미지를 못 찾았어요. 이 화면을 캡처해서 보여주세요."; exit 1; }

echo "[5/6] 무료 서버 만들기 + 수집기 설치 예약 (2~5분)"
USERDATA=$(mktemp)
cat > "$USERDATA" <<'INSTALL_SH_EOF'
#!/usr/bin/env bash
# 청산 수집기 설치 스크립트 (우분투 22.04/24.04 서버용)
# 사용법 1) AWS 라이트세일 인스턴스 생성 화면의 '시작 스크립트(launch script)' 칸에 이 파일 내용을 통째로 붙여넣기
# 사용법 2) 서버에 접속해서  sudo bash install_collector.sh
# - /opt/liqcollector 에 설치, 데이터는 /opt/liqcollector/data/live/<거래소>/<날짜>.csv
# - 서버가 재부팅되거나 프로그램이 죽어도 자동으로 다시 켜짐 (systemd)
set -euo pipefail
APP=/opt/liqcollector

echo "[1/4] 파이썬 설치 확인"
if command -v apt-get >/dev/null 2>&1; then
  # 서버 첫 부팅 때 자동 업데이트와 겹치면 잠금이 풀릴 때까지 최대 10분 기다림
  apt-get -o DPkg::Lock::Timeout=600 update -qq
  DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=600 install -y -qq python3 python3-venv >/dev/null
fi

echo "[2/4] 프로그램 파일 생성"
mkdir -p "$APP/collector" "$APP/data/live"
cat > "$APP/collector/liq_collector.py" <<'PYCODE_EOF'
"""실시간 청산 수집기 (바이낸스 + 바이비트 + 텔레그램 채널을 통한 하이퍼리퀴드).

저장: data/live/<거래소>/<YYYY-MM-DD>.csv  (UTC 기준 하루 한 파일)
컬럼: recv_ms, event_ms, exchange, symbol, liq (long=롱 청산 / short=숏 청산), price, qty, usd

실행:
    pip install websockets
    python collector/liq_collector.py                 # 계속 실행
    python collector/liq_collector.py --seconds 60    # 60초만 테스트

참고
- 바이낸스(!forceOrder@arr): 코인당 1초에 1건만 보내준다(그 1초 안의 마지막 청산). 실제보다 적게 잡힘.
- 바이비트(allLiquidation.<코인>): 모든 청산을 보내준다. 대신 코인을 하나씩 구독해야 함.
- 하이퍼리퀴드: 공개 API에 청산 채널이 없어서, 텔레그램 'Degen's liquidations' 공개 채널을
  30초마다 읽어 저장한다 (1만 달러 이상만, 바쁠 때 일부 누락 가능). 바이낸스 건도 같이 저장됨.
  -> data/live/telegram-hyperliquid/, data/live/telegram-binance/
- 연결이 끊기면 자동으로 다시 붙는다.
"""
import argparse
import asyncio
import csv
import html as htmlmod
import json
import os
import re
import time
import urllib.request
from datetime import datetime, timezone

import websockets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "live")

BINANCE_URL = "wss://fstream.binance.com/market/ws/!forceOrder@arr"  # 2026년 기준 경로 (/ws/ 는 연결만 되고 데이터 없음)
BYBIT_URL = "wss://stream.bybit.com/v5/public/linear"
BYBIT_SYMBOLS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "UNIUSDT", "XRPUSDT", "DOGEUSDT", "BNBUSDT",
                 "SUIUSDT", "ADAUSDT", "LINKUSDT", "AVAXUSDT", "LTCUSDT", "HYPEUSDT"]

FIELDS = ["recv_ms", "event_ms", "exchange", "symbol", "liq", "price", "qty", "usd"]
_counts = {"binance": 0, "bybit": 0, "telegram": 0}

TG_URL = "https://t.me/s/degensliquidations"
TG_MSG_RE = re.compile(r'data-post="degensliquidations/(\d+)".*?tgme_widget_message_text[^>]*>(.*?)</div>.*?<time datetime="([^"]+)"', re.S)
TG_BODY_RE = re.compile(r"(?P<sym>[A-Za-z0-9.\-][A-Za-z0-9.\- ]*?)\s+(?P<px>[\d,\.]+)\s+(?P<ex>[A-Za-z]+)\s+"
                        r"(?P<side>Long|Short)\s+liquidated\s+\$(?P<amt>[\d\.]+)(?P<unit>[KMB]?)")
TG_UNIT = {"": 1, "K": 1e3, "M": 1e6, "B": 1e9}


def write_row(row):
    day = datetime.fromtimestamp(row["recv_ms"] / 1000, tz=timezone.utc).strftime("%Y-%m-%d")
    d = os.path.join(OUT, row["exchange"])
    os.makedirs(d, exist_ok=True)
    path = os.path.join(d, f"{day}.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)
    _counts[row["exchange"].split("-")[0]] += 1


async def binance():
    while True:
        try:
            async with websockets.connect(BINANCE_URL, ping_interval=60, max_size=2**20) as ws:
                print("[binance] 연결됨", flush=True)
                async for msg in ws:
                    o = json.loads(msg).get("o", {})
                    if not o:
                        continue
                    price = float(o.get("ap") or o["p"])
                    qty = float(o.get("z") or o["q"])
                    write_row(dict(
                        recv_ms=int(time.time() * 1000), event_ms=o["T"], exchange="binance", symbol=o["s"],
                        # 바이낸스 S = 강제 '주문' 방향. SELL = 롱 포지션이 청산됨
                        liq="long" if o["S"] == "SELL" else "short",
                        price=price, qty=qty, usd=round(price * qty, 2)))
        except Exception as e:  # noqa: BLE001
            print(f"[binance] 끊김: {e!r} -> 5초 뒤 재접속", flush=True)
            await asyncio.sleep(5)


async def bybit():
    while True:
        try:
            async with websockets.connect(BYBIT_URL, ping_interval=None, max_size=2**20) as ws:
                for i in range(0, len(BYBIT_SYMBOLS), 10):
                    args = [f"allLiquidation.{s}" for s in BYBIT_SYMBOLS[i:i + 10]]
                    await ws.send(json.dumps({"op": "subscribe", "args": args}))
                print("[bybit] 연결됨", flush=True)

                async def pinger():
                    while True:
                        await asyncio.sleep(20)
                        await ws.send(json.dumps({"op": "ping"}))
                ptask = asyncio.create_task(pinger())
                try:
                    async for msg in ws:
                        m = json.loads(msg)
                        if not str(m.get("topic", "")).startswith("allLiquidation"):
                            if m.get("op") == "subscribe" and not m.get("success", True):
                                print("[bybit] 구독 실패:", m, flush=True)
                            continue
                        for d in m.get("data", []):
                            price, qty = float(d["p"]), float(d["v"])
                            write_row(dict(
                                recv_ms=int(time.time() * 1000), event_ms=d["T"], exchange="bybit", symbol=d["s"],
                                # 바이비트 S = '포지션' 방향. Buy = 롱 포지션이 청산됨 (바이낸스와 반대 표기)
                                liq="long" if d["S"] == "Buy" else "short",
                                price=price, qty=qty, usd=round(price * qty, 2)))
                finally:
                    ptask.cancel()
        except Exception as e:  # noqa: BLE001
            print(f"[bybit] 끊김: {e!r} -> 5초 뒤 재접속", flush=True)
            await asyncio.sleep(5)


def _tg_fetch(before=None):
    url = TG_URL + (f"?before={before}" if before else "")
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
    h = urllib.request.urlopen(req, timeout=20).read().decode("utf-8", "replace")
    posts = []
    for pid, body, ts in TG_MSG_RE.findall(h):
        text = re.sub(r"\s+", " ", htmlmod.unescape(re.sub(r"<[^>]+>", " ", body)))
        m = TG_BODY_RE.search(text)
        if m:
            posts.append((int(pid), ts, m))
    return posts


async def telegram():
    """텔레그램 공개 채널을 30초마다 읽어 새 글만 저장. 놓친 구간이 있으면 이전 페이지까지 거슬러 올라감."""
    state_path = os.path.join(OUT, "telegram_state.json")
    last_id = 0
    if os.path.exists(state_path):
        last_id = json.load(open(state_path)).get("last_id", 0)
    print(f"[telegram] 시작 (마지막 글 번호 {last_id})", flush=True)
    while True:
        try:
            posts = await asyncio.to_thread(_tg_fetch)
            if posts:
                got = {p[0]: p for p in posts}
                lo = min(got)
                pages = 0
                while last_id and lo > last_id + 1 and pages < 15:  # 30초 사이 20개 넘게 올라오면 이전 페이지도
                    older = await asyncio.to_thread(_tg_fetch, lo)
                    if not older:
                        break
                    got.update({p[0]: p for p in older})
                    lo = min(got)
                    pages += 1
                now = int(time.time() * 1000)
                for pid in sorted(k for k in got if k > last_id):
                    _, ts, m = got[pid]
                    px = float(m["px"].replace(",", ""))
                    usd = float(m["amt"]) * TG_UNIT[m["unit"]]
                    write_row(dict(
                        recv_ms=now, event_ms=int(datetime.fromisoformat(ts).timestamp() * 1000),
                        exchange=f"telegram-{m['ex'].lower()}", symbol=m["sym"],
                        liq=m["side"].lower(), price=px, qty=round(usd / px, 6) if px else 0, usd=usd))
                last_id = max(last_id, max(got))
                os.makedirs(OUT, exist_ok=True)
                json.dump({"last_id": last_id}, open(state_path, "w"))
        except Exception as e:  # noqa: BLE001
            print(f"[telegram] 읽기 실패: {e!r} -> 다음 회차에 재시도", flush=True)
        await asyncio.sleep(30)


async def status():
    while True:
        await asyncio.sleep(60)
        print(f"[{datetime.now(timezone.utc):%H:%M:%S}Z] 누적 수집: 바이낸스 {_counts['binance']}건, "
              f"바이비트 {_counts['bybit']}건, 텔레그램 {_counts['telegram']}건", flush=True)


async def main(seconds):
    tasks = [asyncio.create_task(binance()), asyncio.create_task(bybit()),
             asyncio.create_task(telegram()), asyncio.create_task(status())]
    if seconds:
        await asyncio.sleep(seconds)
        for t in tasks:
            t.cancel()
        print(f"테스트 종료: 바이낸스 {_counts['binance']}건, 바이비트 {_counts['bybit']}건, "
              f"텔레그램 {_counts['telegram']}건", flush=True)
    else:
        await asyncio.gather(*tasks)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=0, help="테스트용: N초 뒤 종료 (0=계속)")
    asyncio.run(main(ap.parse_args().seconds))
PYCODE_EOF

echo "[3/4] 라이브러리 설치"
python3 -m venv "$APP/venv"
"$APP/venv/bin/pip" install -q --upgrade pip
"$APP/venv/bin/pip" install -q websockets

echo "[4/4] 자동 실행 등록"
if [ -d /run/systemd/system ]; then
  cat > /etc/systemd/system/liqcollector.service <<UNIT
[Unit]
Description=Liquidation collector (Binance, Bybit, Telegram/Hyperliquid)
After=network-online.target
Wants=network-online.target

[Service]
ExecStart=$APP/venv/bin/python $APP/collector/liq_collector.py
WorkingDirectory=$APP
Restart=always
RestartSec=10
Environment=PYTHONUNBUFFERED=1

[Install]
WantedBy=multi-user.target
UNIT
  systemctl daemon-reload
  systemctl enable --now liqcollector
  sleep 15
  systemctl --no-pager --lines=5 status liqcollector || true
  echo
  echo "설치 완료. 확인 명령:"
  echo "  실행 상태:   sudo systemctl status liqcollector"
  echo "  실시간 로그: sudo journalctl -u liqcollector -f"
  echo "  저장 파일:   ls -lh $APP/data/live/*/"
else
  echo "systemd가 없는 환경이라 자동 실행 등록은 건너뜀. 직접 실행: $APP/venv/bin/python $APP/collector/liq_collector.py"
fi
INSTALL_SH_EOF
INST=$(oci compute instance list --compartment-id "$T" --display-name "$NAME" --lifecycle-state RUNNING \
       --query 'data[0].id' --raw-output 2>/dev/null || true)
if empty "$INST"; then
  if ! INST=$(oci compute instance launch --compartment-id "$T" --availability-domain "$AD" --shape "$SHAPE" \
        --subnet-id "$SUB" --image-id "$IMG" --assign-public-ip true --display-name "$NAME" \
        --ssh-authorized-keys-file ~/.ssh/liq.pub --user-data-file "$USERDATA" \
        --wait-for-state RUNNING --query data.id --raw-output 2>/tmp/liq_launch_err); then
    cat /tmp/liq_launch_err
    if grep -qi "capacity" /tmp/liq_launch_err; then
      echo; echo "지금 도쿄에 무료 서버 자리가 없대요(Out of capacity). 몇 시간 뒤 같은 명령을 다시 실행하면 돼요."
    else
      echo; echo "서버 만들기 실패. 이 화면을 캡처해서 보여주세요."
    fi
    exit 1
  fi
else
  echo "  이미 만들어진 서버가 있어서 그걸 씀"
fi
IP=$(oci compute instance list-vnics --instance-id "$INST" --query 'data[0]."public-ip"' --raw-output)
echo "  서버 IP: $IP"

echo "[6/6] 수집기 동작 확인 (설치 끝날 때까지 최대 15분 기다림)"
for i in $(seq 1 30); do
  st=$(ssh -i ~/.ssh/liq -o StrictHostKeyChecking=accept-new -o ConnectTimeout=5 -o BatchMode=yes ubuntu@"$IP" \
       'systemctl is-active liqcollector 2>/dev/null' 2>/dev/null || true)
  if [ "$st" = "active" ]; then
    sleep 60
    ssh -i ~/.ssh/liq -o BatchMode=yes ubuntu@"$IP" 'ls -lh /opt/liqcollector/data/live/*/ 2>/dev/null; sudo journalctl -u liqcollector -n 5 --no-pager'
    echo; echo "성공! 수집기가 서버에서 24시간 돌고 있어요. 이제 브라우저를 닫아도 계속 수집돼요."
    echo "나중에 확인할 때:  ssh -i ~/.ssh/liq ubuntu@$IP 'ls -lh /opt/liqcollector/data/live/*/'"
    exit 0
  fi
  echo "  설치 중... ($i/30)"; sleep 30
done
echo "15분이 지나도 확인이 안 됐어요. 이 화면을 캡처해서 보여주세요. (서버 IP: $IP)"
exit 1
