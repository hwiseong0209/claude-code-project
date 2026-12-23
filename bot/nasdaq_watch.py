#!/usr/bin/env python3
"""나스닥 전략 감시 봇 — 1분마다 실행 (systemd 타이머, v21_4: 10분 -> 1분, 명령 답이 1분 안에 옴)
1) 텔레그램 명령: '보유 TQQQ 10 50.00 SOXL 20 40.00 현금 5000' (v21_5: 종목 수량 평단, 없는 종목·평단은 빼도 됨)
                  -> 실계좌로 맞춘 새 주문표 즉시 발송 (옛 형식 '보유 TQQQ 120 QID 0 SOXL 30 평단 41.2 현금 5000'도 됨)
                  '주문표' -> 마지막 주문표 다시 / '한쪽' '양쪽' -> 같은 종목 매수·매도 동시 주문 끄기·켜기
                  '좁게' '넓게' -> 무조건 주문 지정가 ±10% / ±30% / '알림 끔' '알림 켬'
                  '실현 -288만 TQQQ 150만' (또는 숫자만 '-288만 150만') -> 연말 절세(팔고 바로 다시 살 수량) 계산 / 12월 권장일 20시 알림
2) 급등·급락 알림: 기준 종가 대비 QQQ(정규·프리·애프터) 또는 나스닥 선물(그 외 시간)이 ±2·4·6·8·10·15% 넘으면
   '이 가격으로 마감하면 체결될 주문 + 예상 보유'를 보냄. 전략은 전부 종가 LOC라 할 일은 보통 없음(이미 걸어 둔 계단이 처리)
3) 마감 결과: 장 끝나면 종가로 계산한 체결·예상 보유 -> 토스 체결과 다르면 '보유 …'로 알려 달라고 안내
4) 점검: 17:15(한국)까지 오늘 주문표가 하나도 안 나갔으면 경고 (v21_2: 주문표 봇이 10:00~ 30분마다 데이터 기다림, 17:00 마지막)
5) v21_2 명령: '평가 15200' (입출금: '평가 15200 입금 500' / '출금 300') -> 실제 계좌 vs 전략 계산 차이 / '점검' -> 이번 주 점검 지금
               '기대' -> 기댓값 범위 / '환율 64500' (원->달러) · '환율 $100' (달러->원)
6) 평단: '평단 52.30' (TQQQ) / '평단 TQQQ 52.30 SOXL 42.10' (v21_5: 한 줄에 여러 개, SOXL 평단은 익절가에 반영) / '평단 QID 63.1'
7) v21_5 서버 명령: nasdaq_watch.py --set-hold '<보유 한 줄>' -> 보유 저장 + 새 주문표 (설치 때 계좌 새로 시작용)
"""
import datetime as dt
import html
import json
import math
import os
import re
import sys
import time
import traceback
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

HOME = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HOME)
sys.path.insert(0, os.path.join(os.path.dirname(HOME), "src"))
import nasdaq_bot as NB  # noqa: E402
import final_engine as E  # noqa: E402

NY, KST = ZoneInfo("America/New_York"), ZoneInfo("Asia/Seoul")
WSTATE = os.path.join(NB.SDIR, "watch_state.json")
LEVELS = (0.02, 0.04, 0.06, 0.08, 0.10, 0.15)
TOK, CHAT = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")


def tg(method, **params):
    data = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{TOK}/{method}", data=data), timeout=30) as r:
        return json.loads(r.read())


def send(text):
    if not TOK or not CHAT:
        print(text)
        return
    NB.send_telegram(text)


def send_html(text):
    """v21_5: 굵은 제목(<b>)과 눌러서 복사되는 명령(<code>)이 있는 메시지. 실패하면 태그 빼고 일반 글로"""
    plain = html.unescape(re.sub(r"</?(?:b|code)>", "", text))
    if not TOK or not CHAT:
        print(plain)
        return
    try:
        tg("sendMessage", chat_id=CHAT, text=text, parse_mode="HTML")
    except Exception:  # noqa: BLE001
        send(plain)


def _code(x):
    return f"<code>{html.escape(x)}</code>"


def chart(t, interval, rng, prepost=False):
    url = (f"https://query1.finance.yahoo.com/v8/finance/chart/{t}?interval={interval}&range={rng}"
           + ("&includePrePost=true" if prepost else ""))
    r = NB.http_json(url, tries=2)["chart"]["result"][0]
    ts = r.get("timestamp") or []
    cl = r["indicators"]["quote"][0].get("close") or []
    return [(t_, c) for t_, c in zip(ts, cl) if c is not None]


def fills_at(tk, x, st):
    """기준 종가 대비 QQQ 변화 x로 마감하면 봇 주문표가 어떻게 체결되는지 (봇 apply_fills 그대로)"""
    T1, S1 = tk["t0"] * (1 + 3 * x), tk["s0"] * (1 - NB.SHORT_K * x)
    ht, hp, cash, f = NB.apply_fills([tuple(o) for o in tk["orders"]], st["ht"], st["hp"], st["cash"], T1, S1)
    eq = cash + ht * T1 + hp * S1
    return f, ht, hp, cash, eq, T1, S1


def warn_force(tk, T1, S1):
    out = []
    for o in tk["orders"]:
        if o[4] is not None:
            continue
        px = T1 if o[0] == "TQQQ" else S1
        if ("매수" in o[1] and px > o[3]) or ("매도" in o[1] and px < o[3]):
            out.append(f"{o[0]} {o[1]} {o[2]}주(무조건) 지정가 ${o[3]:.2f} 밖")
    return out


def describe(tk, x, st, src):
    """v17: 짧게 — 지금 가격으로 끝나면 몇 번 주문이 체결되고 보유가 어떻게 되는지"""
    f, ht, hp, cash, eq, T1, S1 = fills_at(tk, x, st)
    arrow = "📈" if x > 0 else "📉"
    hit = [NB._num(i) for i, (t, side, qq, lp, _) in enumerate(tk["orders"], 1)
           if ("매수" in side and (T1 if t == "TQQQ" else S1) <= lp) or ("매도" in side and (T1 if t == "TQQQ" else S1) >= lp)]
    hold = " · ".join([f"TQQQ {ht:.0f}주({ht * T1 / eq * 100:.0f}%)"] * (ht > 0) + [f"{NB.SHORT} {hp:.0f}주({hp * S1 / eq * 100:.0f}%)"] * (hp > 0)
                      + [f"현금 {cash / eq * 100:.0f}%"])
    lines = [f"{arrow} 지금 QQQ {x * 100:+.1f}% ({src}, {tk['base'][5:].replace('-', '/')} 종가 {tk['q0']:.2f} 대비)",
             "이대로 마감하면: " + ("".join(hit) + " 체결 (" + ", ".join(f"{a} {b[4:]} {c}주" for a, b, c, d in f) + ")" if f else "체결 없음"),
             f"→ 보유 {hold}"]
    wf = warn_force(tk, T1, S1)
    if abs(x) > 0.19:
        lines.append("⚠️ 주문표 계산 범위(±20%) 밖 — 백테스트에 없던 상황. 내일 주문표가 자동 정리")
    if wf:
        lines.append("⚠️ " + "; ".join(wf) + " → 이 가격이면 체결 안 됨(백테스트도 똑같이 처리), 내일 주문표가 자동 정리")
    lines.append("할 일 없음 — 걸어 둔 LOC가 종가에 자동 처리")
    return "\n".join(lines)


def current_x(tk, now):
    """기준 종가 대비 지금 QQQ 변화 추정: QQQ 정규·시간외 가격이 20분 이내면 그걸로, 아니면 나스닥 선물(NQ=F)"""
    try:
        q = chart("QQQ", "5m", "1d", prepost=True)
        if q and now.timestamp() - q[-1][0] < 20 * 60:
            return q[-1][1] / tk["q0"] - 1, "QQQ"
    except Exception:  # noqa: BLE001
        pass
    nq = chart("NQ%3DF", "5m", "5d")
    if not nq or now.timestamp() - nq[-1][0] > 30 * 60:
        return None, None
    b = dt.datetime.combine(dt.date.fromisoformat(tk["base"]), dt.time(16, 0), NY).timestamp()
    ref = [c for t_, c in nq if t_ <= b]
    if not ref:
        return None, None
    return nq[-1][1] / ref[-1] - 1, "나스닥 선물 기준 추정"


HOLD_SYMS = {"TQQQ": "t", "QID": "p", "PSQ": "p", "SQQQ": "p", "SOXL": "s"}
HOLD_AVG = {"t": "at", "p": "ap", "s": "a"}     # 종목별 평단 키 (a = SOXL 평단: 옛 이름 그대로)
HOLD_EX = "보유 TQQQ 10 50.00 SOXL 20 40.00 현금 5000"
AVG_EX = "평단 TQQQ 52.30 SOXL 42.10"
HOLD_HELP = ("❓ 형식을 못 읽었어요\n\n"
             "<b>보유 보내는 법</b>\n" + _code(HOLD_EX) + "\n\n"
             "• 순서: 종목 → 수량 → 평단\n"
             "• 평단 = 토스 평균단가 (숫자만)\n"
             "• 현금 = 토스 주문 가능 달러\n"
             "• 없는 종목·평단은 빼도 돼요\n\n"
             "다 팔았으면\n" + _code("보유 현금 5000"))
AVG_HELP = ("❓ 형식을 못 읽었어요\n\n"
            "<b>평단 보내는 법</b>\n" + _code(AVG_EX) + "\n\n"
            "• 평단 = 토스 평균단가 (숫자만)\n"
            "• TQQQ 하나면 " + _code("평단 52.30"))


def parse_hold(text):
    """v21_5 쉬운 형식: '보유 TQQQ 10 50.00 SOXL 20 40.00 현금 5000' -> 종목 뒤 첫 숫자 = 수량, 둘째 = 평단.
    옛 형식도 같은 결과: '보유 TQQQ 120 QID 0 SOXL 30 평단 41.2 현금 5000' / '... $5000'.
    '$숫자'는 '평단' 바로 뒤가 아니면 현금. 어디에 붙는지 애매한 숫자가 있으면 None(잘못 저장하지 않게)."""
    t = re.sub(r"(?<=\d),(?=\d)", "", text)
    toks = re.findall(r"[A-Za-z]+|현금|달러|평단|\$\s*\d+(?:\.\d+)?|\d+(?:\.\d+)?", t)
    v, cur, want, cash_next, kw_avg = {}, None, None, False, False
    for tok in toks:
        up = tok.upper()
        if up in HOLD_SYMS:
            cur, want, cash_next, kw_avg = HOLD_SYMS[up], "q", False, False
            if cur in v:
                return None                     # 같은 종목 두 번
            continue
        if tok in ("현금", "달러") or up == "CASH":
            cur, want, cash_next, kw_avg = None, None, True, False
            continue
        if tok == "평단":
            if cur is None:
                cur = "s"                       # 옛 형식: 종목 없이 '평단' = SOXL 평단
            want, kw_avg = "a", True
            continue
        if not tok[0].isdigit() and not tok.startswith("$"):
            continue                            # '보유', 'hold' 같은 다른 글자는 무시
        dollar = tok.startswith("$")
        x = float(tok.lstrip("$").strip())
        if cash_next:
            if "c" in v:
                return None
            v["c"], cash_next = x, False
        elif dollar and not (want == "a" and kw_avg):
            if "c" in v:
                return None
            v["c"] = x                          # 옛 형식 '$5000' = 현금
        elif cur and want == "q":
            v[cur], want = x, "a"
        elif cur and want == "a" and HOLD_AVG[cur] not in v:
            v[HOLD_AVG[cur]], want, kw_avg = x, None, False
        else:
            return None                         # 어디에 붙는지 모르는 숫자
    if "c" not in v:
        return None
    for k, ak in HOLD_AVG.items():
        if ak in v and k not in v:
            return None                         # 수량 없이 평단만
    v.setdefault("t", 0.0)
    v.setdefault("p", 0.0)
    return v


def save_hold(v, sent):
    """보유 저장(nasdaq_sync.json) -> 다음 주문표 만들 때 실계좌로 맞춤. 돌려주는 값 = 확인 메시지"""
    sess = NB.last_done_session(sent)
    rec = dict(ht=v["t"], hp=v["p"], cash=v["c"], session=str(sess), received=sent.isoformat())
    rec["hs"] = v.get("s", 0.0)      # v17: SOXL을 안 적으면 0주로 (봇이 예전 SOXL 기억을 들고 있지 않게)
    if "a" in v:
        rec["avg"] = v["a"]          # SOXL 평단 (익절가 계산)
    if "at" in v:
        rec["avg_t"] = v["at"]       # v21_5: TQQQ 평단 (표시용)
    if "ap" in v:
        rec["avg_p"] = v["ap"]       # v21_5: QID 평단 (표시용)
    NB.save_json(NB.SYNC, rec)

    return f"✅ <b>보유 저장</b> · 미국 {sess:%m/%d} 장 마감 기준\n\n" + hold_body(v)


def hold_body(v):
    """저장한 보유를 한 줄에 한 종목으로 (0주는 안 보임) + 빠진 평단 안내"""
    rows, miss = [], []
    for name, k, ak in (("TQQQ", "t", "at"), (NB.SHORT, "p", "ap"), ("SOXL", "s", "a")):
        q = v.get(k, 0)
        if q > 0:
            a = v.get(ak)
            rows.append(f"{name} {q:.0f}주 · " + (f"평단 ${a:,.2f}" if a else "평단 없음"))
            if not a:
                miss.append(name)
    if not rows:
        rows.append("주식 없음")
    rows.append(f"현금 ${v['c']:,.2f}")
    out = "\n".join(rows)
    if miss:
        ex = "평단 " + " ".join(f"{n} 52.30" if n == "TQQQ" else f"{n} 42.10" for n in miss)
        out += f"\n\n💡 평단도 보내 주세요 ({'·'.join(miss)})\n" + _code(ex) + "\n숫자는 토스 평균단가로"
    return out


UNIT = {"억": 1e8, "만": 1e4, "천": 1e3}
WON = r"[+-]?\d[\d,]*(?:\.\d+)?(?:[억만천]\d*(?:\.\d+)?)*"


def _norm(text):
    t = text.replace("−", "-").replace("–", "-").replace("원", " ")
    t = re.sub(r"마이너스\s*", "-", t)
    t = re.sub(r"플러스\s*", "+", t)
    return re.sub(r"([+-])\s+(?=\d)", r"\1", t)


def won_of(tok):
    """'-288만' '150만' '-288만4533' '1,500,000' '1.2억' -> 원 (못 읽으면 None)"""
    t = tok.replace(",", "")
    if not re.fullmatch(WON.replace("[\\d,]", "\\d"), t):
        return None
    sign = -1.0 if t.startswith("-") else 1.0
    body = t.lstrip("+-")
    total = sum(float(n) * UNIT[u] for n, u in re.findall(r"(\d+(?:\.\d+)?)([억만천])", body))
    tail = re.sub(r"\d+(?:\.\d+)?[억만천]", "", body)
    if tail:
        total += float(tail)
    return sign * total


def parse_tax(text):
    """쉬운 형식: '-288만 150만' (올해 실현손익, TQQQ 평가손익[, PSQ 평가손익]) — 앞에 '절세'는 있어도 없어도 됨
    이름 붙인 형식도 됨: '절세 실현 -2884533 TQQQ 120주 1500000 PSQ -30000'"""
    t = re.sub(r"^\s*(?:절세|/tax)\s*", "", _norm(text), flags=re.I)
    t = re.sub(r"\b(?:PSQ|QID|SQQQ)\b", NB.SHORT, t, flags=re.I)
    if re.search(r"실현|TQQQ|PSQ|QID|SQQQ|SOXL", t, re.I):
        mm = re.search(r"실현(?:손익)?\s*[:=]?\s*(" + WON + ")", t)
        if not mm:
            return None
        v = dict(real=won_of(mm.group(1)), pl={}, qty={})
        for sym in ("TQQQ", NB.SHORT, "SOXL"):
            m2 = re.search(sym + r"\s*[:=]?\s*(?:(\d[\d,]*)\s*주\s*)?(" + WON + ")", t, re.I)
            if m2:
                if m2.group(1):
                    v["qty"][sym] = float(m2.group(1).replace(",", ""))
                v["pl"][sym] = won_of(m2.group(2))
        return v if v["real"] is not None and all(x is not None for x in v["pl"].values()) else None
    vals = [won_of(x) for x in t.split()]
    if not 2 <= len(vals) <= 3 or any(x is None for x in vals):
        return None
    v = dict(real=vals[0], pl={"TQQQ": vals[1]}, qty={})
    if len(vals) == 3:
        v["pl"][NB.SHORT] = vals[2]
    return v


def is_tax_msg(text):
    return text.startswith("절세") or text.lower().startswith("/tax") or parse_tax(text) is not None


TAX_HELP = (f"이렇게 보내 주세요: {NB.TAX_EX}\n"
            "  실현 = 올해 이미 팔아서 확정된 손익 (토스 앱 올해 판매수익, 지금 -288만 원 그 숫자)\n"
            "  TQQQ = 지금 들고 있는 TQQQ의 평가손익 (보유 목록 TQQQ 옆 +/-○○원)\n"
            f"  '만'·쉼표 써도 됨, 손실은 -, 숏 종목도 있으면 뒤에 '{NB.SHORT} -3만' 추가 (숫자만 '-288만 150만'도 됨)")


def tax_reply(text, now):
    v = parse_tax(text)
    if not v:
        return "🧾 " + TAX_HELP
    st = NB.load_state() or {}
    tk = st.get("ticket") or {}
    qty = {"TQQQ": st.get("ht", 0.0), NB.SHORT: st.get("hp", 0.0)}
    qty.update({k: x for k, x in v["qty"].items() if k != "SOXL"})
    px = {"TQQQ": tk.get("t0"), NB.SHORT: tk.get("s0")}
    try:
        fx = float(NB.raw_close("KRW%3DX")["close"].iloc[-1])
    except Exception:  # noqa: BLE001
        fx = 1450.0
    pl = {k: x for k, x in v["pl"].items() if k != "SOXL"}      # SOXL 제외(봇 익절 평단이 토스 평단과 달라지지 않게)
    p = NB.tax_plan(v["real"], pl, qty, px, fx)
    txt = NB.tax_text(p, now.year)
    got = f"받은 값: 실현 {NB.man(v['real'], True)} · " + " · ".join(f"{k} {NB.man(x, True)}" for k, x in pl.items())
    txt += f"\n{got} · 봇 보유 TQQQ {qty['TQQQ']:.0f}주" + (f" · {NB.SHORT} {qty[NB.SHORT]:.0f}주" if qty[NB.SHORT] else "")
    txt += "\n(보유 수가 토스와 다르면 '보유 …'로 먼저 맞추고 다시 보내기)"
    NB.save_json(NB.TAXF, dict(year=now.year, at=now.astimezone(KST).isoformat(), input=v, text=txt))
    return txt


def check_tax_reminder(ws, now):
    """연말 절세 권장일·마지막 날 한국 20시에 한 번 알림"""
    k = now.astimezone(KST)
    if k.hour != 20:
        return
    tonight = NB.tonight_session(now)
    if not NB.is_session(tonight) or not NB.tax_season(tonight):
        return
    safe, last = NB.tax_days(tonight.year)
    if tonight not in (safe, last) or ws.get("taxrem") == str(tonight):
        return
    ws["taxrem"] = str(tonight)
    head = "오늘 밤이 연말 절세 권장일" if tonight == safe else "오늘 밤이 연말 절세 마지막 날 (권장일에 이미 했으면 무시)"
    send(f"🧾 {head}\n" + TAX_HELP + "\n→ 1분 안에 팔고 다시 살 수량이 답장으로 와요")


def regen(note):
    try:
        b, text = NB.main(dry=False, wait=False, note=note)
        return True
    except Exception as e:  # noqa: BLE001
        send(f"⚠️ 새 주문표 만들기 실패: {e!r}")
        return False


def parse_eval(text):
    """'평가 15,200 입금 500' -> (15200, 500) / '평가 15200 출금 300' -> (15200, -300). 금액은 달러"""
    t = text.replace(",", "").replace("$", " ").replace("−", "-")
    m = re.match(r"\s*(?:평가|/eval)\s*([\d.]+)", t, re.I)
    if not m:
        return None
    v, f = float(m.group(1)), 0.0
    fi = re.search(r"입금\s*([\d.]+)", t)
    fo = re.search(r"출금\s*([\d.]+)", t)
    if fi:
        f += float(fi.group(1))
    if fo:
        f -= float(fo.group(1))
    return v, f


def avg_reply(text):
    """v21_5: '평단 52.30'(TQQQ) / '평단 TQQQ 52.30 SOXL 42.10' / '평단 QID 63.1' / '평단 SOXL 42.1'
    TQQQ·QID 평단 = 표시용(주문 계산과 무관). SOXL 평단 = SOXL 익절 지정가(평단 +7%)에 쓰임 -> 바뀌면 새 주문표.
    돌려주는 값: (메시지, SOXL 평단 바뀜 여부)"""
    t = re.sub(r"(?<=\d),(?=\d)", "", text).replace("$", " ")
    t = re.sub(r"^\s*(?:평단|/avg)", "", t, flags=re.I)
    got = {}
    for sym, num in re.findall(r"(TQQQ|QID|PSQ|SQQQ|SOXL)?\s*[:=]?\s*(\d+(?:\.\d+)?)", t, re.I):
        sym = (sym or "TQQQ").upper()
        sym = NB.SHORT if sym in ("QID", "PSQ", "SQQQ") else sym
        if sym in got:
            return AVG_HELP, False
        got[sym] = float(num)
    if not got:
        return AVG_HELP, False
    import fcntl
    out, soxl_changed = [], False
    with open(NB.LOCK, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        st = NB.load_state()
        if not st:
            return "❓ 아직 계좌 기록이 없어요\n먼저 보유를 보내 주세요\n\n" + _code(HOLD_EX), False
        sync = NB.load_json(NB.SYNC) if os.path.exists(NB.SYNC) else None    # 아직 반영 안 된 보유가 있으면 거기에도
        for sym, x in got.items():
            if sym == "SOXL":
                h = float(sync.get("hs", 0)) if sync else st["hs"]
                if h <= 0:
                    out.append("SOXL은 0주라 저장 안 했어요")
                    continue
                if sync:
                    sync["avg"] = x
                else:
                    sx = dict(st["sx"], avg=x)
                    sx.pop("guess", None)            # '평단 모름' 표시 끄기
                    st["sx"] = sx
                soxl_changed = True
                out.append(f"SOXL 평단 ${x:,.2f} ({h:.0f}주)\n  └ 익절 지정가 ${math.ceil(x * (1 + NB.SOXL_CFG['tp']) * 100) / 100:,.2f}")
            else:
                h = (float(sync["ht"] if sym == "TQQQ" else sync["hp"]) if sync else (st["ht"] if sym == "TQQQ" else st["hp"]))
                if sync:
                    sync["avg_t" if sym == "TQQQ" else "avg_p"] = x
                else:
                    st["avg"] = dict(st.get("avg") or {}, **{sym: x})
                out.append(f"{sym} 평단 ${x:,.2f} ({h:.0f}주)")
        if sync:
            NB.save_json(NB.SYNC, sync)
        else:
            NB.save_state(st)
    tail = "📨 SOXL 익절가가 바뀌어서 새 주문표 곧 보내요" if soxl_changed else "다음 주문표부터 표에 보여요"
    return "✅ <b>평단 저장</b>\n\n" + "\n".join(out) + "\n\n" + tail, soxl_changed


def eval_reply(text, sent):
    pv = parse_eval(text)
    if not pv:
        return "형식: 평가 15200 (토스 달러 평가금액, 이번 기간 입출금 있었으면: 평가 15200 입금 500 / 출금 300)"
    try:
        import nasdaq_report as NR
        return NR.record_eval(pv[0], pv[1], session=NB.last_done_session(sent))
    except Exception as e:  # noqa: BLE001
        return f"⚠️ 점검 계산 실패: {e!r}"


def check_reply():
    try:
        import nasdaq_report as NR
        R = NR.strategy()
        if R is None:
            return "아직 계좌 기록 시작 이후 장이 없어요 (첫 장 끝나면 볼 수 있음)"
        return NR.week_short(R)                       # v21_5: 짧게 '상위 몇 %'만
    except Exception as e:  # noqa: BLE001
        return f"⚠️ 점검 계산 실패: {e!r}"


def fx_reply(text):
    rate = None
    try:
        rate = chart("KRW%3DX", "5m", "1d")[-1][1]
    except Exception:  # noqa: BLE001
        try:
            rate = float(NB.raw_close("KRW%3DX").close.iloc[-1])
        except Exception:  # noqa: BLE001
            return "⚠️ 환율 데이터 못 받음"
    t = text.replace(",", "").replace("−", "-")
    m = re.search(r"([\d.]+)\s*(만|천)?", t)
    if not m:
        return f"💱 지금 환율 1달러 = {rate:,.1f}원"
    x = float(m.group(1)) * {"만": 1e4, "천": 1e3}.get(m.group(2) or "", 1)
    if "$" in t or "달러" in t or "usd" in t.lower():
        return f"💱 ${x:,.2f} = {x * rate:,.0f}원 (환율 {rate:,.1f}, 토스 환전 수수료 별도)"
    return f"💱 {x:,.0f}원 = ${x / rate:,.2f} (환율 {rate:,.1f}, 토스 환전 수수료 별도)"


def handle_commands(ws):
    if not TOK:
        return
    first = "offset" not in ws
    res = tg("getUpdates", offset=ws.get("offset", 0), timeout=0).get("result", [])
    if first:                     # 설치 직후: 예전 메시지는 처리하지 않음
        ws["offset"] = (res[-1]["update_id"] + 1) if res else 0
        return
    for u in res:
        ws["offset"] = u["update_id"] + 1
        msg = u.get("message") or u.get("edited_message")
        if not msg or str(msg.get("chat", {}).get("id")) != str(CHAT):
            continue
        text = (msg.get("text") or "").strip()
        sent = dt.datetime.fromtimestamp(msg.get("date", time.time()), NY)
        if text.startswith("보유") or text.lower().startswith("/hold"):
            v = parse_hold(text)
            if not v:
                send_html(HOLD_HELP)
                continue
            send_html(save_hold(v, sent) + "\n\n📨 새 주문표 곧 보내요")
            regen("🔄 실계좌 보유 기준으로 다시 만든 주문표 — 이전 주문표 대신 이걸로 (이미 건 주문은 수정)")
        elif text.startswith("평단") or text.lower().startswith("/avg"):
            msg, soxl_changed = avg_reply(text)
            send_html(msg)
            if soxl_changed:
                regen("🔄 SOXL 평단 반영한 주문표 — 이전 주문표 대신 이걸로 (SOXL 익절 지정가 수정)")
        elif re.match(r"\s*(?:누적|/cum)", text, re.I):
            msg = set_cum(text)
            if not msg:
                send_html(CUM_HELP)
                continue
            send_html(msg + ("\n\n📨 새 주문표 곧 보내요" if msg.startswith("✅") else ""))
            if msg.startswith("✅"):
                regen("💰 누적손익 맞춤 — 표에 누적손익 칸")
        elif is_tax_msg(text):
            send(tax_reply(text, sent))
        elif text in ("주문표", "/ticket", "상태"):
            if os.path.exists(NB.LAST_PNG) and TOK:
                try:
                    NB.send_photo(open(NB.LAST_PNG, "rb").read())
                except Exception as e:  # noqa: BLE001
                    print("사진 전송 실패", e)
            send(open(NB.LAST_TXT).read() if os.path.exists(NB.LAST_TXT) else "아직 주문표 없음")
        elif text in ("한쪽", "양쪽"):
            st = NB.load_state()
            if st:
                st["sides"] = "one" if text == "한쪽" else "both"
                NB.save_state(st)
                regen("🔧 " + ("같은 종목 매수·매도 동시 주문 끔(체결 확률 높은 쪽만)" if text == "한쪽" else "같은 종목 매수·매도 동시 주문 켬") + " — 새 주문표")
        elif text in ("좁게", "넓게"):
            st = NB.load_state()
            if st:
                st["force"] = "narrow" if text == "좁게" else "wide"
                NB.save_state(st)
                regen("🔧 '무조건' 주문 지정가를 " + ("전날 종가 ±10%로 좁힘" if text == "좁게" else "±30%로 넓힘") + " — 새 주문표")
        elif text in ("알림 끔", "알림끔"):
            ws["mute"] = True
            send("🔕 급등·급락 알림 끔 (주문 범위를 벗어나는 큰 움직임만 계속 옴)")
        elif text in ("알림 켬", "알림켬"):
            ws["mute"] = False
            send("🔔 급등·급락 알림 켬 (QQQ ±2·4·6·8·10·15% 넘을 때)")
        elif text.startswith("평가") or text.lower().startswith("/eval"):
            send(eval_reply(text, sent))
        elif text in ("점검", "주간", "/check"):
            send(check_reply())
        elif text in ("기대", "기댓값", "/expect"):
            import nasdaq_report as NR
            send(NR.EXPECT_TXT)
        elif text.startswith("환율") or text.lower().startswith("/fx"):
            send(fx_reply(text))
        elif text in ("도움", "/help", "/start"):
            send_html("📖 <b>명령 모음</b>  (회색 글자를 누르면 복사)\n\n"
                      "<b>계좌 맞추기</b>\n" + _code(HOLD_EX) + "\n" + _code(AVG_EX) + "\n"
                      "순서: 종목 → 수량 → 평단 (토스 평균단가)\n"
                      + _code("누적손익 100000") + " 토스 누적손익(원) 맞추기\n\n"
                      "<b>주문표</b>\n" + _code("주문표") + " 마지막 주문표 다시\n"
                      + _code("한쪽") + " / " + _code("양쪽") + " 같은 종목 매수·매도 동시 주문 끄기·켜기\n"
                      + _code("좁게") + " / " + _code("넓게") + " 무조건 주문 지정가 ±10% / ±30%\n\n"
                      "<b>급등·급락 알림</b> (기본 꺼짐)\n" + _code("알림 켬") + " / " + _code("알림 끔") + "\n\n"
                      "<b>점검</b>\n" + _code("평가 15200") + " 실제 계좌 vs 전략\n"
                      "  입출금 있으면 " + _code("평가 15200 입금 500") + "\n"
                      + _code("점검") + " 이번 주 점검 · " + _code("기대") + " 기댓값\n"
                      + _code("환율 64500") + " 원→달러 · " + _code("환율 $100") + " 달러→원\n\n"
                      "<b>연말 절세</b>\n" + _code(NB.TAX_EX) + "\n"
                      "실현 = 올해 판 손익 · TQQQ = 지금 평가손익")


def check_prices(ws, st, now):
    tk = st.get("ticket")
    if not tk:
        return
    N = NB.next_session(dt.date.fromisoformat(tk["base"]))
    close_N = dt.datetime.combine(N, dt.time(16, 0), NY)
    key = tk["base"]
    w = ws.setdefault("tick", {})
    if w.get("key") != key:
        w.clear()
        w.update(key=key, crossed=[], morning=False)
    # 3) 마감 결과
    if now >= close_N + dt.timedelta(minutes=15) and not w["morning"]:
        if not ws.get("closemsg"):        # v21_5: 장 마감 결과 메시지 끔 (사용자 선택 12/19) — 다음 날 주문표에 이미 반영
            w["morning"] = True
            return
        NB._cache.clear()
        try:
            t3, ps = NB.raw_close("TQQQ"), NB.raw_close(NB.SHORT)
        except Exception:  # noqa: BLE001
            return
        if t3.index[-1].date() >= N and ps.index[-1].date() >= N:
            T1, S1 = float(t3.close.loc[str(N)]), float(ps.close.loc[str(N)])
            O1 = H1 = C1 = float("nan")
            if tk.get("soxl"):
                try:
                    so = NB.raw_ohlc("SOXL")
                    if so.index[-1].date() >= N:
                        O1, H1, C1 = (float(so[k].loc[str(N)]) for k in ("open", "high", "close"))
                except Exception:  # noqa: BLE001
                    pass
            ht, hp, cash, hs, sx, f = NB.apply_ticket(tk, st["ht"], st["hp"], st["cash"], st.get("hs", 0.0), st.get("sx") or NB.new_sx(),
                                                      T1, S1, O1, H1, C1, N)
            lines = [f"🌅 미국 {N:%m/%d} 마감 — 종가 TQQQ ${T1:.2f} · {NB.SHORT} ${S1:.2f}" + (f" · SOXL ${C1:.2f}" if C1 == C1 else ""),
                     "체결됐어야 할 주문: " + (", ".join(f"{a} {b} {c}주 @${d:.2f}" for a, b, c, d in f) if f else "없음"),
                     f"→ 예상 보유 TQQQ {ht:.0f}주 · {NB.SHORT} {hp:.0f}주" + (f" · SOXL {hs:.0f}주(평단 ${sx['avg']:.2f})" if hs else "") + f" · 현금 ${cash:,.2f}",
                     "토스 체결 내역과 다르면 보내 주세요: 보유 TQQQ 수량 평단 (SOXL 수량 평단) 현금 $ (다음 주문표가 실계좌 기준으로 맞춤)"]
            send("\n".join(lines))
            w["morning"] = True
        return
    if now >= close_N:
        # 장 끝난 뒤 ~ 10:00 새 주문표 전(한국 새벽·오전 = 미국 밤): 선물로 큰 움직임만 알림
        try:
            qn = NB.raw_close("QQQ")
        except Exception:  # noqa: BLE001
            return
        if qn.index[-1].date() < N:
            return
        ref = dict(base=str(N), q0=float(qn.close.loc[str(N)]))
        x, src = current_x(ref, now)
        if x is None:
            return
        pv = ws.setdefault("pre", {})
        if pv.get("key") != str(N):
            pv.clear()
            pv.update(key=str(N), crossed=[])
        hit = [f"{'+' if x > 0 else '-'}{lv}" for lv in LEVELS[1:] if abs(x) >= lv]
        new = [h for h in hit if h not in pv["crossed"]]
        if new:
            pv["crossed"] += new
            if not ws.get("mute", True):      # v21_5: 장중 급등락 알림 기본 끔 ('알림 켬'으로 켬)
                send(f"{'📈' if x > 0 else '📉'} {src} QQQ {x * 100:+.1f}% (미국 {N:%m/%d} 종가 {ref['q0']:.2f} 대비)\n"
                     "오늘 10:00 주문표가 종가 ±20%까지 미리 계단으로 대비해서 나옴 → 지금 할 일 없음, 그 주문표대로 LOC")
        return
    # 2) 급등·급락
    x, src = current_x(tk, now)
    if x is None:
        return
    hit = [f"{'+' if x > 0 else '-'}{lv}" for lv in LEVELS if abs(x) >= lv]
    new = [h for h in hit if h not in w["crossed"]]
    if new:
        w["crossed"] += new
        f, *_rest = fills_at(tk, x, st)
        T1, S1 = _rest[4], _rest[5]
        urgent = bool(warn_force(tk, T1, S1)) or abs(x) > 0.19
        if urgent or not ws.get("mute", True):   # v21_5: 기본 끔, 주문 범위 벗어나는 큰 움직임(urgent)은 계속
            send(describe(tk, x, st, src))


def check_ticket(ws, now):
    k = now.astimezone(KST)
    tonight = NB.tonight_session(now)          # v21_1: 한국 오전·오후 = 뉴욕 전날 밤 -> '오늘 밤' 장 날짜로 판단
    if not (NB.is_session(tonight) and k.hour == 17 and 15 <= k.minute < 60):     # v21_2: 주문표 봇 마지막 시도(17:00) 뒤
        return
    if ws.get("tcheck") == str(tonight):
        return
    ws["tcheck"] = str(tonight)
    mk = NB.load_json(NB.SENT) or {}
    if mk.get("night") == str(tonight) and mk.get("sent"):     # 주문표(데이터 늦으면 경고판) 나감 -> 봇은 살아 있음
        return
    st = NB.load_state()
    exp = NB.last_done_session(now)
    if not st or not st.get("ticket") or dt.date.fromisoformat(st["ticket"]["base"]) < exp:
        send(f"⚠️ 17시가 지났는데 오늘 주문표가 안 나감(미국 {exp:%m/%d} 종가 기준이어야 함) — 주문 넣지 말고, "
             "오라클 Cloud Shell에서: bash ~/nasdaq_check.sh send")


def main():
    E.LOADER = NB.live_loader
    NB.LIVE = True
    ws = NB.load_json(WSTATE) or {}
    now = dt.datetime.now(NY)
    try:
        handle_commands(ws)
    except Exception as e:  # noqa: BLE001
        print("cmd error", e)
    try:
        check_ticket(ws, now)
        check_tax_reminder(ws, now)
        st = NB.load_state()
        if st:
            check_prices(ws, st, now)
        ws.pop("err", None)
    except Exception:  # noqa: BLE001
        err = traceback.format_exc().strip().splitlines()[-1]
        print(err)
        n = ws.get("err", 0) + 1
        ws["err"] = n
        if n == 60:           # 1시간 연속 실패 때만 알림 (v21_4: 1분마다 실행 -> 60번)
            send(f"⚠️ 감시 봇 1시간째 오류: {err}")
    NB.save_json(WSTATE, ws)


def set_hold_cli(text):
    """v21_5 설치용: 보유 한 줄 저장 + 새 주문표 (텔레그램 '보유 …'와 같은 처리)"""
    E.LOADER = NB.live_loader
    NB.LIVE = True
    v = parse_hold(text)
    if not v:
        print(HOLD_HELP)
        return 1
    msg = save_hold(v, dt.datetime.now(NY))
    print(html.unescape(re.sub(r"</?(?:b|code)>", "", msg)))
    send_html("🆕 <b>계좌 기록 새로 시작</b>\n수익률·고점·MDD를 오늘부터 다시 계산해요\n\n" + msg + "\n\n📨 새 주문표 곧 보내요")
    try:
        b, _ = NB.main(dry=False, wait=False, note="🆕 지금 계좌 기준 주문표 (계좌 기록 새로 시작)")
    except Exception as e:  # noqa: BLE001
        send(f"⚠️ 새 주문표 만들기 실패: {e!r}")
        return 1
    st = b["st"]                                  # 주간 '상위 몇 %' 계산의 시작점 = 이 계좌 (nasdaq_report.START)
    NB.save_json(os.path.join(NB.SDIR, "report_start.json"),
                 dict(date=str(b["last"].date()), ht=st["ht"], hp=st["hp"], hs=st.get("hs", 0.0), cash=st["cash"],
                      usd=round(float(b["eqv"]), 2), sx=st.get("sx") or NB.new_sx()))
    try:                                          # 주간 기록(week_log.csv)도 새 시작점으로 다시 (설치 때 미리 계산이 옛 시작점으로 만들었을 수 있음)
        import nasdaq_report as NR
        NR.START = NB.load_json(NR.START_FILE)
        if os.path.exists(NR.WLOG):
            os.remove(NR.WLOG)
        NR.seed()
    except Exception as e:  # noqa: BLE001
        print("주간 기록 새로 시작 실패:", e)
    return 0


CUM_HELP = ("❓ 숫자를 못 읽었어요\n\n<b>누적손익 보내는 법</b>\n" + "<code>누적손익 100000</code>\n"
            "• 토스 앱의 누적손익(원) 그대로\n• 손실이면 <code>누적손익 -120000</code>\n• 74만3921 처럼 써도 돼요")


def set_cum(text):
    """v21_7: '누적손익 100000' -> 지금 계좌(마지막 주문표 종가 기준)의 누적손익을 이 값(원)으로 맞춤. 그 뒤로는 봇이 매일 계산
    = 이 값 + (그 뒤 계좌 변화(수수료 뺀 값) − 보유 맞춤 차이) × 그날 환율"""
    t = re.sub(r"^\s*(?:누적\s*손익|누적\s*수익|누적|/cum)\s*", "", _norm(text), flags=re.I).replace(" ", "")
    krw = won_of(t) if t else None
    if krw is None:
        return None
    import fcntl
    with open(NB.LOCK, "w") as lk:
        fcntl.flock(lk, fcntl.LOCK_EX)
        st = NB.load_state()
        if not st or not st.get("ref"):
            return "❓ 아직 계좌 기록이 없어요\n먼저 보유를 보내 주세요\n\n" + _code(HOLD_EX)
        r = st["ref"]
        eq0 = st.get("eqn") or NB.liq(st["cash"], st["ht"], st["hp"], st.get("hs", 0.0),
                                      float(r["TQQQ"]), float(r.get(NB.SHORT) or 0.0), float(r.get("SOXL") or 0.0))
        st["cum"] = dict(krw0=float(krw), eq0=float(eq0), flow=0.0, base=r["base"])
        NB.save_state(st)
    base = dt.date.fromisoformat(r["base"])
    return (f"✅ <b>누적손익 저장</b>\n\n{krw:+,.0f}원 (미국 {base:%m/%d} 종가 기준)\n"
            "앞으로 주문표에 매일 계산해서 보여요\n토스와 다르면 언제든 다시 보내면 맞춰져요")


def set_cum_cli(text):
    """v21_7 설치용: 누적손익 기준만 저장 (메시지는 안 보냄, 뒤이어 새 주문표에 보임)"""
    msg = set_cum("누적손익 " + text)
    print(html.unescape(re.sub(r"</?(?:b|code)>", "", msg or CUM_HELP)))
    return 0 if msg and msg.startswith("✅") else 1


def regen_cli(note):
    """v21_6 설치용: 바뀐 표로 주문표 한 번 다시 보내기 (텔레그램 명령 때와 같은 처리)"""
    E.LOADER = NB.live_loader
    NB.LIVE = True
    return 0 if regen(note) else 1


if __name__ == "__main__":
    if len(sys.argv) > 2 and sys.argv[1] == "--set-hold":
        sys.exit(set_hold_cli(sys.argv[2]))
    if len(sys.argv) > 2 and sys.argv[1] == "--set-cum":
        sys.exit(set_cum_cli(sys.argv[2]))
    if len(sys.argv) > 2 and sys.argv[1] == "--regen":
        sys.exit(regen_cli(sys.argv[2]))
    main()
