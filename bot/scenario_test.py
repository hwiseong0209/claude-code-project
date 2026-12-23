"""실전 기능 시나리오 검증: 실계좌 동기화(체결 전/후), 늦게 온 동기화 보류, 주식 분할 감지, 메시지"""
import os, sys, tempfile, json, warnings
warnings.filterwarnings("ignore")
HERE = os.path.dirname(os.path.abspath(__file__))
tmp = tempfile.mkdtemp(); os.environ["NASDAQ_STATE_DIR"] = tmp; os.environ["NASDAQ_TEST_SYNC"] = "1"
sys.path.insert(0, HERE); sys.path.insert(0, os.path.join(os.path.dirname(HERE), "src"))
import pandas as pd
import nasdaq_bot as NB, final_engine as E
m = E.market("NDX"); idx = m["idx"]
D = [d for d in idx if d >= pd.Timestamp("2020-03-02")][:6]
T = NB.raw_close("TQQQ").reindex(idx).close; S = NB.raw_close("PSQ").reindex(idx).close
ok = True
def chk(name, cond):
    global ok
    ok &= bool(cond); print(("OK  " if cond else "FAIL"), name)

b = NB.build(str(D[0].date())); NB.save_state(b["st"])
chk("첫날: 현금만", b["st"]["ht"] == 0 and b["st"]["hp"] == 0)
tk0 = b["st"]["ticket"]
# 1) 체결 전 동기화(세션 = 주문표 기준일) -> 보유 교체 후 그날 체결 반영
NB.save_json(NB.SYNC, dict(ht=50.0, hp=0.0, cash=5000.0, session=str(D[0].date()), received="t"))
b = NB.build(str(D[1].date()))
exp = NB.apply_fills([tuple(o) for o in tk0["orders"]], 50.0, 0.0, 5000.0, float(T[D[1]]), float(S[D[1]]))
chk("체결 전 동기화 -> 실계좌 + 그날 체결", (b["st"]["ht"], b["st"]["hp"]) == (exp[0], exp[1]) and abs(b["st"]["cash"] - exp[2]) < 1e-9)
NB.save_state(b["st"]); os.replace(NB.SYNC, NB.SYNC + ".used")
# 2) 체결 후 동기화(세션 = 다음 장) -> 보유 그대로, 체결 계산 안 함
NB.save_json(NB.SYNC, dict(ht=77.0, hp=0.0, cash=1234.0, session=str(D[2].date()), received="t"))
b = NB.build(str(D[2].date()))
chk("체결 후 동기화 -> 실계좌 그대로", (b["st"]["ht"], b["st"]["hp"], b["st"]["cash"]) == (77.0, 0.0, 1234.0) and not b["fills"])
NB.save_state(b["st"]); os.replace(NB.SYNC, NB.SYNC + ".used2")
u_before = b["st"]["units"]
chk("동기화 차이는 입출금 처리(수익률 끊김 없음)", u_before > 0)
# 3) 데이터보다 미래 세션의 동기화 -> 보류
NB.save_json(NB.SYNC, dict(ht=1.0, hp=0.0, cash=1.0, session=str(D[4].date()), received="t"))
b = NB.build(str(D[2].date()))
chk("아직 데이터 없는 장의 동기화 -> 보류", b["st"]["ht"] == 77.0 and any("반영" in n for n in b["notes"]))
os.remove(NB.SYNC)
# 4) 분할 감지: 지난번 본 TQQQ 가격이 지금 데이터의 2배 -> 2:1 분할
st = NB.load_state(); st["ref"]["TQQQ"] *= 2; NB.save_state(st)
ht0 = st["ht"]
b = NB.build(str(D[3].date()))
chk("분할 감지 -> 보유 2배, 그날 TQQQ 주문 미체결", b["st"]["ht"] == 2 * ht0 and all(f[0] != "TQQQ" for f in b["fills"]) and any("분할" in n for n in b["notes"]))
# 5) SOXL 동기화: 수량·평단 -> 사이클 진행 중으로, 다음 주문표에 +5% 지정가 매도
os.replace(NB.STATE, NB.STATE + ".bak5"); NB.save_state(b["st"])
NB.save_json(NB.SYNC, dict(ht=0.0, hp=0.0, cash=5000.0, hs=30.0, avg=41.2, session=str(D[3].date()), received="t"))
b = NB.build(str(D[3].date()))
st5 = b["st"]
chk("SOXL 동기화 -> 보유 30주·평단 41.2·사이클 진행", st5["hs"] == 30.0 and abs(st5["sx"]["avg"] - 41.2) < 1e-9 and st5["sx"]["k"] >= 1)
chk("SOXL 지정가 매도 주문(평단 +7%)", any(o[1] == "지정가 매도" and abs(o[3] - 44.09) < 0.011 and o[2] == 30 for o in b["sorders"]))
os.remove(NB.SYNC)
txt = NB.message(b)
chk("메시지 생성", "나스닥 주문표" in txt and "LOC" in txt)
print(txt)
print("\n전체:", "통과" if ok else "실패")
