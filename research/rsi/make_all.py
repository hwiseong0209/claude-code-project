"""nasdaq_v22.sh + soxl_signal_v1.sh → 한 파일 (안의 두 파일은 한 글자도 안 바꿈)"""
import sys; v, s, out = open(sys.argv[1]).read(), open(sys.argv[2]).read(), sys.argv[3]
T = r'''#!/usr/bin/env bash
# v22 나스닥 봇 + SOXL 신호 봇 한 번에 설치 (오라클 클라우드 셸에서):  bash nasdaq_soxl_v1.sh
#  - 하나만 설치:        bash nasdaq_soxl_v1.sh v22     /   bash nasdaq_soxl_v1.sh soxl
#  - SOXL 신호만 끄기:   bash nasdaq_soxl_v1.sh soxl-off   다시 켜기: bash nasdaq_soxl_v1.sh soxl-on
set -uo pipefail
W=$(mktemp -d); trap 'rm -rf "$W"' EXIT
cat > "$W/v22.sh" <<'ALL_V22_EOF'
@@V@@ALL_V22_EOF
cat > "$W/soxl.sh" <<'ALL_SOXL_EOF'
@@S@@ALL_SOXL_EOF
M="${1:-all}"
case "$M" in
  soxl-off) bash "$W/soxl.sh" off; exit $?;;
  soxl-on)  bash "$W/soxl.sh" on; exit $?;;
  all|v22|soxl) ;;
  *) echo "쓸 수 있는 말: (없음) / v22 / soxl / soxl-off / soxl-on"; exit 1;;
esac
A="안 함"; B="안 함"
if [ "$M" != "soxl" ]; then
  echo "######## 1. v22 나스닥 봇 ########"
  if bash "$W/v22.sh"; then A="✅ 완료"; else A="❌ 실패"; fi
  echo
fi
if [ "$M" != "v22" ]; then
  echo "######## 2. SOXL 신호 봇 ########"
  if bash "$W/soxl.sh"; then B="✅ 완료"; else B="❌ 실패"; fi
  echo
fi
echo "######## 결과 ########"
echo "v22 나스닥 봇: $A"
echo "SOXL 신호 봇: $B"
case "$A$B" in *실패*) echo "실패한 쪽 화면을 캡처해서 보내 주세요. 고친 뒤 같은 명령을 다시 실행하면 돼요."; exit 1;; esac
'''
for x in (v, s): assert x.endswith("\n") and "ALL_V22_EOF" not in x and "ALL_SOXL_EOF" not in x
open(out, "w").write(T.replace("@@V@@", v).replace("@@S@@", s))
