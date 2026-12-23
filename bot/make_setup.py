"""나스닥 봇 설치 파일 생성: 엔진 + 주문표 봇 + 감시 봇을 오라클 서버에 설치. 파일 이름에 버전(겹치지 않게)"""
import os
INIT_HOLD = os.environ.get("NASDAQ_INIT_HOLD", "")   # 설치 때 한 번만 계좌를 새로 맞출 때: "보유 현금 5000"처럼 넣음 (빈 값이면 계좌 기록 그대로). 실제 금액은 저장소에 적지 않기
REGEN_NOTE = "🔄 수익률 수수료 뺀 값 + 누적손익 칸 추가"   # 설치 때 한 번: 바뀐 표로 주문표 다시 보냄 (빈 값이면 안 보냄)
CUM_INIT = ""   # v22: 누적손익은 설치 뒤 텔레그램 '누적손익 <토스 값>'으로 맞춤 (계좌 새로 시작하면 기록이 비어서)
VER = "v22"  # v22 = v21_7 + 전략 D+RSI: 보호장치 숫자 조정(후보 D: 금리 0.9·변동성 1.7/0.675·효율지수 0.39·과열 0.6·급등 0.4) + 하락장 RSI 매수 v13식(12개월 수익>현금이고 금리 급등 아닐 때만, 두 번에 나눠; v21은 하락장 RSI≤30이면 조건 없이 TQQQ 한 번에 100%). 실전 백테스트 2000~ v21 56.0%/−73.2% → 61.1%/−52.0%, 옛 시대(1950~99) 붕괴(−91~−94%) 없음, 리플레이 2구간 다른 날 0일. 주간·월간 표 = D+RSI 실전 2000~.  v21_7 = v21_6 + 누적손익(원) 칸(계좌 표 5칸: 내 계좌·시작 후·고점 대비·MDD·누적손익; 텔레그램 '누적손익 100000'로 토스 값에 맞춤, 그 뒤 = 기준 + (계좌 변화(수수료 뺀 값) − 입출금·보유 맞춤 차이) × 그날 환율; 설치 때 토스 값으로 한 번 맞춤) — 주문 계산 같음.  v21_6 = v21_5 + 보여 주는 수익률 전부 수수료 뺀 값(종목: 토스 평균단가+살 때 수수료 vs 종가−팔 때 수수료·SEC, 소수 둘째 자리; 계좌 수익률·고점 대비·MDD·주간 위치: 지금 다 팔면 받을 돈 기준, 처음 한 번 기준만 옮겨 지금까지 기록 이어짐) — 주문 계산 같음, 계좌 초기화 없음.  v21_5 = v21_4 + 쉬운 보유·평단 입력(보유 TQQQ 10 50.00 SOXL 20 40.00 현금 5000 = 종목 수량 평단, 없는 종목 빼도 됨; 평단 TQQQ 52.30 SOXL 42.10 한 줄; 옛 형식 그대로 됨) + 읽기 쉬운 답 메시지(굵은 제목·눌러서 복사되는 명령) + 설치 때 한 번만 계좌 기록 새로 시작(INIT_HOLD) — 주문 계산 같음(평단은 표시용, SOXL 평단은 원래대로 익절가).  v21_4 = v21_3 + 감시 봇 10분 -> 1분마다(텔레그램 명령 답이 1분 안에, 급등락 알림도 1분 안에; 1시간 연속 오류 알림 60번 기준; 설치 때 평단 시작값 단계 뺌) — 봇·엔진 파일 같음, 주문 계산 같음.  v21_3 = v21_2 + 내 평단 표시(표: 보유 표 = 보유 종목·수량·평단·전날 종가·수익률·비중, 계좌 표 = 내 계좌·시작 후 수익률·고점 대비·MDD, 그 아래 주문 표; 체결·분할·보유 동기화 때 자동 계산, 수수료 뺀 토스 방식; 텔레그램 '평단 49.24'로 고침) — 주문 계산 같음.  v21_2 = v21_1 + 주문표 자동 재시도(평일 한국 10:00~21:30 30분마다: 미국 장 데이터가 다 들어온 첫 시각에 1번, 17:00까지 안 들어오면 그 전 종가 기준+경고, 그 뒤 들어오면 새 주문표) + 서버 자동 점검(토 10:17 주간·매달 월간·변형 재검증·주간 백업, 텔레그램 평가/점검/기대/환율 명령) — 전략·주문 계산은 v21과 같음.  v21_1 = v21 + 주문표 발송 평일 한국시간 17:00 -> 10:00 (전략·주문 계산 같음, 감시 봇 '주문표 안 옴' 점검 10:15·오늘 밤 장 기준).  v21 = v20 + 거품 방지(직전 1년에 종가가 250일선보다 +40% 넘게 올랐던 적이 있으면 바닥 반등 안 삼 — 닷컴형 거품 붕괴의 가짜 반등 2000-05·2000-10 차단; 2002~ 결과는 v20과 완전히 같음; 엔진 2000~ 53.9→59.1%, 2000~ 낙폭 −86.9→−71.4%). v20 = v18 + 하락장 바닥 반등 규칙(기울기판: 20일 최저가가 250선 아래·−20% 이내이고 250일선 20일 기울기 ≥ −0.5%일 때 종가 ≥ 최저×1.10이면 다음 날부터 TQQQ 100% 40일, 종가 ≤ 최저면 끝; 실행 백테스트 2010~ 57.19→66.12%, 최근2년 48.9→66.7%, 2022~ 50.1→46.4%, 낙폭 −43.8→−44.8%; 엔진 2002~ 58.8→65.5%; 주문표에 🚀 바닥 반등 구간 줄). v19 = v18 + 하락장 바닥 반등 규칙(종가<250선에서 20일 최저가가 250선 대비 −10% 이내, 종가 ≥ 최저×1.10이면 다음 날부터 TQQQ 100% 40일, 종가 ≤ 최저면 끝; 실행 백테스트 2010~ 57.19→64.32%, 최근2년 48.9→49.7%, 낙폭 −43.8 그대로; 주문표에 🚀 바닥 반등 구간 줄). v18 = v17 + 숏(QID) 목표 0이면 계좌 5% 미만 잔여도 전량 정리(실행 백테스트 2010~ 57.09→57.19%, 최근2년 48.3→48.9%, 낙폭 −43.6→−43.8%). v17 = QID 지정가 2배 식 수정(v16까지 1배 식이라 QQQ 기준의 절반에서 체결; 실행 백테스트 2010~ 연 56.6→57.1%) + 읽기 쉬운 주문표(종가별 결과) + 수익률을 실계좌 기준으로 새로 시작(+116% 오류) + 보유에 SOXL 안 적으면 0주 + 설정 변경 경고. v16 = 실계좌 보유 즉시 적용(옛 상태 파일 무시 안 함·첫 실행도 적용)·미확인 경고. v15 = v14 + 반도체 약세면 상승장 TQQQ 현금(실행 백테스트 연 52.4→56.6%). v14 = v13 + 하락장 RSI≤30 TQQQ 한 번에 100%(제한 해제·QID 정리) + 8주선 복귀 규칙(250일선 아래라도 8주선 위·12개월 모멘텀+면 상승장). v13 = v12 + 하락장 숏 2배(PSQ→QID, 실행 백테스트 연 46.9→48.2%). v12 = v11 + 단기 급락 신호 때 상승장 TQQQ ½ (실행 백테스트 연 44.7→46.9%). v11 = v10_1 + 산타랠리(12/24~1/3 TQQQ 100%). v10_1 = v10 + 연말 절세 신호(주문표 안내 + 텔레그램 '절세 …' 계산, 전략 주문 변화 없음). v10 = v9 + 새 안정형 보호장치 9가지(효율지수·과열·변동성급증·VIX·금리·월말월초·FOMC·숏ADX·RSI제한). v9 = SOXL +7%
HOME = os.path.dirname(os.path.abspath(__file__))
OUTDIR = os.environ.get("SETUP_OUT", os.path.dirname(HOME))
files = [("final_engine.py", os.path.join(os.path.dirname(HOME), "src", "final_engine.py")),
         ("nasdaq_bot.py", os.path.join(HOME, "nasdaq_bot.py")),
         ("nasdaq_watch.py", os.path.join(HOME, "nasdaq_watch.py")),
         ("nasdaq_report.py", os.path.join(HOME, "nasdaq_report.py"))]
out = [r'''#!/usr/bin/env bash
# 나스닥 전략 봇 설치 __VER__ (오라클 클라우드 셸에서):  bash nasdaq___VER__.sh
#  - 주문표 봇: 평일 한국시간 10:00부터 30분마다 확인 → 미국 장 데이터가 다 들어오면 텔레그램 주문표 1번 (17:00 마지막, 전부 LOC)
#  - 감시 봇: 1분마다 급등·급락/마감 결과/오류 알림 + 텔레그램 명령('보유 …', '주문표', '평가 …', '점검', '기대', '환율 …', '절세 …' 등)
#  - 점검 봇: 토 10:17 주간 점검 + 매달 월간 점검(변형 재검증 포함) + 주간 백업 파일 → 텔레그램 (Claude 없이 서버에서)
#  - 텔레그램 설정은 기존 가상매매 봇(.env) 것을 그대로 사용
#  - 예전(v1) 상태 파일은 *.v1.bak 으로 백업하고 새로 시작
set -euo pipefail
trap 'echo; echo "❌ 설치 실패 (줄 $LINENO): $BASH_COMMAND"; echo "   → 이 화면을 캡처해서 보내 주세요"' ERR
CAPITAL_KRW=${CAPITAL_KRW:-20000000}
INIT_HOLD="__INIT_HOLD__"
REGEN_NOTE="__REGEN_NOTE__"
CUM_INIT="__CUM_INIT__"
echo "=== 나스닥 봇 설치 __VER__ ==="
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
$SSH 'sudo mkdir -p /opt/paperbot/nasdaq'
''']
for i, (name, path) in enumerate(files):
    tag = f"FILE{i}_EOF"
    out.append(f"F{i}=$(mktemp)\ncat > \"$F{i}\" <<'{tag}'\n" + open(path).read() + f"{tag}\n"
               f"$SSH 'sudo tee /opt/paperbot/nasdaq/{name} >/dev/null' < \"$F{i}\"\n")
out.append(r'''
echo "[3/4] 자동 실행 설정 + 데이터 연결 확인"
$SSH "sudo CAPITAL_KRW=$CAPITAL_KRW RESET=${RESET:-0} INIT_HOLD='$INIT_HOLD' REGEN_NOTE='$REGEN_NOTE' CUM_INIT='$CUM_INIT' bash -s" <<'REMOTE_EOF'
set -e
cd /opt/paperbot
[ -f .env ] || { echo "  텔레그램 설정(.env)이 없어요. 기존 가상매매 봇 설치를 먼저 해주세요."; exit 1; }
cd /opt/paperbot/nasdaq
systemctl stop nasdaqwatch.timer nasdaqwatch.service 2>/dev/null || true     # 설치 중에는 감시 봇 잠깐 멈춤 (끝에 다시 켬)
# 계좌 기록은 그대로 둠(업데이트해도 이어짐). 새로 시작하려면: RESET=1 bash nasdaq_vX.sh
# __VER__: 이 판을 처음 설치할 때 한 번만 계좌 기록 새로 시작 + 지금 보유로 맞춤 (.init___VER__ 표시 파일 있으면 안 함)
INIT=0
if [ -n "$INIT_HOLD" ] && [ ! -f /opt/paperbot/nasdaq/.init___VER__ ]; then INIT=1; fi
if [ "${RESET:-0}" = "1" ] || [ "$INIT" = "1" ]; then
  for f in nasdaq_state.json nasdaq_log.csv nasdaq_last.txt nasdaq_last.png nasdaq_sync.json watch_state.json week_log.csv report_state.json report_start.json; do
    [ -f "$f" ] && mv -f "$f" "$f.bak.$(date +%Y%m%d%H%M)" || true
  done
  echo "  (계좌 기록 새로 시작: 수익률·고점·MDD·날짜 초기화, 예전 것은 .bak 으로 백업)"
fi
/opt/paperbot/venv/bin/python -c "import zoneinfo; zoneinfo.ZoneInfo('America/New_York'); zoneinfo.ZoneInfo('Asia/Seoul')" \
  || { apt-get install -y tzdata >/dev/null; }
echo "  표 이미지용 한글 글꼴·Pillow 설치(1~2분)"
if [ ! -f /usr/share/fonts/truetype/nanum/NanumGothicBold.ttf ]; then
  (apt-get -o DPkg::Lock::Timeout=600 update -qq && DEBIAN_FRONTEND=noninteractive apt-get -o DPkg::Lock::Timeout=600 install -y -qq fonts-nanum) >/dev/null 2>&1 \
    || echo "  (글꼴 설치 실패 → 글 주문표만 보냄)"
fi
/opt/paperbot/venv/bin/pip install -q pillow >/dev/null 2>&1 || echo "  (Pillow 설치 실패 → 글 주문표만 보냄)"
cat > /etc/systemd/system/nasdaqbot.service <<UNIT
[Unit]
Description=Nasdaq strategy LOC order ticket bot
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=45min
WorkingDirectory=/opt/paperbot/nasdaq
EnvironmentFile=/opt/paperbot/.env
Environment=NASDAQ_CAPITAL_KRW=${CAPITAL_KRW}
ExecStart=/opt/paperbot/venv/bin/python /opt/paperbot/nasdaq/nasdaq_bot.py
UNIT
cat > /etc/systemd/system/nasdaqauto.service <<UNIT
[Unit]
Description=Nasdaq ticket bot auto (send once when US data is complete; last try 17:00 KST)
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=25min
WorkingDirectory=/opt/paperbot/nasdaq
EnvironmentFile=/opt/paperbot/.env
Environment=NASDAQ_CAPITAL_KRW=${CAPITAL_KRW}
ExecStart=/opt/paperbot/venv/bin/python /opt/paperbot/nasdaq/nasdaq_bot.py --auto
UNIT
cat > /etc/systemd/system/nasdaqbot.timer <<'UNIT'
[Unit]
Description=Nasdaq ticket bot weekdays every 30 min 01:00-12:30 UTC (10:00-21:30 KST)
[Timer]
OnCalendar=Mon..Fri *-*-* 01..12:00,30:00 UTC
Persistent=true
Unit=nasdaqauto.service
[Install]
WantedBy=timers.target
UNIT
cat > /etc/systemd/system/nasdaqreport.service <<UNIT
[Unit]
Description=Nasdaq v22 weekly/monthly check + backup (telegram)
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=40min
Nice=10
WorkingDirectory=/opt/paperbot/nasdaq
EnvironmentFile=/opt/paperbot/.env
ExecStart=/opt/paperbot/venv/bin/python /opt/paperbot/nasdaq/nasdaq_report.py --auto
UNIT
cat > /etc/systemd/system/nasdaqreport.timer <<'UNIT'
[Unit]
Description=Nasdaq check daily 01:17 and 09:17 UTC (10:17, 18:17 KST)
[Timer]
OnCalendar=*-*-* 01,09:17:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
cat > /etc/systemd/system/nasdaqwatch.service <<UNIT
[Unit]
Description=Nasdaq strategy watcher (alerts + telegram commands)
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=8min
WorkingDirectory=/opt/paperbot/nasdaq
EnvironmentFile=/opt/paperbot/.env
Environment=NASDAQ_CAPITAL_KRW=${CAPITAL_KRW}
ExecStart=/opt/paperbot/venv/bin/python /opt/paperbot/nasdaq/nasdaq_watch.py
UNIT
cat > /etc/systemd/system/nasdaqwatch.timer <<'UNIT'
[Unit]
Description=Nasdaq watcher every minute
[Timer]
OnCalendar=*:0/1
AccuracySec=1s
Persistent=false
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl restart nasdaqbot.timer 2>/dev/null || true
systemctl enable --now nasdaqbot.timer >/dev/null
systemctl enable --now nasdaqreport.timer >/dev/null
echo "  점검용 계산 미리 해 두기(1~5분)"
timeout 900 /opt/paperbot/venv/bin/python /opt/paperbot/nasdaq/nasdaq_report.py --warm || echo "  (미리 계산 실패 → 점검 때 자동으로 다시 함)"
echo "  연결 확인:"
/opt/paperbot/venv/bin/python /opt/paperbot/nasdaq/nasdaq_bot.py --check
if [ "$INIT" = "1" ]; then
  echo "  지금 계좌로 맞추기: $INIT_HOLD"
  if (set -a; . /opt/paperbot/.env; set +a; NASDAQ_CAPITAL_KRW=$CAPITAL_KRW /opt/paperbot/venv/bin/python /opt/paperbot/nasdaq/nasdaq_watch.py --set-hold "$INIT_HOLD"); then
    touch /opt/paperbot/nasdaq/.init___VER__
    echo "  ✅ 계좌 맞춤 + 새 주문표 보냄 (텔레그램 확인)"
  else
    echo "  ⚠️ 계좌 맞추기 실패 → 텔레그램에 직접: $INIT_HOLD"
  fi
fi
if [ -n "$CUM_INIT" ] && [ ! -f /opt/paperbot/nasdaq/.cum___VER__ ]; then
  echo "  누적손익 기준 맞추기: ${CUM_INIT}원"
  if (set -a; . /opt/paperbot/.env; set +a; NASDAQ_CAPITAL_KRW=$CAPITAL_KRW /opt/paperbot/venv/bin/python /opt/paperbot/nasdaq/nasdaq_watch.py --set-cum "$CUM_INIT"); then
    touch /opt/paperbot/nasdaq/.cum___VER__
  else
    echo "  ⚠️ 누적손익 맞추기 실패 → 텔레그램에 직접: 누적손익 $CUM_INIT"
  fi
fi
if [ "$INIT" != "1" ] && [ -n "$REGEN_NOTE" ] && [ ! -f /opt/paperbot/nasdaq/.regen___VER__ ]; then
  echo "  바뀐 표로 주문표 한 번 다시 보내기"
  if (set -a; . /opt/paperbot/.env; set +a; NASDAQ_CAPITAL_KRW=$CAPITAL_KRW /opt/paperbot/venv/bin/python /opt/paperbot/nasdaq/nasdaq_watch.py --regen "$REGEN_NOTE"); then
    touch /opt/paperbot/nasdaq/.regen___VER__
    echo "  ✅ 새 주문표 보냄 (텔레그램 확인)"
  else
    echo "  ⚠️ 새 주문표 보내기 실패 → 텔레그램에 '주문표' 보내기"
  fi
fi
REMOTE_EOF

echo "[4/4] 오늘 주문표 확인(이미 보냈으면 안 보냄) + 감시 봇 켜기"
$SSH 'cd /opt/paperbot/nasdaq && sudo bash -c "set -a; . /opt/paperbot/.env; set +a; NASDAQ_CAPITAL_KRW='"$CAPITAL_KRW"' /opt/paperbot/venv/bin/python nasdaq_bot.py --auto" | tail -n 40'
$SSH 'sudo systemctl enable --now nasdaqwatch.timer >/dev/null; sudo systemctl restart nasdaqwatch.timer; sudo systemctl start nasdaqwatch.service; sudo systemctl list-timers --all | grep -E "nasdaq(bot|watch|report)" || true'
echo "[+] 서버 점검·복구 명령 만들기: ~/nasdaq_check.sh"
cat > ~/nasdaq_check.sh <<'CHECK_EOF'
#!/usr/bin/env bash
# 나스닥 봇 서버 점검·복구 (Cloud Shell):  bash ~/nasdaq_check.sh        -> 서버 꺼져 있으면 켜고 상태 확인
#                                         bash ~/nasdaq_check.sh send   -> + 주문표 지금 다시 보내기
set -uo pipefail
NAME=liq-collector
KEY=~/.ssh/liq
T="${OCI_TENANCY:-$(grep -m1 '^tenancy' ~/.oci/config 2>/dev/null | cut -d= -f2 | tr -d ' ')}"
INST=$(oci compute instance list --compartment-id "$T" --display-name "$NAME" --query 'data[?"lifecycle-state"!=`TERMINATED`] | [0].id' --raw-output 2>/dev/null)
if [ -z "$INST" ] || [ "$INST" = "null" ]; then
  echo "❌ 서버($NAME)를 찾을 수 없음 — 오라클이 회수(삭제)했을 수 있음. 이 화면을 캡처해서 보내 주세요"; exit 1
fi
STATE=$(oci compute instance get --instance-id "$INST" --query 'data."lifecycle-state"' --raw-output)
echo "서버 상태: $STATE"
if [ "$STATE" != "RUNNING" ]; then
  echo "서버 켜는 중 (1~3분)…"
  oci compute instance action --instance-id "$INST" --action START --wait-for-state RUNNING >/dev/null \
    || { echo "❌ 서버 켜기 실패 — 화면 캡처해서 보내 주세요"; exit 1; }
  echo "켜짐. 부팅 기다리는 중…"
fi
IP=$(oci compute instance list-vnics --instance-id "$INST" --query 'data[0]."public-ip"' --raw-output)
SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o BatchMode=yes -o ConnectTimeout=15 ubuntu@$IP"
ok=0
for i in 1 2 3 4 5 6 7 8 9 10; do
  if $SSH true 2>/dev/null; then ok=1; break; fi
  echo "  접속 대기 ($i/10)"; sleep 15
done
[ "$ok" = 1 ] || { echo "❌ 서버 접속 실패 — 화면 캡처해서 보내 주세요"; exit 1; }
$SSH 'echo "[자동 실행]"; sudo systemctl list-timers --all | grep -E "nasdaq(bot|watch|report)"; echo; echo "[주문표 봇 최근 기록]"; sudo journalctl -u nasdaqauto -u nasdaqbot -n 8 --no-pager | tail -n 8'
if [ "${1:-}" = "send" ]; then
  $SSH 'sudo systemctl start --no-block nasdaqbot.service' && echo "📨 주문표 다시 보내는 중 (1~2분 뒤 텔레그램 확인)"
fi
echo "✅ 점검 끝 — 서버 켜져 있고 자동 실행 등록됨"
CHECK_EOF
chmod +x ~/nasdaq_check.sh

echo
echo "✅ __VER__ 설치 완료! 텔레그램에 '나스닥 주문표'(표 + 글)가 왔는지 확인하세요."
echo " - 주문표는 평일 10:00부터 미국 데이터가 다 들어오는 대로 1번 옴(늦으면 '⏳' 한 줄, 17:00 마지막)."
echo " - 서버가 꺼졌거나 17:00까지 아무것도 안 오면: bash ~/nasdaq_check.sh send"
echo " - 평단 보내기(토스 평균단가, 숫자만): 텔레그램에 '평단 TQQQ 52.30 SOXL 42.10' 처럼"
echo " - 보유가 바뀌면: '보유 TQQQ 10 50.00 SOXL 20 40.00 현금 5000' (종목 수량 평단, 명령 모음은 '도움')"
echo " - 점검: 토 10:17 주간·매달 월간이 텔레그램으로 옴 → '평가 <토스 달러>' 로 답하면 실제 vs 전략 비교. 명령 목록은 '도움'"

''')
dst = os.path.join(OUTDIR, f"nasdaq_{VER}.sh")
open(dst, "w").write("".join(out).replace("__VER__", VER).replace("__INIT_HOLD__", INIT_HOLD).replace("__REGEN_NOTE__", REGEN_NOTE).replace("__CUM_INIT__", CUM_INIT))
os.chmod(dst, 0o755)
print("written", dst, sum(x.count("\n") for x in out), "lines")
