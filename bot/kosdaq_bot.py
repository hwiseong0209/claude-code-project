#!/usr/bin/env python3
"""코코레(KODEX 코스닥150레버리지 233740) RSI 알림 — 평일 한국시간 15:00 예고 · 15:15 최종
텔레그램으로 보내기만 함(명령은 안 받음 → 나스닥 감시 봇과 안 겹침). 주문은 사용자가 직접(원화 계좌).

규칙 (사용자 방식 B, 토스 RSI(14,9)의 RSI 선 = 와일더 RSI14, 종가 기준)
  - 보유 없음 + 오늘 종가 RSI ≤ 30          → 원화 계좌 50% 매수
  - 어제 첫 매수 + 오늘 종가 RSI ≤ 30        → 나머지 50% 추가 매수
  - 보유 중 + 오늘 종가 RSI > 30             → 전량 매도
'오늘 종가 RSI ≤ 30' 은 '오늘 종가 ≤ 기준가' 와 같음. 기준가는 어제까지 값만으로 정해짐
→ 15:20~15:30 동시호가에 기준가로 지정가 주문을 걸면 규칙 그대로 체결(미국 LOC와 같은 원리).

시세: 야후 233740.KS 일봉. 빈 날은 KODEX 코스닥150(229200)×2, 그것도 없으면 코스닥지수(^KQ11)×2로 메움.
사용: python kosdaq_bot.py            (시각 보고 15:00 예고 / 15:15 최종 자동 선택)
      python kosdaq_bot.py --now      (지금 상태 바로 보내기: 설치 확인용, 휴장일엔 마지막 종가 기준)
      python kosdaq_bot.py --dry      (텔레그램 대신 화면 출력)
"""
import argparse
import datetime as dt
import json
import math
import os
import sys
import time
import urllib.parse
import urllib.request
from zoneinfo import ZoneInfo

import pandas as pd

KST = ZoneInfo("Asia/Seoul")
TICKER, BASE1X, INDEX = "233740.KS", "229200.KS", "^KQ11"
NAME = "코코레"
START = "2015-12-17"            # 233740 상장 후 첫 정상 시세
THR = 30.0                      # RSI 문턱
N = 14                          # 와일더 RSI 기간
SIG = 9                         # 토스 신호선 = RSI 9일 단순평균
NEAR = 0.05                     # 현재가가 기준가 +5% 안쪽이면 '근접'
HOME = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HOME, "kosdaq_state.json")
RULE_TXT = "규칙: RSI(14) 30 이하 종가 50% → 다음 날도 30 이하면 50% 추가 → 30 넘는 첫 종가 전량 매도"


# ------------------------------------------------------------------ 데이터
def http_json(url, tries=4):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(4 * (i + 1))
    raise RuntimeError(f"시세 요청 실패 {url.split('?')[0]}: {last!r}")


def yahoo(t, loader=None):
    """일봉 종가(빈 값 그대로 둠, 날짜는 한국 날짜) + 메타"""
    if loader:
        j = loader(t)
    else:
        p1 = int(dt.datetime(2015, 12, 1, tzinfo=KST).timestamp())
        p2 = int(time.time()) + 86400
        j = http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}"
                      f"?period1={p1}&period2={p2}&interval=1d")
    r = j["chart"]["result"][0]
    ix = pd.to_datetime(pd.to_datetime(r.get("timestamp") or [], unit="s", utc=True).tz_convert(KST).date)
    c = pd.Series(r["indicators"]["quote"][0].get("close") or [], index=ix, dtype=float)
    c = c[~c.index.duplicated(keep="last")]
    return c, r.get("meta", {})


def fill(L, B, K):
    """233740 빈 날(값 없음·0 이하) → 전날 값 × (1 + 2 × 229200 하루 변화), 없으면 ^KQ11 로"""
    L = L[L.index >= START].copy()
    b, k = B.where(B > 0), K.where(K > 0)
    holes = L.index[L.isna() | (L <= 0)]
    for t in holes:
        i = L.index.get_loc(t)
        if i == 0:
            continue
        p = L.index[i - 1]
        for ref in (b, k):
            if t in ref.index and p in ref.index and pd.notna(ref[t]) and pd.notna(ref[p]):
                L[t] = L[p] * (1 + 2 * (ref[t] / ref[p] - 1))
                break
    return L


# ------------------------------------------------------------------ RSI
def wilder(c):
    """토스 RSI(14) = 와일더(ewm α=1/14). 반환: RSI, 마지막 평균 상승폭·하락폭"""
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / N, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / N, adjust=False).mean()
    return 100 - 100 / (1 + up / dn), float(up.iloc[-1]), float(dn.iloc[-1])


def rsi_at(up, dn, prev, price):
    a = 1 / N
    dd = price - prev
    u = (1 - a) * up + a * max(dd, 0.0)
    w = (1 - a) * dn + a * max(-dd, 0.0)
    return 100.0 if w == 0 else 100 - 100 / (1 + u / w)


def threshold(up, dn, prev, thr=THR):
    """오늘 종가 RSI가 정확히 thr 이 되는 가격 (이 가격 이하면 RSI ≤ thr)"""
    a, rs = 1 / N, thr / (100 - thr)
    drop = ((1 - a) * up / rs - (1 - a) * dn) / a          # 내릴 때: 필요한 하락폭
    if drop >= 0:
        return prev - drop
    rise = (rs * (1 - a) * dn - (1 - a) * up) / a           # 오를 때도 RSI ≤ thr 인 상승폭
    return prev + rise


def tick(p):
    return 1 if p < 2000 else 5                              # ETF 호가 단위


def buy_limit(x):
    t = tick(x)
    return math.floor(x / t + 1e-9) * t                      # 종가 ≤ 이 값 ⇔ 종가 ≤ 기준가


def sell_limit(x):
    return buy_limit(x) + tick(x)                            # 종가 ≥ 이 값 ⇔ 종가 > 기준가


# ------------------------------------------------------------------ 규칙(상태 기계)
def step(pos, r):
    """pos: 0(없음) / 0.5(어제 첫 매수) / 1(전부). r: 오늘 종가 RSI. 반환 (할 일, 새 pos)"""
    if pos == 0:
        return ("매수", 0.5) if r <= THR else ("없음", 0)
    if r > THR:
        return "매도", 0
    if pos == 0.5:
        return "추가", 1.0
    return "보유", 1.0


def replay(c, R, start=20):
    """닫힌 종가로 규칙을 처음부터 돌림 → 거래 목록 + 지금 상태 (리서치 kq/rule2.py run2 B와 같은 규칙)"""
    pos, buys, T = 0, [], []
    for i in range(start, len(c)):
        act, new = step(pos, R.iloc[i])
        if act in ("매수", "추가"):
            buys.append((c.index[i], float(c.iloc[i]), 0.5))
        elif act == "매도":
            T.append(dict(buy=buys[0][0], sell=c.index[i], avg=avg_px(buys), px=float(c.iloc[i]),
                          w=sum(w for _, _, w in buys), days=len(c.loc[buys[0][0]:c.index[i]]) - 1))
            buys = []
        pos = new
    return T, pos, buys


def avg_px(buys):
    return sum(w for _, _, w in buys) / sum(w / p for _, p, w in buys)


# ------------------------------------------------------------------ 오늘 판단
def evaluate(c_hist, today, price):
    """c_hist: 어제까지 닫힌 종가, price: 오늘 현재가(=마감 가정). 반환 dict"""
    R, up, dn = wilder(c_hist)
    prev = float(c_hist.iloc[-1])
    T, pos, buys = replay(c_hist, R)
    x = threshold(up, dn, prev)
    r_now = rsi_at(up, dn, prev, price)
    sig_now = (R.iloc[-(SIG - 1):].sum() + r_now) / SIG
    act, new = step(pos, r_now)
    return dict(date=today, prev=prev, prev_date=c_hist.index[-1], price=price, chg=price / prev - 1,
                x=x, bl=buy_limit(x), sl=sell_limit(x), r=r_now, sig=sig_now, r_prev=float(R.iloc[-1]),
                pos=pos, buys=buys, act=act, last_trade=T[-1] if T else None)


def won(x):
    return f"{x:,.0f}원"


def pct(x):
    return f"{x * 100:+.1f}%"


def hold_line(e):
    if not e["pos"]:
        return "보유 없음(규칙 기준)"
    a = avg_px(e["buys"])
    ds = "·".join(f"{d:%m/%d}" for d, _, _ in e["buys"])
    return f"보유 {e['pos'] * 100:.0f}% (평단 {won(a)}, {ds} 매수) · 지금 {pct(e['price'] / a - 1)}"


def orders(e):
    """동시호가 지정가 주문 줄 (규칙과 똑같이 체결되는 주문)"""
    bl, sl = e["bl"], e["sl"]
    if e["pos"] == 0:
        return [f"매수 50%: 지정가 {won(bl)} → 종가 {won(bl)} 이하일 때만 체결 (= RSI 30 이하)"]
    if e["pos"] == 0.5:
        return [f"① 추가 매수 50%: 지정가 {won(bl)} → 종가 {won(bl)} 이하일 때만 체결",
                f"② 전량 매도: 지정가 {won(sl)} → 종가 {won(sl)} 이상일 때만 체결",
                "   (둘 중 하나만 체결됨)"]
    return [f"전량 매도: 지정가 {won(sl)} → 종가 {won(sl)} 이상일 때만 체결 (= RSI 30 초과)"]


def x_line(e):
    """기준가 줄. bl = 호가 단위로 내린 기준가(이 값 이하 마감 ⇔ RSI ≤ 30)"""
    if e["x"] <= 0:
        return "기준가 없음: 어떤 종가든 RSI 30 초과"
    if e["bl"] >= e["price"]:
        return f"기준가 {won(e['bl'])}: 지금 가격 그대로면 RSI 30 이하"
    return f"기준가 {won(e['bl'])} (지금보다 {pct(e['bl'] / e['price'] - 1)}): 종가가 이 값 이하면 RSI 30 이하"


def message(e, kind, src):
    hm = {"pre": "15:00 예고", "final": "15:15 최종"}[kind]
    L = [f"🇰🇷 {NAME} {hm} ({e['date']:%m/%d})",
         f"지금 {won(e['price'])} ({pct(e['chg'])}) → 이 가격 마감 시 RSI {e['r']:.1f} / 신호선 {e['sig']:.1f}  [{src}]",
         x_line(e), hold_line(e)]
    if e["pos"] == 0 and e["price"] > e["x"] * (1 + NEAR):
        L.append("→ 신호 없음")
        return "\n".join(L)
    exp = {"매수": "50% 매수", "추가": "50% 추가 매수", "매도": "전량 매도", "보유": "계속 보유", "없음": "신호 없음"}[e["act"]]
    L += ["", f"지금 가격으로 마감하면 → {exp}", "15:20~15:30 동시호가에 걸 주문 (원화 계좌 · 15:20 전에 걸면 바로 체결되니 주의):"]
    L += ["  " + s for s in orders(e)]
    L.append(RULE_TXT)
    return "\n".join(L)


def next_view(c, label="다음 거래일"):
    """장 마감 후·휴장일: 마지막 종가까지로 다음 거래일 기준가·규칙 보유"""
    R, up, dn = wilder(c)
    T, pos, buys = replay(c, R)
    prev = float(c.iloc[-1])
    x = threshold(up, dn, prev)
    return dict(date=c.index[-1], prev=prev, price=prev, chg=prev / float(c.iloc[-2]) - 1, x=x, bl=buy_limit(x), sl=sell_limit(x),
                r=float(R.iloc[-1]), sig=float(R.iloc[-SIG:].mean()), pos=pos, buys=buys, last_trade=T[-1] if T else None, label=label)


def message_now(v):
    L = [f"🇰🇷 {NAME} 알림 봇 — 지금 상태",
         f"{v['date']:%m/%d} 종가 {won(v['prev'])} ({pct(v['chg'])}) → RSI {v['r']:.1f} / 신호선 {v['sig']:.1f} (토스 RSI(14,9)와 같은 식)",
         hold_line(v)]
    if v["x"] <= 0:
        L.append(f"{v['label']} 기준가 없음: 어떤 종가든 RSI 30 초과")
    else:
        L.append(f"{v['label']} 기준가 {won(v['bl'])} ({pct(v['bl'] / v['prev'] - 1)}): 종가가 이 값 이하면 RSI 30 이하")
    t = v["last_trade"]
    if t:
        L.append(f"마지막 신호: {t['buy']:%Y-%m-%d} 매수 → {t['sell']:%m-%d} 매도 {pct(t['px'] / t['avg'] - 1)}")
    L += ["알림: 평일 15:00 예고(매일) · 15:15 최종(보유 중이거나 기준가 +5% 안쪽일 때만)", RULE_TXT]
    return "\n".join(L)


# ------------------------------------------------------------------ 텔레그램·상태
def send(text, dry):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if dry or not tok or not chat:
        print(text)
        return
    data = urllib.parse.urlencode({"chat_id": chat, "text": text}).encode()
    for i in range(3):
        try:
            urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data), timeout=30)
            return
        except Exception as e:  # noqa: BLE001
            print("텔레그램 실패", e)
            time.sleep(5)


def load_state():
    try:
        return json.load(open(STATE))
    except Exception:  # noqa: BLE001
        return {}


def save_state(s):
    tmp = STATE + ".tmp"
    json.dump(s, open(tmp, "w"), ensure_ascii=False, indent=1, default=str)
    os.replace(tmp, STATE)


def build(now, kind, loader=None):
    """시세 받아 오늘 판단. 반환 (e, src) 또는 (None, 사유)"""
    L, meta = yahoo(TICKER, loader)
    B, mb = yahoo(BASE1X, loader)
    K, _ = yahoo(INDEX, loader)
    c = fill(L, B, K)
    today = pd.Timestamp(now.date())
    mt = meta.get("regularMarketTime")
    live_day = dt.datetime.fromtimestamp(mt, KST).date() if mt else None
    if kind == "now":                                # 설치 확인용: 닫힌 종가로 기준가 보여줌
        cc = c.dropna()
        if live_day == now.date() and now.hour * 60 + now.minute < 15 * 60 + 31:
            return next_view(cc[cc.index < today], "오늘"), "종가"
        return next_view(cc, "다음 거래일"), "종가"
    if live_day == now.date():                       # 오늘 장이 열림
        hist = c[c.index < today].dropna()
        px, src = meta.get("regularMarketPrice"), f"야후 {dt.datetime.fromtimestamp(mt, KST):%H:%M} 시세"
        if not px or px <= 0:                        # 현재가 없으면 229200 × 2 로 추정
            bp, bprev = mb.get("regularMarketPrice"), B[B.index < today].dropna()
            if not bp or bprev.empty:
                raise RuntimeError("오늘 현재가를 못 받음")
            px, src = float(hist.iloc[-1]) * (1 + 2 * (bp / bprev.iloc[-1] - 1)), "229200×2 추정"
        return evaluate(hist, today, float(px)), src
    if kind == "pre":                                # 휴장이거나 야후 시세 끊김 → 알려만 줌
        cc = c.dropna()
        return next_view(cc[cc.index < today], "오늘"), "시세없음"
    return None, f"휴장 또는 시세 없음 (야후 마지막 시세 {live_day})"


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--now", action="store_true")
    ap.add_argument("--dry", action="store_true")
    ap.add_argument("--kind", choices=("pre", "final"))
    a = ap.parse_args(argv)
    now = dt.datetime.now(KST)
    if a.now:
        kind = "now"
    elif a.kind:
        kind = a.kind
    else:
        m = now.hour * 60 + now.minute
        if not (14 * 60 + 50 <= m <= 15 * 60 + 25):
            print("알림 시각 아님", now)
            return
        kind = "pre" if m < 15 * 60 + 10 else "final"
    st = load_state()
    key = f"{now:%Y-%m-%d} {kind}"
    if kind != "now" and key in st.get("sent", []):
        print("이미 보냄", key)
        return
    try:
        e, src = build(now, kind)
    except Exception as ex:  # noqa: BLE001
        send(f"⚠️ {NAME} 알림 실패: {ex}", a.dry)
        raise
    if e is None:
        print(src)
        return
    if kind == "now":
        send(message_now(e), a.dry)
        return
    if src == "시세없음":
        x = f"오늘 기준가 {won(e['bl'])} ({pct(e['bl'] / e['prev'] - 1)})" if e["x"] > 0 else "오늘 기준가 없음"
        send(f"🇰🇷 {NAME} 15:00: 야후에 오늘 시세가 없음 — 휴장이면 무시\n"
             f"장이 열렸다면 {x}: 토스 현재가로 비교 · {hold_line(e)}", a.dry)
        st["sent"] = (st.get("sent", []) + [key])[-40:]
        if not a.dry:
            save_state(st)
        return
    if kind == "final" and e["pos"] == 0 and e["price"] > e["x"] * (1 + NEAR):
        print("15:15 생략(보유 없음·기준가와 멂)", round(e["price"]), round(e["x"]))
    else:
        send(message(e, kind, src), a.dry)
    if kind != "now" and not a.dry:
        st["sent"] = (st.get("sent", []) + [key])[-40:]
        st["last"] = dict(key=key, price=e["price"], x=e["x"], r=e["r"], pos=e["pos"], act=e["act"])
        save_state(st)


if __name__ == "__main__":
    sys.exit(main())
