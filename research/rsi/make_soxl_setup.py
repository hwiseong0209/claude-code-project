"""soxl_signal.py + soxl_seed.json → 오라클 클라우드 셸용 설치 파일"""
import sys; src, out = sys.argv[1], sys.argv[2]; py, seed = open(f"{src}/soxl_signal.py").read(), open(f"{src}/soxl_seed.json").read()
T = r'''#!/usr/bin/env bash
# SOXL 240분봉 RSI 신호 봇 설치 v2 (오라클 클라우드 셸에서):  bash @@NAME@@
#  - v2: 2차 매수를 매도 전까지 열어둠 (음봉 + RSI와 가격이 1차보다 낮을 때 한 번)
#  - 1분마다 가격 확인 → 1차 매수 / 2차 매수 / 매도 / 손절 신호를 텔레그램으로 보냄 (주문은 직접)
#  - 이미 v1이 깔려 있으면 그 위에 덮어씀(기억하던 상태는 그대로 이어감). 나스닥 봇(v22) 파일은 건드리지 않음
#  - 끄기: bash @@NAME@@ off     다시 켜기: bash @@NAME@@ on
set -euo pipefail
trap 'echo; echo "❌ 실패 (줄 $LINENO): $BASH_COMMAND"; echo "   → 이 화면을 캡처해서 보내 주세요"' ERR
echo "=== SOXL 신호 봇 v2 ==="
NAME=liq-collector
KEY=~/.ssh/liq
[ -f "$KEY" ] || { echo "접속 키(~/.ssh/liq)가 없어요."; exit 1; }
echo "[1/3] 서버 찾기"
T="${OCI_TENANCY:-$(grep -m1 '^tenancy' ~/.oci/config 2>/dev/null | cut -d= -f2 | tr -d ' ')}"
INST=$(oci compute instance list --compartment-id "$T" --display-name "$NAME" --lifecycle-state RUNNING --query 'data[0].id' --raw-output)
IP=$(oci compute instance list-vnics --instance-id "$INST" --query 'data[0]."public-ip"' --raw-output)
SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o BatchMode=yes ubuntu@$IP"
case "${1:-}" in ""|on|off|soxl|soxl-on|soxl-off) ;; *) echo "쓸 수 있는 말: (없음) / on / off"; exit 1;; esac
if [ "${1:-}" = "off" ] || [ "${1:-}" = "soxl-off" ]; then $SSH 'sudo systemctl disable --now soxlsignal.timer'; echo "🔕 신호 봇을 껐어요"; exit 0; fi
if [ "${1:-}" = "on" ] || [ "${1:-}" = "soxl-on" ]; then $SSH 'sudo systemctl enable --now soxlsignal.timer'; echo "🔔 신호 봇을 켰어요"; exit 0; fi
echo "[2/3] 봇 파일 올리기"
$SSH 'sudo test -f /opt/paperbot/.env' || { echo "텔레그램 설정(/opt/paperbot/.env)이 서버에 없어요."; exit 1; }
$SSH 'sudo systemctl disable --now soxlsignal.timer 2>/dev/null || true; sudo mkdir -p /opt/paperbot/soxl'
$SSH 'sudo tee /opt/paperbot/soxl/soxl_signal.py >/dev/null' <<'SOXL_PY_EOF'
@@PY@@SOXL_PY_EOF
$SSH 'sudo tee /opt/paperbot/soxl/soxl_seed.json >/dev/null' <<'SOXL_SEED_EOF'
@@SEED@@
SOXL_SEED_EOF
echo "[3/3] 자동 실행 켜기"
$SSH 'sudo bash -s' <<'REMOTE_EOF'
set -e
cat > /etc/systemd/system/soxlsignal.service <<'UNIT'
[Unit]
Description=SOXL 240min RSI signal (telegram alerts only)
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=55
WorkingDirectory=/opt/paperbot/soxl
EnvironmentFile=/opt/paperbot/.env
ExecStart=/opt/paperbot/venv/bin/python /opt/paperbot/soxl/soxl_signal.py
UNIT
cat > /etc/systemd/system/soxlsignal.timer <<'UNIT'
[Unit]
Description=SOXL signal every minute
[Timer]
OnCalendar=*-*-* *:*:20
AccuracySec=1s
Persistent=false
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
cd /opt/paperbot/soxl
(set -a; . /opt/paperbot/.env; set +a; /opt/paperbot/venv/bin/python soxl_signal.py --hello)
test -s soxl_state.json
systemctl enable --now soxlsignal.timer >/dev/null 2>&1
systemctl is-active soxlsignal.timer
REMOTE_EOF
echo
echo "✅ SOXL 신호 봇 설치 완료! 텔레그램에 '켜졌어요' 글이 왔는지 확인하세요."
'''
assert py.endswith("\n") and "SOXL_PY_EOF" not in py; open(out, "w").write(T.replace("@@NAME@@", out.rsplit("/", 1)[-1]).replace("@@PY@@", py).replace("@@SEED@@", seed.strip()))
