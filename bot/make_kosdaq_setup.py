"""코코레 알림 봇 설치 파일 생성 (오라클 서버 liq-collector, 나스닥 봇과 같은 텔레그램 .env 사용, 나스닥 봇은 안 건드림)"""
import os
VER = "v1"  # v1 = 233740 RSI(14) 사용자 방식 B 알림: 평일 15:00 예고(매일)·15:15 최종(보유 중/기준가 +5% 안쪽), 동시호가 지정가(기준가) 안내
HOME = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.environ.get("SETUP_OUT", os.path.dirname(HOME))
bot = open(os.path.join(HOME, "kosdaq_bot.py")).read()
sh = r'''#!/usr/bin/env bash
# 코코레(KODEX 코스닥150레버리지 233740) RSI 알림 봇 설치 __VER__ (오라클 클라우드 셸에서):  bash kosdaq___VER__.sh
#  - 평일 한국시간 15:00 예고(매일 한 줄~) · 15:15 최종(보유 중이거나 기준가 근처일 때만)
#  - 텔레그램으로 보내기만 함(명령 안 받음). 나스닥 봇 파일·타이머는 건드리지 않음
#  - 텔레그램 설정은 기존 봇(.env) 것을 그대로 사용
set -euo pipefail
trap 'echo; echo "❌ 설치 실패 (줄 $LINENO): $BASH_COMMAND"; echo "   → 이 화면을 캡처해서 보내 주세요"' ERR
echo "=== 코코레 알림 봇 설치 __VER__ ==="
NAME=liq-collector
KEY=~/.ssh/liq
[ -f "$KEY" ] || { echo "접속 키(~/.ssh/liq)가 없어요."; exit 1; }
echo "[1/4] 서버 찾기"
T="${OCI_TENANCY:-$(grep -m1 '^tenancy' ~/.oci/config 2>/dev/null | cut -d= -f2 | tr -d ' ')}"
INST=$(oci compute instance list --compartment-id "$T" --display-name "$NAME" --lifecycle-state RUNNING --query 'data[0].id' --raw-output)
IP=$(oci compute instance list-vnics --instance-id "$INST" --query 'data[0]."public-ip"' --raw-output)
echo "  서버 IP: $IP"
SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o BatchMode=yes ubuntu@$IP"
echo "[2/4] 봇 파일 올리기"
$SSH 'sudo mkdir -p /opt/paperbot/kosdaq'
F0=$(mktemp)
cat > "$F0" <<'FILE0_EOF'
__BOT__FILE0_EOF
$SSH 'sudo tee /opt/paperbot/kosdaq/kosdaq_bot.py >/dev/null' < "$F0"
echo "[3/4] 자동 실행 설정 (평일 15:00·15:15 한국시간)"
$SSH "sudo bash -s" <<'REMOTE_EOF'
set -e
[ -f /opt/paperbot/.env ] || { echo "  텔레그램 설정(.env)이 없어요."; exit 1; }
/opt/paperbot/venv/bin/python -c "import pandas" || { echo "  pandas 없음"; exit 1; }
cat > /etc/systemd/system/kosdaqbot.service <<'UNIT'
[Unit]
Description=KODEX KOSDAQ150 leverage RSI alert (15:00/15:15 KST)
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=8min
WorkingDirectory=/opt/paperbot/kosdaq
EnvironmentFile=/opt/paperbot/.env
ExecStart=/opt/paperbot/venv/bin/python /opt/paperbot/kosdaq/kosdaq_bot.py
UNIT
cat > /etc/systemd/system/kosdaqbot.timer <<'UNIT'
[Unit]
Description=KOSDAQ alert weekdays 06:00 and 06:15 UTC (15:00/15:15 KST)
[Timer]
OnCalendar=Mon..Fri *-*-* 06:00:00 UTC
OnCalendar=Mon..Fri *-*-* 06:15:00 UTC
AccuracySec=1s
Persistent=false
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now kosdaqbot.timer >/dev/null
REMOTE_EOF
echo "[4/4] 지금 상태를 텔레그램으로 보내기 (설치 확인)"
$SSH 'cd /opt/paperbot/kosdaq && sudo bash -c "set -a; . /opt/paperbot/.env; set +a; /opt/paperbot/venv/bin/python kosdaq_bot.py --now"'
$SSH 'sudo systemctl list-timers --all | grep -E "kosdaqbot|nasdaq(bot|watch)" || true'
echo
echo "✅ 코코레 알림 __VER__ 설치 완료! 텔레그램에 '코코레 알림 봇 — 지금 상태'가 왔는지 확인하세요."
echo " - 끄기: ssh 로 서버 접속 후  sudo systemctl disable --now kosdaqbot.timer"
'''
out = sh.replace("__BOT__", bot).replace("__VER__", VER)
dst = os.path.join(OUTDIR, f"kosdaq_{VER}.sh")
open(dst, "w").write(out)
os.chmod(dst, 0o755)
print("written", dst, out.count("\n"), "lines")
