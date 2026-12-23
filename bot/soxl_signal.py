#!/usr/bin/env python3
"""SOXL 240분봉 RSI 매매 신호 (텔레그램 알림만, 주문은 사람이 직접).

규칙
  1차 매수: 240분봉 종가 RSI(14) 30 이하
  추매    : 바로 다음 봉이 음봉 + RSI 26 이하 + 1차보다 RSI와 가격이 모두 낮을 때
  매도    : 봉 종가 RSI 40 이상 + 평단보다 수익(수수료 0.2% 빼고)
  손절    : 1분봉 종가가 1차 매수가의 -20% 이하
봉은 토스와 같이 뉴욕 시각 0시부터 4시간씩. 4-20시(프리·정규·애프터)는 야후 1분봉, 20-4시(한국 낮 주간거래)는
바이낸스 SOXLUSDT 1분봉으로 만든다. 주간거래가 없는 날(미국 휴장)이나 가격을 못 받은 때는 가격이 그대로인 봉으로 둔다.
v22 봇과는 따로 돈다. 텔레그램은 보내기만 하고 읽지 않는다.
"""
import argparse
import bisect
import datetime as dt
import json
import os
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

NY, KST, UTC = ZoneInfo("America/New_York"), ZoneInfo("Asia/Seoul"), dt.timezone.utc
HOME = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(os.environ.get("SOXL_STATE_DIR", HOME), "soxl_state.json")
SEED = os.path.join(HOME, "soxl_seed.json")
BUY, ADD, SELL, STOP, FEE, N = 30.0, 26.0, 40.0, 0.20, 0.002, 14
KEEP = 600                 # 기억하는 봉 수(RSI 계산용)
GRACE = 65                 # 봉이 끝나고 이만큼(초) 뒤에 확정
LATE = 600                 # 마지막 1분봉이 비면 이만큼 기다렸다가 확정(반쪽 장, 거래 없음)
PRE = 600                  # 봉이 끝나기 이만큼(초) 전에 예고
WD = "월화수목금토일"
HOLIDAY = {"2026-05-25", "2026-06-19", "2026-07-03", "2026-09-07", "2026-11-26", "2026-12-25", "2027-01-01", "2027-01-18", "2027-02-15", "2027-03-26", "2027-05-31", "2027-06-18", "2027-07-05",
           "2027-09-06", "2027-11-25", "2027-12-24"}      # 미국 휴장일(이날은 봉이 비어도 알리지 않음)


# ---------- 계산 ----------
def rsi_list(c):
    """Wilder RSI(14). 앞 14개는 None"""
    out = [None] * len(c)
    if len(c) <= N:
        return out
    up = [max(b - a, 0.0) for a, b in zip(c, c[1:])]
    dn = [max(a - b, 0.0) for a, b in zip(c, c[1:])]
    u, d = sum(up[:N]) / N, sum(dn[:N]) / N
    out[N] = 100 * u / (u + d) if u + d else 50.0
    for i in range(N, len(up)):
        u, d = (u * (N - 1) + up[i]) / N, (d * (N - 1) + dn[i]) / N
        out[i + 1] = 100 * u / (u + d) if u + d else 50.0
    return out


def price_for_rsi(c, target):
    """다음 봉 종가가 얼마면 RSI가 target이 되는지 (지금까지의 종가 c 기준)"""
    up = [max(b - a, 0.0) for a, b in zip(c, c[1:])]
    dn = [max(a - b, 0.0) for a, b in zip(c, c[1:])]
    u, d = sum(up[:N]) / N, sum(dn[:N]) / N
    for i in range(N, len(up)):
        u, d = (u * (N - 1) + up[i]) / N, (d * (N - 1) + dn[i]) / N
    u, d, k = u * (N - 1), d * (N - 1), target / 100
    now = 100 * u / (u + d) if u + d else 50.0
    x = (k * (u + d) - u) / (1 - k) if target >= now else -((u - k * (u + d)) / k)
    return c[-1] + x


def epoch(wall):
    return int(wall.replace(tzinfo=NY).timestamp())


def wall(ts):
    return dt.datetime.fromtimestamp(ts, NY).replace(tzinfo=None)


def slot_of(w):
    return w.replace(hour=w.hour // 4 * 4, minute=0, second=0, microsecond=0)


def slot_kind(s):
    """T = 프리·정규·애프터 봉(평일 4~20시), O = 주간거래 봉(20~4시), None = 주말"""
    if s.weekday() < 5 and 4 <= s.hour < 20:
        return "T"
    if (s.hour == 20 and s.weekday() in (6, 0, 1, 2, 3)) or (s.hour == 0 and s.weekday() < 5):
        return "O"
    return None


def day_closed(s):
    """이 주간거래 봉이 미국 휴장일 것인지 (토스 주간거래도 쉼)"""
    return (s + dt.timedelta(hours=4)).date().isoformat() in HOLIDAY


def avg(pos):
    p = [pos["p1"]] + ([pos["p2"]] if pos.get("p2") else [])
    return len(p) / sum(1 / x for x in p)


def ret(pos, x):
    """정한 돈 전체(1차+추매) 기준 수익률"""
    p = [pos["p1"]] + ([pos["p2"]] if pos.get("p2") else [])
    return sum(0.5 * (x / q - 1 - FEE) for q in p)


def decide(st, bar):
    """끝난 거래 봉 하나에 규칙 적용. bar = dict(s, o, c, r). 신호 이름 또는 None"""
    r, pos = bar["r"], st["pos"]
    if pos is None:
        if r > BUY:
            st["armed"] = True
        if st["armed"] and r <= BUY:
            st["pos"] = dict(p1=bar["c"], r1=r, s1=bar["s"], p2=None, seen=False)
            return "1차"
        return None
    if r >= SELL and bar["c"] / avg(pos) - 1 - FEE > 0:
        return "매도"
    first, pos["seen"] = not pos["seen"], True
    if first:
        if bar["c"] < bar["o"] and r <= ADD and r < pos["r1"] and bar["c"] < pos["p1"]:
            pos["p2"] = bar["c"]
            return "추매"
        return "추매없음"
    return None


def advance(st, m, now):
    """m = 1분봉 [(시작 초, 시가, 종가)] 시간순. now(초)까지 진행하고 사건 목록을 돌려준다"""
    ev, ts = [], [x[0] for x in m]
    s = dt.datetime.fromisoformat(st["next"])
    while True:
        k = slot_kind(s)
        a, b = epoch(s), epoch(s + dt.timedelta(hours=4))
        nxt = s + dt.timedelta(hours=4)
        if a > now:
            break
        if k is None:
            if b > now:
                break
            s = nxt
            continue
        i, j = bisect.bisect_left(ts, a), bisect.bisect_left(ts, b)
        q = m[i:j]
        if k == "O" and q and (day_closed(s) or abs(q[0][1] / st["bars"][-1][2] - 1) > 0.3):
            q = []                                                # 휴장, 또는 두 시장 가격이 크게 어긋남(분할 직후 등)
        if st["pos"] is not None and not st.get("skip"):          # 손절 확인 (끝난 1분봉만)
            for t0, _, c in q:
                if t0 <= st["seen_min"] or t0 + 60 > now:
                    continue
                st["seen_min"] = t0
                if c <= st["pos"]["p1"] * (1 - STOP):
                    ev.append(dict(kind="손절", s=s.isoformat(), t=t0 + 60, x=c, pos=st["pos"], r=None))
                    st["pos"], st["armed"], st["skip"] = None, False, True
                    break
        if now < b + GRACE:
            break
        if (not q or q[-1][0] < b - 180) and now < b + LATE and not (k == "O" and day_closed(s)):
            break
        if not q and k == "O":                                    # 주간거래 가격이 없음: 가격 그대로인 봉
            st["bars"].append([s.isoformat(), st["bars"][-1][2], st["bars"][-1][2], 0])
            if st["pos"] is None and not st["armed"] and rsi_list([x[2] for x in st["bars"]])[-1] > BUY:
                st["armed"] = True
            s = nxt
            st["next"], st["skip"] = s.isoformat(), False
            continue
        if not q:                                                 # 휴장: 봉 자체가 없음
            if s.date().isoformat() not in HOLIDAY:
                ev.append(dict(kind="빈봉", s=s.isoformat(), t=b, x=0.0, pos=st["pos"], r=None))
            s = nxt
            st["next"], st["skip"] = s.isoformat(), False
            continue
        st["bars"].append([s.isoformat(), q[0][1], q[-1][2], 1])
        st["bars"] = st["bars"][-KEEP:]
        r = rsi_list([x[2] for x in st["bars"]])[-1]
        st["seen_min"] = max(st["seen_min"], q[-1][0])
        if not st.get("skip"):
            pos0 = st["pos"]
            kind = decide(st, dict(s=s.isoformat(), o=q[0][1], c=q[-1][2], r=r))
            if kind == "매도":
                ev.append(dict(kind=kind, s=s.isoformat(), t=b, x=q[-1][2], pos=pos0, r=r))
                st["pos"], st["armed"] = None, True
            elif kind:
                ev.append(dict(kind=kind, s=s.isoformat(), t=b, x=q[-1][2], o=q[0][1], pos=dict(st["pos"]), r=r))
        s = nxt
        st["next"], st["skip"] = s.isoformat(), False
    return ev


def preview(st, m, now):
    """봉이 끝나기 10분 안쪽일 때, 지금 가격으로 끝나면 나올 신호"""
    s = dt.datetime.fromisoformat(st["next"])
    k = slot_kind(s)
    if k is None or (k == "O" and day_closed(s)) or st.get("skip"):
        return None
    a, b = epoch(s), epoch(s + dt.timedelta(hours=4))
    if not b - PRE <= now < b or st.get("pre") == s.isoformat():
        return None
    q = [x for x in m if a <= x[0] < b]
    if not q or q[-1][0] < now - 300:
        return None
    c = q[-1][2]
    r = rsi_list([x[2] for x in st["bars"]] + [c])[-1]
    t = json.loads(json.dumps(dict(pos=st["pos"], armed=st["armed"])))
    kind = decide(t, dict(s=s.isoformat(), o=q[0][1], c=c, r=r))
    if kind in ("1차", "추매", "매도"):
        st["pre"] = s.isoformat()
        return dict(kind=kind, x=c, r=r, b=b)
    return None


# ---------- 글 ----------
def kt(ts, date=False):
    k = dt.datetime.fromtimestamp(ts, KST)
    return f"{k.month}/{k.day}({WD[k.weekday()]}) {k:%H:%M}" if date else f"{k:%H:%M}"


def where(ts):
    """봉이 끝난 직후 어디서 거래되는지"""
    return {20: "애프터장이 막 끝났어요. 주간거래에서 주문하세요.", 4: "주간거래가 막 끝났어요. 프리마켓에서 주문하세요."}.get(wall(ts).hour, "")


def text(e, st):
    x, pos = e["x"], e["pos"]
    k = e["kind"]
    if k == "빈봉":
        return f"⚠️ {kt(e['t'], True)}에 끝난 SOXL 봉의 가격 자료가 비어 있어요. 이번 봉은 건너뛰었으니 토스에서 직접 확인하세요."
    if k == "1차":
        L = ["🔴 SOXL 1차 매수 신호", f"봉 종가 ${x:.2f}, RSI {e['r']:.1f}", "", "정한 돈의 절반만 사세요.",
             f"손절 가격: ${pos['p1'] * (1 - STOP):.2f} (-20%)", f"추매 여부는 다음 봉이 끝나는 {next_end(e['t'])}쯤 알려 드려요."]
    elif k == "추매":
        L = ["🔴 SOXL 추매 신호", f"봉 종가 ${x:.2f}, RSI {e['r']:.1f}", "", "나머지 절반을 사세요.",
             f"평단: ${avg(pos):.2f} (1차 ${pos['p1']:.2f})", f"손절 가격: ${pos['p1'] * (1 - STOP):.2f} (그대로)"]
    elif k == "추매없음":
        L = ["⚪ SOXL 추매 없음", f"봉 종가 ${x:.2f}, RSI {e['r']:.1f}", "", "추매하지 말고 절반만 들고 가세요.",
             f"매도: 봉 종가 RSI 40 이상 + 평단 ${avg(pos):.2f}보다 수익", f"손절 가격: ${pos['p1'] * (1 - STOP):.2f}"]
    elif k == "매도":
        L = ["🔵 SOXL 매도 신호", f"봉 종가 ${x:.2f}, RSI {e['r']:.1f}", "", "전부 파세요.",
             f"평단 ${avg(pos):.2f} 대비 {(x / avg(pos) - 1 - FEE) * 100:+.1f}%"]
    else:
        L = ["⛔ SOXL 손절 신호", f"지금 가격 ${x:.2f}", "", "전부 파세요.", f"손절 가격 ${pos['p1'] * (1 - STOP):.2f}에 닿았어요.",
             f"평단 ${avg(pos):.2f} 대비 {(x / avg(pos) - 1 - FEE) * 100:+.1f}%"]
    if k in ("1차", "추매", "매도") and where(e["t"]):
        L.append(where(e["t"]))
    late = int((time.time() if not st.get("sim") else e["t"]) - e["t"]) // 60
    if late >= 15:
        L.append(f"⚠️ {kt(e['t'], True)}에 나온 신호가 늦게 도착했어요. 지금 가격을 꼭 확인하세요.")
    return "\n".join(L)


def next_slot(s):
    """s부터 처음 나오는 거래 봉"""
    while slot_kind(s) is None or (slot_kind(s) == "O" and day_closed(s)) or (slot_kind(s) == "T" and s.date().isoformat() in HOLIDAY):
        s += dt.timedelta(hours=4)
    return s


def next_end(ts):
    """ts 뒤 첫 거래 봉이 끝나는 시각(한국)"""
    return kt(epoch(next_slot(slot_of(wall(ts))) + dt.timedelta(hours=4)), True)


def pre_text(p):
    w = {"1차": "1차 매수", "추매": "추매", "매도": "매도"}[p["kind"]]
    return f"⏰ SOXL {w} 신호가 나올 수 있어요\n{kt(p['b'])}에 봉이 끝나요. 지금 ${p['x']:.2f}, RSI {p['r']:.1f}\n확정되면 다시 알려 드려요."


def status_text(st):
    c = [b[2] for b in st["bars"]]
    r, pos = rsi_list(c)[-1], st["pos"]
    L = ["✅ SOXL 신호 봇이 켜졌어요", f"마지막 봉 종가 ${c[-1]:.2f}, RSI {r:.1f}"]
    if pos:
        L += ["", f"신호 기준으로 보유 중: 평단 ${avg(pos):.2f}", f"손절 가격 ${pos['p1'] * (1 - STOP):.2f}",
              "이 신호로 사지 않으셨다면 다음 1차 매수 신호부터 따라 하세요."]
    else:
        n = next_slot(dt.datetime.fromisoformat(st["next"]))
        L += ["", "지금은 살 자리가 아니에요.",
              f"{kt(epoch(n + dt.timedelta(hours=4)), True)}에 끝나는 봉이 ${price_for_rsi(c, BUY):.2f} 이하면 1차 매수 신호가 나와요."]
    L += ["", "RSI는 토스와 같은 방식이에요. 소수점은 조금 다를 수 있어요.", "주문은 직접 하셔야 해요."]
    return "\n".join(L)


# ---------- 입출력 ----------
def fetch(since=None):
    """야후 1분봉 최근 5일(프리·애프터 포함). since(초)가 그보다 앞이면 5분봉 60일로 앞을 채운다"""
    m = pull("1m", "5d")
    if since and m and since < m[0][0]:
        m = [x for x in pull("5m", "60d") if x[0] < m[0][0]] + m
    return m


def perp(since):
    """바이낸스 SOXLUSDT 1분봉 중 주간거래 시간(뉴욕 20~4시)만"""
    a, out = int(max(since, time.time() - 60 * 86400)) * 1000, []
    for _ in range(60):
        u = f"https://fapi.binance.com/fapi/v1/klines?symbol=SOXLUSDT&interval=1m&limit=1500&startTime={a}"
        with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=15) as f:
            r = json.load(f)
        out += [(x[0] // 1000, float(x[1]), float(x[4])) for x in r]
        if len(r) < 1500:
            break
        a = r[-1][0] + 60000
    return [x for x in out if slot_kind(slot_of(wall(x[0]))) == "O"]


def pull(iv, rng):
    err = None
    for host in ("query1", "query2"):
        try:
            u = f"https://{host}.finance.yahoo.com/v8/finance/chart/SOXL?interval={iv}&range={rng}&includePrePost=true"
            with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": "Mozilla/5.0"}), timeout=20) as f:
                r = json.load(f)["chart"]["result"][0]
            q = r["indicators"]["quote"][0]
            return clean([(int(t) // 60 * 60, o if o is not None else c, c) for t, o, c in zip(r["timestamp"], q["open"], q["close"]) if c])
        except Exception as e:  # noqa: BLE001
            err = e
    raise err


def clean(m):
    out = {}
    for t, o, c in m:
        w = wall(t)
        if w.weekday() < 5 and 4 <= w.hour < 20:
            out[t] = (t, float(o), float(c))
    return [out[k] for k in sorted(out)]


def load():
    for p in (STATE, SEED):
        if os.path.exists(p):
            with open(p, encoding="utf-8") as f:
                st = json.load(f)
            st["fresh"] = p == SEED
            return st
    raise SystemExit("시작 자료(soxl_seed.json)가 없어요")


def save(st):
    tmp = STATE + ".tmp"
    with open(tmp, "w", encoding="utf-8") as f:
        json.dump(st, f, ensure_ascii=False)
    os.replace(tmp, STATE)


def send(msg):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        print(msg + "\n")
        return
    d = urllib.parse.urlencode(dict(chat_id=chat, text=msg)).encode()
    with urllib.request.urlopen(f"https://api.telegram.org/bot{tok}/sendMessage", data=d, timeout=20) as r:
        if not json.load(r).get("ok"):
            raise RuntimeError("텔레그램 응답 오류")


def split_fix(st, m):
    """액면분할·병합이면 저장된 가격을 새 기준으로 바꾼다. 바뀌면 배수, 아니면 None"""
    old = {b[0]: b[2] for b in st["bars"] if b[3]}
    q = {}
    for t, _, c in m:
        if slot_kind(slot_of(wall(t))) == "T":
            q[slot_of(wall(t)).isoformat()] = c
    f = sorted(q[k] / old[k] for k in q if k in old and k < st["next"])
    if len(f) < 3:
        return None
    x = f[len(f) // 2]
    if 0.7 < x < 1.4 or f[-1] / f[0] > 1.1:
        return None
    for b in st["bars"]:
        b[1], b[2] = b[1] * x, b[2] * x
    if st["pos"]:
        st["pos"]["p1"] *= x
        st["pos"]["p2"] = st["pos"]["p2"] * x if st["pos"]["p2"] else None
    return x


def tick(st, m, now):
    """한 번 실행: 보낼 글 목록"""
    out = []
    x = split_fix(st, m)
    if x:
        out.append(f"ℹ️ SOXL 주식 수가 바뀌어(분할·병합) 저장된 가격에 {x:.3g}배를 곱했어요.")
    for e in advance(st, m, now):
        st["log"] = (st.get("log") or [])[-60:] + [[e["kind"], e["s"], round(e["x"], 4)]]
        out.append(text(e, st))
    p = preview(st, m, now)
    if p:
        out.append(pre_text(p))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--hello", action="store_true", help="켜졌다는 글과 지금 상태 보내기")
    a = ap.parse_args()
    st, now = load(), time.time()
    fresh = st.pop("fresh", False)
    try:
        m = fetch(epoch(dt.datetime.fromisoformat(st["next"])))
        st["fail"], st["fail_sent"], ok = 0, False, True
    except Exception as e:  # noqa: BLE001
        st["fail"], ok = st.get("fail", 0) + 1, False
        print("가격 받기 실패", repr(e)[:200])
        if st["fail"] >= 30 and not st.get("fail_sent") and slot_kind(slot_of(wall(now))) == "T":
            st["fail_sent"] = True
            st.setdefault("outbox", []).append("⚠️ SOXL 가격을 30분째 못 받고 있어요. 신호가 늦을 수 있으니 토스에서 직접 확인하세요.")
    if ok:
        try:
            m = sorted(m + perp(epoch(dt.datetime.fromisoformat(st["next"]))))
            st["pfail"], st["pfail_sent"] = 0, False
        except Exception as e:  # noqa: BLE001
            st["pfail"] = st.get("pfail", 0) + 1
            print("주간거래 가격 받기 실패", repr(e)[:200])
            s = slot_of(wall(now))
            if (a.hello or st["pfail"] >= 30) and not st.get("pfail_sent") and (a.hello or slot_kind(s) == "O" and not day_closed(s)):
                st["pfail_sent"] = True
                st.setdefault("outbox", []).append("⚠️ 주간거래 시간 가격(바이낸스)을 못 받고 있어요. 그동안은 RSI가 토스와 다를 수 있고 낮에는 알림이 안 와요.")
        msgs = tick(st, m, now)
        if fresh:                       # 처음 켤 때 지난 신호는 보내지 않음
            msgs = []
        st.setdefault("outbox", []).extend(msgs)
    if a.hello:
        st.setdefault("outbox", []).append(status_text(st))
    save(st)
    while st.get("outbox"):
        send(st["outbox"][0])           # 실패하면 그대로 남아 다음 분에 다시 보냄
        st["outbox"].pop(0)
        save(st)


if __name__ == "__main__":
    sys.exit(main())
