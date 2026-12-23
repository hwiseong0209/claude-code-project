"""비상 키트 생성 (오라클이 통째로 사라져도 이어가기)
 1) nasdaq_colab_<VER>.ipynb : 구글 코랩(브라우저, 설치 없음)에서 보유만 넣으면 주문표 + 표 이미지
 2) nasdaq_<VER>_anyserver.sh : 아무 우분투 서버에서 바로 설치 (오라클 불필요)
 3) nasdaq_kit_<VER>.zip : 위 2개 + 봇·엔진·백테스트·검증 코드 + 데이터 + 설명서"""
import json, os, sys, zipfile
HOME = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HOME)
VER = sys.argv[1]
OUT = sys.argv[2]
DATA = sys.argv[3] if len(sys.argv) > 3 else "/home/user/quant/data/raw/yahoo"
os.makedirs(OUT, exist_ok=True)
eng = open(os.path.join(ROOT, "src", "final_engine.py")).read()
bot = open(os.path.join(HOME, "nasdaq_bot.py")).read()
wat = open(os.path.join(HOME, "nasdaq_watch.py")).read()

# 1) 코랩 노트북
def md(t): return {"cell_type": "markdown", "metadata": {}, "source": t}
def code(t): return {"cell_type": "code", "metadata": {}, "execution_count": None, "outputs": [], "source": t}
cells = [
    md(f"# 나스닥 주문표 — 비상용 ({VER})\n서버(오라클)가 없어도 여기서 주문표를 만듭니다.\n\n"
       "1. 아래 **HOLD** 칸에 토스 보유를 적기 (TQQQ 주식 수, QID 주식 수, 달러 예수금)\n"
       "2. 메뉴 **런타임 → 모두 실행**\n3. 맨 아래에 표와 주문표가 나옴 → 17:30에 그대로 LOC 입력\n\n"
       "※ 전략 판단은 시장 데이터만으로 매번 다시 계산하므로, 서버에서 받던 주문표와 같은 규칙입니다."),
    code('HOLD = "TQQQ 0 QID 0 현금 15000"   # ← 토스 보유로 바꾸기 (현금은 달러)'),
    code("!apt-get -qq install -y fonts-nanum > /dev/null 2>&1\n!pip -q install pandas numpy pillow > /dev/null 2>&1\nprint('준비 완료')"),
    code("%%writefile final_engine.py\n" + eng),
    code("%%writefile nasdaq_bot.py\n" + bot),
    code('!python nasdaq_bot.py --hold "{HOLD}"\nfrom IPython.display import Image, display\nimport os\n'
         'if os.path.exists("nasdaq_last.png"): display(Image("nasdaq_last.png"))'),
]
nb = {"cells": cells, "metadata": {"kernelspec": {"name": "python3", "display_name": "Python 3"}, "language_info": {"name": "python"}},
      "nbformat": 4, "nbformat_minor": 5}
nbp = os.path.join(OUT, f"nasdaq_colab_{VER}.ipynb")
json.dump(nb, open(nbp, "w"), ensure_ascii=False, indent=1)

# 2) 아무 우분투 서버용 설치 파일
any_sh = f'''#!/usr/bin/env bash
# 나스닥 봇 {VER} — 오라클 없이 아무 우분투/데비안 서버에서:  sudo bash nasdaq_{VER}_anyserver.sh
#  (구글 클라우드 무료 e2-micro, AWS, 집 PC 리눅스 등). 텔레그램 토큰은 처음 한 번 직접 입력(서버에만 저장)
set -euo pipefail
trap 'echo; echo "❌ 설치 실패 (줄 $LINENO): $BASH_COMMAND"; echo "   → 이 화면을 캡처해서 보내 주세요"' ERR
[ "$(id -u)" = 0 ] || {{ echo "sudo bash nasdaq_{VER}_anyserver.sh 로 실행하세요"; exit 1; }}
CAPITAL_KRW=${{CAPITAL_KRW:-20000000}}
APP=/opt/paperbot
echo "=== 나스닥 봇 {VER} (아무 서버용) ==="
echo "[1/4] 프로그램 설치 (몇 분)"
export DEBIAN_FRONTEND=noninteractive
apt-get -o DPkg::Lock::Timeout=600 update -qq
apt-get -o DPkg::Lock::Timeout=600 install -y -qq python3 python3-venv fonts-nanum tzdata >/dev/null
mkdir -p $APP/nasdaq
[ -x $APP/venv/bin/python ] || python3 -m venv $APP/venv
$APP/venv/bin/pip install -q --upgrade pip >/dev/null
$APP/venv/bin/pip install -q pandas numpy pillow >/dev/null
echo "[2/4] 텔레그램 설정"
if [ ! -f $APP/.env ]; then
  read -rsp "  텔레그램 봇 토큰 (BotFather → /mybots → API Token, 화면에 안 보임): " TOK; echo
  read -rp  "  텔레그램 채팅 ID (숫자): " CID
  printf 'TELEGRAM_TOKEN=%s\\nTELEGRAM_CHAT_ID=%s\\n' "$TOK" "$CID" > $APP/.env
  chmod 600 $APP/.env
fi
echo "[3/4] 봇 파일 + 자동 실행"
cd $APP/nasdaq
cat > final_engine.py <<'FILE0_EOF'
{eng}FILE0_EOF
cat > nasdaq_bot.py <<'FILE1_EOF'
{bot}FILE1_EOF
cat > nasdaq_watch.py <<'FILE2_EOF'
{wat}FILE2_EOF
cat > /etc/systemd/system/nasdaqbot.service <<UNIT
[Unit]
Description=Nasdaq strategy LOC order ticket bot
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=45min
WorkingDirectory=$APP/nasdaq
EnvironmentFile=$APP/.env
Environment=NASDAQ_CAPITAL_KRW=$CAPITAL_KRW
ExecStart=$APP/venv/bin/python $APP/nasdaq/nasdaq_bot.py
UNIT
cat > /etc/systemd/system/nasdaqbot.timer <<'UNIT'
[Unit]
Description=Nasdaq ticket bot weekdays 08:00 UTC (17:00 KST)
[Timer]
OnCalendar=Mon..Fri *-*-* 08:00:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
cat > /etc/systemd/system/nasdaqwatch.service <<UNIT
[Unit]
Description=Nasdaq strategy watcher
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
TimeoutStartSec=8min
WorkingDirectory=$APP/nasdaq
EnvironmentFile=$APP/.env
ExecStart=$APP/venv/bin/python $APP/nasdaq/nasdaq_watch.py
UNIT
cat > /etc/systemd/system/nasdaqwatch.timer <<'UNIT'
[Unit]
Description=Nasdaq watcher every 10 minutes
[Timer]
OnCalendar=*:0/10
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now nasdaqbot.timer nasdaqwatch.timer >/dev/null
echo "[4/4] 연결 확인 + 첫 주문표"
$APP/venv/bin/python nasdaq_bot.py --check
set -a; . $APP/.env; set +a
NASDAQ_CAPITAL_KRW=$CAPITAL_KRW $APP/venv/bin/python nasdaq_bot.py --nowait >/dev/null \
  || echo "⚠️ 첫 주문표 전송 실패 — 텔레그램 토큰·채팅 ID 확인 (sudo nano $APP/.env 로 고친 뒤 sudo systemctl start nasdaqbot)"
systemctl start nasdaqwatch.service || true
echo "✅ {VER} 설치 완료 — 텔레그램 주문표 확인 후 '보유 TQQQ n QID n 현금 $' 보내기"
'''
anyp = os.path.join(OUT, f"nasdaq_{VER}_anyserver.sh")
open(anyp, "w").write(any_sh)
os.chmod(anyp, 0o755)

# 3) 설명서 + 키트 zip
readme = f"""# 나스닥 봇 비상 키트 ({VER})

## 돈은 토스에 있습니다
오라클이 사라져도 계좌·보유 주식은 그대로입니다. 끊기는 건 주문표와 알림뿐입니다.

## 17:05까지 주문표가 안 오면
1. 오라클 Cloud Shell이 열리면: `nasdaq_check.sh`를 Cloud Shell에 업로드(처음 한 번) → `bash ~/nasdaq_check.sh send` (서버 켜기 + 주문표 다시 받기)
2. 오라클 자체가 안 되면: 아래 A
3. 아무것도 못 하면: 그날은 주문하지 않기 (보유는 그대로 둠)

## A. 서버 없이 주문표 받기 — 구글 코랩 (폰 브라우저 가능, 설치 없음)
1. colab.research.google.com 접속 → 파일 → 노트 업로드 → `nasdaq_colab_{VER}.ipynb`
2. 첫 칸 HOLD에 토스 보유 입력 (예: `TQQQ 120 QID 0 현금 5000`)
3. 런타임 → 모두 실행 → 맨 아래 표대로 17:30 LOC 입력
- 전략 판단은 매번 시장 데이터로 다시 계산 → 서버 주문표와 같은 규칙. 보유만 정확하면 됨

## B. 다른 서버로 옮기기 (오라클 없이 자동 운영 재개)
1. 우분투 서버 아무거나 준비 (구글 클라우드 무료 e2-micro, AWS 등)
2. `sudo bash nasdaq_{VER}_anyserver.sh` → 텔레그램 토큰·채팅 ID 입력
   - 토큰: 텔레그램 @BotFather → /mybots → 봇 선택 → API Token
   - 채팅 ID: 봇에게 아무 말 보낸 뒤 브라우저로 api.telegram.org/bot<토큰>/getUpdates → "chat":{{"id": 숫자}}
3. 텔레그램에 `보유 TQQQ n QID n 현금 $` → 실계좌 기준으로 이어짐

## C. 검증 코드 (백테스트를 어디서든 다시 돌리기)
- `bot/exec_grids.py` → `bot/final_report.py` (실행 백테스트), `bot/replay_test.py` (봇 = 백테스트 리플레이 검증)
- v7(나스닥+SOXL) 검증: `bot/replay_test7.py`, 실행 백테스트 `exec_bt.simulate7`
- 데이터: `data/raw/yahoo/` (QQQ·TQQQ·QID·PSQ·^IXIC·SOXL·SOXX·SMH 등). S&P500 검증용(SPY·^GSPC·SSO·UPRO·SH)은 용량 때문에 뺌 → 필요하면 야후에서 다시 받기
- 필요: python3, pandas, numpy, pillow

## 이 키트를 둘 곳
구글 드라이브 + 휴대폰 둘 다에 저장 (오라클과 무관한 곳)
"""
rp = os.path.join(OUT, "README_비상.md")
open(rp, "w").write(readme)
zp = os.path.join(OUT, f"nasdaq_kit_{VER}.zip")
need = ["QQQ", "TQQQ", "QID", "PSQ", "QLD", "%5EIXIC", "%5EIRX", "KRW%3DX", "SOXL", "SOXX", "%5EVIX", "%5EVIX3M", "%5ETNX", "SMH"]   # S&P500 검증용(SPY 등)은 용량 때문에 뺌
with zipfile.ZipFile(zp, "w", zipfile.ZIP_DEFLATED) as z:
    z.write(rp, "README_비상.md")
    z.write(nbp, os.path.basename(nbp))
    z.write(anyp, os.path.basename(anyp))
    z.write(os.path.join(ROOT, "src", "final_engine.py"), "src/final_engine.py")
    for f in ("nasdaq_bot.py", "nasdaq_watch.py", "exec_bt.py", "exec_grids.py", "replay_test.py", "replay_test7.py", "scenario_test.py",
              "final_report.py", "make_setup.py", "make_kit.py"):
        z.write(os.path.join(HOME, f), "bot/" + f)
    for t in need:
        z.write(os.path.join(DATA, f"{t}.json"), f"data/raw/yahoo/{t}.json")
    z.write(os.path.join(os.path.dirname(os.path.dirname(DATA)), "yahoo_IRX_1d.parquet"), "data/yahoo_IRX_1d.parquet")
    for extra in sys.argv[4:]:
        z.write(extra, os.path.basename(extra))
print("kit:", nbp, anyp, zp, f"{os.path.getsize(zp)/1e6:.1f}MB")
