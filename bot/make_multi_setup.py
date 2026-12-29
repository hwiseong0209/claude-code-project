"""multi_signal.py + sig_core.py + soxl_signal.py + 속슬 처음 상태(master_v2.sh 안의 것) → 오라클 클라우드 셸용 설치 파일 master_v3.sh
쓰기: python3 bot/make_multi_setup.py master_v2.sh master_v3.sh"""
import re
import sys

v2, out = sys.argv[1], sys.argv[2]
HERE = __file__.rsplit("/", 1)[0]
files = {n: open(f"{HERE}/{n}").read() for n in ("multi_signal.py", "sig_core.py", "soxl_signal.py")}
seed = re.search(r"<<'SOXL_SEED_EOF'\n(.*?)\nSOXL_SEED_EOF\n", open(v2).read(), re.S).group(1)
for n, s in files.items():
    assert s.endswith("\n") and "BOT_FILE_EOF" not in s, n
T = r'''#!/usr/bin/env bash
# 여러 신호 알림 봇 v3 설치 (오라클 클라우드 셸에서):  bash @@NAME@@
#  - 신호 6개를 한 통장 순서로: ★코스닥 > 속슬 > KORU > ★코스피→KORU > ★나스닥→TQQQ > UPRO
#  - 1분마다 가격 확인 → 봉 끝나기 10분 전, 봉 끝난 뒤, 매매 순간에 텔레그램으로 보냄 (주문은 직접)
#  - 5분마다 봇이 돌고 있는지 스스로 확인 (멈췄으면 다시 켜고 알림)
#  - 속슬 봇(v2)은 이 봇 안으로 들어감: v2 알림은 끄고, v2가 기억하던 속슬 상태는 그대로 이어감. 나스닥 봇(v22)은 안 건드림
#  - 끄기: bash @@NAME@@ off     다시 켜기: bash @@NAME@@ on     상태 보기: bash @@NAME@@ status
set -euo pipefail
trap 'echo; echo "❌ 실패 (줄 $LINENO): $BASH_COMMAND"; echo "   → 이 화면을 캡처해서 보내 주세요"' ERR
echo "=== 여러 신호 알림 봇 v3 ==="
NAME=liq-collector
KEY=~/.ssh/liq
[ -f "$KEY" ] || { echo "접속 키(~/.ssh/liq)가 없어요."; exit 1; }
case "${1:-}" in ""|on|off|status) ;; *) echo "쓸 수 있는 말: (없음) / on / off / status"; exit 1;; esac
echo "[1/3] 서버 찾기"
T="${OCI_TENANCY:-$(grep -m1 '^tenancy' ~/.oci/config 2>/dev/null | cut -d= -f2 | tr -d ' ')}"
INST=$(oci compute instance list --compartment-id "$T" --display-name "$NAME" --lifecycle-state RUNNING --query 'data[0].id' --raw-output)
IP=$(oci compute instance list-vnics --instance-id "$INST" --query 'data[0]."public-ip"' --raw-output)
SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o BatchMode=yes ubuntu@$IP"
if [ "${1:-}" = "off" ]; then $SSH 'sudo systemctl disable --now multisignal.timer multisignal-check.timer'; echo "🔕 신호 봇 v3를 껐어요"; exit 0; fi
if [ "${1:-}" = "on" ]; then $SSH 'sudo systemctl disable --now soxlsignal.timer 2>/dev/null || true; sudo systemctl enable --now multisignal.timer multisignal-check.timer'; echo "🔔 신호 봇 v3를 켰어요"; exit 0; fi
if [ "${1:-}" = "status" ]; then $SSH 'systemctl list-timers --all | grep -E "multisignal|soxlsignal|nasdaq" || true; sudo journalctl -u multisignal.service -n 15 --no-pager | tail -15'; exit 0; fi
echo "[2/3] 봇 파일 올리기"
$SSH 'sudo test -f /opt/paperbot/.env' || { echo "텔레그램 설정(/opt/paperbot/.env)이 서버에 없어요."; exit 1; }
$SSH 'test -x /opt/paperbot/venv/bin/python && /opt/paperbot/venv/bin/python -c "import numpy, pandas; print(\"   pandas\", pandas.__version__)"' || { echo "서버 파이썬에 pandas가 없어요."; exit 1; }
$SSH 'sudo systemctl disable --now multisignal.timer multisignal-check.timer 2>/dev/null || true; sudo mkdir -p /opt/paperbot/multi /opt/paperbot/soxl'
@@FILES@@
echo "[3/3] 자동 실행 켜기 (처음 한 번은 가격을 받느라 1분쯤 걸려요)"
$SSH 'sudo bash -s' <<'REMOTE_EOF'
set -e
cat > /etc/systemd/system/multisignal.service <<'UNIT'
[Unit]
Description=Multi-signal alerts v3 (telegram alerts only)
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=55
WorkingDirectory=/opt/paperbot/multi
EnvironmentFile=/opt/paperbot/.env
Environment=SOXL_STATE_DIR=/opt/paperbot/soxl
Environment=MULTI_STATE_DIR=/opt/paperbot/multi
ExecStart=/opt/paperbot/venv/bin/python /opt/paperbot/multi/multi_signal.py
UNIT
cat > /etc/systemd/system/multisignal.timer <<'UNIT'
[Unit]
Description=Multi-signal every minute
[Timer]
OnCalendar=*-*-* *:*:20
AccuracySec=1s
Persistent=false
[Install]
WantedBy=timers.target
UNIT
cat > /etc/systemd/system/multisignal-check.service <<'UNIT'
[Unit]
Description=Multi-signal watchdog
[Service]
Type=oneshot
TimeoutStartSec=50
WorkingDirectory=/opt/paperbot/multi
EnvironmentFile=/opt/paperbot/.env
Environment=SOXL_STATE_DIR=/opt/paperbot/soxl
Environment=MULTI_STATE_DIR=/opt/paperbot/multi
ExecStart=/opt/paperbot/venv/bin/python /opt/paperbot/multi/multi_signal.py --check
UNIT
cat > /etc/systemd/system/multisignal-check.timer <<'UNIT'
[Unit]
Description=Multi-signal watchdog every 5 minutes
[Timer]
OnCalendar=*-*-* *:0/5:45
AccuracySec=1s
Persistent=false
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl disable --now soxlsignal.timer >/dev/null 2>&1 || true
cd /opt/paperbot/multi
(set -a; . /opt/paperbot/.env; set +a; SOXL_STATE_DIR=/opt/paperbot/soxl MULTI_STATE_DIR=/opt/paperbot/multi timeout 170 /opt/paperbot/venv/bin/python multi_signal.py --hello)
test -s multi_state.json
test -s multi_bars.pkl
systemctl enable --now multisignal.timer multisignal-check.timer >/dev/null 2>&1
systemctl is-active multisignal.timer multisignal-check.timer
REMOTE_EOF
echo
echo "✅ 신호 봇 v3 설치 완료! 텔레그램에 '✅ 신호 봇 v3가 켜졌어요' 글이 왔는지 확인하세요."
echo "   (속슬 v2 알림은 꺼졌고, 이제 v3 하나로 와요)"
'''
up = "".join(f"$SSH 'sudo tee /opt/paperbot/multi/{n} >/dev/null' <<'BOT_FILE_EOF'\n{s}BOT_FILE_EOF\n" for n, s in list(files.items()) + [("soxl_seed.json", seed + "\n")])
open(out, "w").write(T.replace("@@NAME@@", out.rsplit("/", 1)[-1]).replace("@@FILES@@", up.rstrip("\n")))
print(out, sum(len(s) for s in files.values()) + len(seed), "bytes of files")
