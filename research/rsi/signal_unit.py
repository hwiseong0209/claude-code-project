import sys, os, json, time, copy, shutil, datetime as dt, tempfile; SP = sys.argv[1]; sys.path[:0] = [f"{SP}/sig", f"{SP}/rsi"]; D = tempfile.mkdtemp(dir=f"{SP}/sig"); os.environ["SOXL_STATE_DIR"] = D; [os.environ.pop(k, None) for k in ("TELEGRAM_TOKEN", "TELEGRAM_CHAT_ID")]
import soxl_signal as B, pandas as pd; from ref import day; from rsi_bt import bars, rsi
seed = json.load(open(f"{SP}/sig/soxl_seed.json")); m = B.pull("1m", "5d"); print("야후 1분봉", len(m), B.wall(m[0][0]), B.wall(m[-1][0])); ok = lambda n, c: print("통과" if c else "실패 <<<<", n)
J = pd.read_pickle(f"{SP}/sig/J.pkl"); z = J; ov = [(int(t.timestamp()), float(o), float(c)) for t, o, c in zip(J.index, J.o, J.c) if t >= pd.Timestamp("2026-12-15", tz="America/New_York") and B.slot_kind(B.slot_of(B.wall(int(t.timestamp())))) == "O"]; REALPERP = B.perp; B.perp = lambda since: [x for x in ov if x[0] >= since]; yh = m; m = sorted(m + ov); y = pd.DataFrame(yh, columns=["t", "o", "c"]).set_index(pd.to_datetime([x[0] for x in yh], unit="s", utc=True).tz_convert("America/New_York")); y["h"] = y["l"] = y.c; y["v"] = 1; a = bars(y, 4); b = bars(z, 4); k = a.index[a.trd].intersection(b.index); print("야후 vs 백테스트 자료 봉", len(k), "종가 차이 최대", f"{(a.c[k] / b.c[k] - 1).abs().max():.2%}", "시가 차이 최대", f"{(a.o[k] / b.o[k] - 1).abs().max():.2%}")
s0 = copy.deepcopy(seed); s0["bars"] = [x for x in seed["bars"] if x[0] < k[0].isoformat()]; s0["next"] = k[0].isoformat(); ev = B.advance(s0, m, B.epoch(dt.datetime(2026, 12, 22, 20, 5))); r1, r2 = B.rsi_list([x[2] for x in s0["bars"]])[-1], B.rsi_list([x[2] for x in seed["bars"]])[-1]; ok(f"야후로 이은 RSI {r1:.2f} = 백테스트 {r2:.2f}, 가짜 신호 없음 {len(ev)}", abs(r1 - r2) < .3 and not ev)
c = [x[2] for x in seed["bars"]]; p = B.price_for_rsi(c, 30); q = B.price_for_rsi(c, 60); ok(f"RSI 30 되는 값 {p:.2f}, 60 되는 값 {q:.2f}", abs(B.rsi_list(c + [p])[-1] - 30) < 1e-6 and abs(B.rsi_list(c + [q])[-1] - 60) < 1e-6)
# 액면분할 3:1 (야후가 과거값을 1/3로 바꿈), 보유 중
s1 = copy.deepcopy(seed); s1["pos"] = dict(p1=39.0, r1=29.0, s1="2026-12-22T12:00:00", p2=None, seen=True); x = B.split_fix(s1, [(t, o / 3, c / 3) for t, o, c in m]); ok(f"액면분할 {x:.3f}배, 1차 {s1['pos']['p1']:.2f}", abs(x - 1 / 3) < .01 and abs(s1["pos"]["p1"] - 13) < .2); ok("평소엔 분할로 안 봄", B.split_fix(copy.deepcopy(seed), m) is None)
s5 = copy.deepcopy(seed); t5 = B.epoch(dt.datetime(2026, 12, 22, 20, 0)); q5 = [(t5 + 60 * i, 38.8, 37.0) for i in range(240)]; e = B.advance(s5, q5, t5 + 4 * 3600 + 70); ok("주간거래 봉이 신호 봉으로 들어감", s5["bars"][-1][3] == 1 and s5["bars"][-1][2] == 37.0 and s5["next"].startswith("2026-12-23T00")); print("    10~14시(한국) 봉이 37.00으로 끝나면 RSI", round(B.rsi_list([x[2] for x in s5["bars"]])[-1], 1))
s6 = copy.deepcopy(seed); s6["pos"] = dict(p1=38.0, r1=29.0, s1="x", p2=None, seen=True); e = B.advance(s6, [(t5, 31, 30.3)], t5 + 80); ok("주간거래 중 손절 알림", [x["kind"] for x in e] == ["손절"])
s7 = copy.deepcopy(seed); s7["next"] = "2026-12-24T20:00:00"; e = B.advance(s7, [(B.epoch(dt.datetime(2026, 12, 24, 20, 0)) + 60 * i, 38, 20) for i in range(240)], B.epoch(dt.datetime(2026, 12, 25, 4, 30))); ok("성탄절 주간거래 봉은 가격 그대로", not e and [x[3] for x in s7["bars"][-2:]] == [0, 0] and s7["bars"][-1][2] == 38.87)
s8 = copy.deepcopy(seed); e = B.advance(s8, [], t5 + 4 * 3600 + 120); ok("바이낸스 못 받으면 10분 기다림", s8["next"].startswith("2026-12-22T20")); e = B.advance(s8, [], t5 + 4 * 3600 + 601); ok("그 뒤엔 가격 그대로인 봉", s8["bars"][-1][3] == 0)
# 2차 매수: 매도·손절 전까지 열어둠
def POS(p2=None, **k): return dict(pos=dict(p1=100.0, r1=28.0, s1="x", p2=p2, **k), armed=True)
def go(st, *bs): return [B.decide(st, dict(s="s", o=o, c=c, r=r)) for o, c, r in bs]
ok("다음 봉에 안 맞아도 나중 봉에서 2차", go(POS(), (99, 101, 29), (101, 99.5, 28.5), (99.5, 98, 27.9)) == [None, None, "추매"]); ok("2차는 한 번만", go(POS(), (99, 98, 27), (98, 95, 20)) == ["추매", None]); ok("양봉이면 안 함", go(POS(), (90, 95, 25)) == [None]); ok("RSI만 낮고 가격이 높으면 안 함", go(POS(), (102, 101, 25)) == [None]); ok("가격만 낮고 RSI가 높으면 안 함", go(POS(), (99, 98, 28.1)) == [None])
ok("매도 조건이면 매도", go(POS(), (103, 102, 41)) == ["매도"]); ok("RSI 40이라도 손해면 안 팜", go(POS(), (99, 100.1, 41)) == [None]); ok("옛 봇이 저장한 상태(seen)도 2차 열림", go(POS(seen=True), (99, 98, 27)) == ["추매"]); ok("2차 뒤 평단 기준 매도", go(POS(p2=90.0), (94, 95.2, 41)) == ["매도"])
s4 = copy.deepcopy(seed); e4 = dict(kind="1차", t=t5, x=100.0, r=28.0, pos=POS()["pos"]); s4["sim"] = 1; print("---\n" + B.text(e4, s4) + "\n---\n" + B.text(dict(e4, kind="추매", x=90.0, r=24.0, pos=POS(p2=90.0)["pos"]), s4) + "\n---\n" + B.text(dict(e4, kind="매도", x=99.0, r=41.0, pos=POS(p2=90.0)["pos"]), s4) + "\n---\n" + B.text(dict(e4, kind="손절", x=79.9, r=None, pos=POS(p2=90.0)["pos"]), s4) + "\n---\n" + B.pre_text(dict(kind="추매", x=90.0, r=24.0, b=t5)))
# 휴장·빈 봉
s2 = copy.deepcopy(seed); s2["next"] = "2026-12-25T04:00:00"; e = B.advance(s2, m, B.epoch(dt.datetime(2026, 12, 25, 21, 0))); ok("성탄절은 조용히 건너뜀", not e and s2["next"].startswith("2026-12-25T20")); s2 = copy.deepcopy(seed); s2["next"] = "2026-12-28T04:00:00"; e = B.advance(s2, m, B.epoch(dt.datetime(2026, 12, 28, 8, 30))); ok("평일 빈 봉은 알림", [x["kind"] for x in e] == ["빈봉"]); print("   ", B.text(e[0], s2))
# 저가만 튄 것엔 손절 안 함 / 1분봉 종가가 닿으면 손절
t0 = B.epoch(dt.datetime(2026, 12, 23, 9, 40)); s3 = copy.deepcopy(seed); s3.update(next="2026-12-23T08:00:00", pos=dict(p1=38.0, r1=29.0, s1="x", p2=None, seen=True), seen_min=t0 - 60); e = B.advance(s3, [(t0, 31, 30.5)], t0 + 30); ok("아직 안 끝난 1분은 기다림", not e); e = B.advance(s3, [(t0, 31, 30.41), (t0 + 60, 30.4, 30.39)], t0 + 130); ok("손절선 30.40 닿음", [(x["kind"], x["x"]) for x in e] == [("손절", 30.39)] and s3["pos"] is None and not s3["armed"])
# main(): 처음 켤 때, 가격 실패, 텔레그램 실패
sent = []; real = B.send; B.send = sent.append; sys.argv = ["x", "--hello"]; B.main(); ok("처음 켤 때 상태 글 1개", len(sent) == 1); print("---"); [os.remove(f"{D}/soxl_state.json")]; B.perp = REALPERP; B.main(); ok("바이낸스 막히면 경고 + 상태 글", len(sent) == 3 and "바이낸스" in sent[1]); print(sent[1]); del sent[1:]; B.perp = lambda since: [x for x in ov if x[0] >= since]; print("---\n" + sent[0] + "\n---"); sys.argv = ["x"]; B.main(); ok("두 번째 실행은 조용함", len(sent) == 1)
f = B.fetch; B.fetch = lambda since=None: 1 / 0; tm = time.time; 
for i in range(40): B.time = type("T", (), dict(time=staticmethod(lambda i=i: B.epoch(dt.datetime(2026, 12, 23, 10, 0)) + 60 * i))); B.main()
ok("가격 실패 30분째 한 번만 알림", len(sent) == 2); B.time = time; B.fetch = f
st = B.load(); st.pop("fresh"); st["outbox"] = ["시험 글"]; B.save(st); n = [0]
def bad(x):
    n[0] += 1
    if n[0] == 1: raise OSError("끊김")
    sent.append(x)
B.send = bad
try: B.main()
except OSError: pass
ok("텔레그램 실패하면 남겨 둠", B.load()["outbox"] == ["시험 글"]); B.main(); ok("다음 분에 다시 보냄", sent[-1] == "시험 글" and not B.load()["outbox"]); shutil.rmtree(D)
