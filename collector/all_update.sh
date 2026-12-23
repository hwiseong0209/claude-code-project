#!/usr/bin/env bash
# 전체 업데이트 (오라클 클라우드 셸에서):  bash all_update.sh
#  1) 가상 매매 봇 v2: 메이저 4개(BTC·ETH·XRP·SOL), 위험 1%, 월요일 주간 요약  (기존 26개 기록은 보관 후 새로 시작)
#  2) 꼬리 잡기 실시간 가상 매매 설치 (24시간, 매일 09:15 텔레그램 요약)
# 텔레그램 설정은 기존 것을 그대로 사용 (토큰 다시 입력 필요 없음)
set -euo pipefail
NAME=liq-collector
KEY=~/.ssh/liq
[ -f "$KEY" ] || { echo "접속 키(~/.ssh/liq)가 없어요."; exit 1; }
echo "[1/4] 서버 찾기"
T="${OCI_TENANCY:-$(grep -m1 '^tenancy' ~/.oci/config 2>/dev/null | cut -d= -f2 | tr -d ' ')}"
INST=$(oci compute instance list --compartment-id "$T" --display-name "$NAME" --lifecycle-state RUNNING --query 'data[0].id' --raw-output)
IP=$(oci compute instance list-vnics --instance-id "$INST" --query 'data[0]."public-ip"' --raw-output)
echo "  서버 IP: $IP"
SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o BatchMode=yes ubuntu@$IP"

echo "[2/4] 가상 매매 봇 v2 업데이트 (기존 기록 보관)"
F1=$(mktemp)
cat > "$F1" <<'PAPERBOT_V2_EOF'
#!/usr/bin/env python3
"""가상 매매 봇 — 1,000만원 x 3개 구성 비교 (실제 주문 없음).

  A: 터틀 혼합 50% + 펀딩비 차익 50%   (각 500만원, 따로 굴림)
  B: 터틀 혼합 100%
  C: 펀딩비 차익 100%

터틀 혼합 (v2: 메이저 4개 BTC·ETH·XRP·SOL): 10/15/20/30/40/55일 돌파 6개를 같은 비중으로 섞음. 각 거래 1회 위험 1%(2xATR 손절),
          코인별 레버리지 한도 BTC·ETH 10배 / 나머지 5배, 계좌 전체 노출 3배 이하.
펀딩비 차익: BTC·ETH 현물 롱 + 선물 숏(같은 수량), 펀딩비 수령. 자본 1.5배 필요.
매일 UTC 00:10(한국 09:10) 실행: 어제까지 마감된 일봉으로 신호 -> 오늘 일봉 시가로 가상 체결.
비용: 매매 0.07%(수수료+슬리피지), 실제 펀딩비 반영.
"""
import argparse
import datetime as dt
import json
import os
import time
import urllib.parse
import urllib.request

import numpy as np
import pandas as pd

HOME = os.path.dirname(os.path.abspath(__file__))
STATE = os.path.join(HOME, "state.json")
LOG = os.path.join(HOME, "daily_log.csv")
START_KRW = 10_000_000
COST, ARB_COST, ARB_CAPITAL = 0.0007, 0.0017, 1.5
LOOKBACKS, RISK, GROSS = [10, 15, 20, 30, 40, 55], 0.01, 3.0
CAP10 = {"BTC", "ETH"}
UNIVERSE = ["BTC", "ETH", "XRP", "SOL"]
VERSION = "v2 메이저4·위험1%"
# 백테스트(2019.10~2026.10) 기준 기대치: (연수익, 최대낙폭) — 주간 요약에서 비교용
EXPECT = dict(A=(12.3, -12), B=(15.2, -25), C=(2.5, -1))
ARB = ["BTC", "ETH"]


# ------------------------------------------------------------------ 데이터 (실시간: 바이낸스 공개 API)
def http_json(url, tries=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "paperbot"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 * (i + 1))
    raise RuntimeError(f"요청 실패: {url.split('?')[0]} ({last!r})")


class LiveSource:
    F = "https://fapi.binance.com"
    S = "https://api.binance.com"

    def tradable(self):
        info = http_json(self.F + "/fapi/v1/exchangeInfo")
        ok = {x["baseAsset"] for x in info["symbols"]
              if x["status"] == "TRADING" and x["contractType"] == "PERPETUAL" and x["quoteAsset"] == "USDT"}
        return [s for s in UNIVERSE if s in ok]

    def fut_daily(self, sym, upto):
        """upto(UTC 날짜)까지의 일봉. 마지막 행 = upto 당일(시가만 확정)."""
        rows = http_json(f"{self.F}/fapi/v1/klines?symbol={sym}USDT&interval=1d&limit=400")
        df = pd.DataFrame([r[:5] for r in rows], columns=["t", "open", "high", "low", "close"]).astype(float)
        df.index = pd.to_datetime(df.t, unit="ms", utc=True).dt.date
        return df.drop(columns="t")[lambda d: d.index <= upto]

    def spot_open(self, sym, day):
        rows = http_json(f"{self.S}/api/v3/klines?symbol={sym}USDT&interval=1d&limit=10")
        m = {pd.to_datetime(r[0], unit="ms", utc=True).date(): float(r[1]) for r in rows}
        return m.get(day, np.nan)

    def funding_sum(self, sym, d0, d1):
        a = int(pd.Timestamp(d0, tz="UTC").timestamp() * 1000)
        b = int(pd.Timestamp(d1, tz="UTC").timestamp() * 1000) - 1
        rows = http_json(f"{self.F}/fapi/v1/fundingRate?symbol={sym}USDT&startTime={a}&endTime={b}&limit=1000")
        return float(sum(float(r["fundingRate"]) for r in rows))


# ------------------------------------------------------------------ 전략
def atr(H, L, C, n=20):
    pc = C.shift(1)
    tr = pd.concat([H - L, (H - pc).abs(), (L - pc).abs()]).groupby(level=0).max()
    return tr.rolling(n).mean()


def turtle_paths(H, L, C, N, risk):
    """코인별 (방향, 비중) 경로. t일 종가 기준 결정 -> t+1일 시가부터 보유."""
    up, dn = H.rolling(N).max().shift(1), L.rolling(N).min().shift(1)
    xu, xd = H.rolling(N // 2).max().shift(1), L.rolling(N // 2).min().shift(1)
    a = atr(H, L, C)
    W, D = pd.DataFrame(0.0, index=C.index, columns=C.columns), pd.DataFrame(0, index=C.index, columns=C.columns)
    for s in C.columns:
        c, u, d_, eu, ed, at = (x[s].to_numpy() for x in (C, up, dn, xu, xd, a))
        cur, stop, w = 0, np.nan, 0.0
        for i in range(len(c)):
            if np.isnan(c[i]) or np.isnan(u[i]) or np.isnan(at[i]) or at[i] <= 0:
                cur, w = 0, 0.0
            else:
                if cur == 1 and (c[i] < ed[i] or c[i] < stop):
                    cur, w = 0, 0.0
                elif cur == -1 and (c[i] > eu[i] or c[i] > stop):
                    cur, w = 0, 0.0
                if cur == 0:
                    if c[i] > u[i]:
                        cur, stop = 1, c[i] - 2 * at[i]
                    elif c[i] < d_[i]:
                        cur, stop = -1, c[i] + 2 * at[i]
                    if cur:
                        w = risk / (2 * at[i] / c[i])
            W.iat[i, W.columns.get_loc(s)] = cur * w
            D.iat[i, D.columns.get_loc(s)] = cur
    return W, D


def target_weights(panel):
    """panel: dict sym -> 일봉(어제까지 마감분). 반환: 블렌드 비중, 서브전략 방향."""
    H = pd.DataFrame({s: d.high for s, d in panel.items()})
    L = pd.DataFrame({s: d.low for s, d in panel.items()})
    C = pd.DataFrame({s: d.close for s, d in panel.items()})
    ws, subs = [], {}
    for N in LOOKBACKS:
        W, D = turtle_paths(H, L, C, N, RISK)
        ws.append(W.iloc[-1])
        for s in C.columns:
            subs[f"{s}|{N}"] = int(D[s].iloc[-1])
    w = pd.concat(ws, axis=1).mean(axis=1).fillna(0)
    capv = pd.Series({s: (10 if s in CAP10 else 5) for s in w.index})
    w = w.clip(-capv, capv)
    g = w.abs().sum()
    if g > GROSS:
        w *= GROSS / g
    return {k: float(v) for k, v in w.items() if abs(v) > 1e-9}, subs


# ------------------------------------------------------------------ 상태/하루 처리
def load_state():
    if os.path.exists(STATE):
        return json.load(open(STATE))
    return None


def save_state(st):
    tmp = STATE + ".tmp"
    json.dump(st, open(tmp, "w"), ensure_ascii=False, indent=1)
    os.replace(tmp, STATE)


def step(src, st, day, syms):
    """day(UTC) 시가 시점 처리: 어제 시가->오늘 시가 손익 정산, 새 비중으로 리밸런싱."""
    prev = dt.date.fromisoformat(st["last_date"]) if st else None
    panel_all = {s: src.fut_daily(s, day) for s in syms}
    opens = {s: d.open.get(day, np.nan) for s, d in panel_all.items()}
    closed = {s: d[d.index < day] for s, d in panel_all.items() if len(d[d.index < day]) >= 60}
    new_w, subs = target_weights(closed)
    new_w = {s: w for s, w in new_w.items() if not np.isnan(opens.get(s, np.nan))}
    rec = dict(date=day.isoformat())
    if st is None:   # 첫날: 진입만
        st = dict(start_date=day.isoformat(), turtle_idx=1.0, arb_idx=1.0 - ARB_COST / ARB_CAPITAL,
                  peak=dict(A=1.0, B=1.0, C=1.0), mdd=dict(A=0.0, B=0.0, C=0.0), w={}, opens=opens, subs={},
                  trades=[], arb_prev={})
        turn = sum(abs(v) for v in new_w.values())
        st["turtle_idx"] *= 1 - turn * COST
        rec.update(turtle_ret=-turn * COST, arb_ret=-ARB_COST / ARB_CAPITAL, funding_ann=np.nan)
    else:
        # 1) 터틀: 어제 시가 -> 오늘 시가
        pnl, fund_cost = 0.0, 0.0
        for s, w in st["w"].items():
            o0, o1 = st["opens"].get(s), opens.get(s)
            if o0 and o1 and not np.isnan(o1):
                pnl += w * (o1 / o0 - 1)
                fund_cost += w * src.funding_sum(s, prev, day)
        turn = sum(abs(new_w.get(s, 0) - st["w"].get(s, 0)) for s in set(new_w) | set(st["w"]))
        t_ret = pnl - fund_cost - turn * COST
        st["turtle_idx"] *= 1 + t_ret
        # 2) 펀딩비 차익: 받은 펀딩비 + (현물 수익 - 선물 수익)
        a_rets, f_list = [], []
        for s in ARB:
            f = src.funding_sum(s, prev, day)
            sp0, sp1 = st["arb_prev"].get(s, [np.nan, np.nan])[0], src.spot_open(s, day)
            fu0, fu1 = st["opens"].get(s), opens.get(s)
            basis = (sp1 / sp0 - 1) - (fu1 / fu0 - 1) if sp0 and fu0 and not np.isnan(sp0) else 0.0
            a_rets.append((f + basis) / ARB_CAPITAL)
            f_list.append(f)
        a_ret = float(np.mean(a_rets))
        st["arb_idx"] *= 1 + a_ret
        rec.update(turtle_ret=t_ret, arb_ret=a_ret, funding_ann=float(np.mean(f_list)) * 365 * 100)
        # 3) 터틀 서브전략 거래 종료 기록 (1배 기준 손익)
        for key, d_new in subs.items():
            old = st["subs"].get(key)
            if old and old["dir"] != 0 and old["dir"] != d_new:
                s = key.split("|")[0]
                if opens.get(s) and not np.isnan(opens[s]):
                    r = old["dir"] * (opens[s] / old["entry"] - 1) - 2 * COST
                    st["trades"].append(dict(key=key, dir=old["dir"], entry_date=old["date"], exit_date=day.isoformat(), ret=r))
    # 서브전략 상태 갱신
    newsubs = {}
    for key, d_new in subs.items():
        s = key.split("|")[0]
        old = st["subs"].get(key)
        if d_new != 0 and (not old or old["dir"] != d_new):
            newsubs[key] = dict(dir=d_new, entry=opens.get(s), date=day.isoformat())
        elif d_new != 0:
            newsubs[key] = old
    st["subs"] = newsubs
    st["w"], st["opens"], st["last_date"] = new_w, {k: (None if np.isnan(v) else v) for k, v in opens.items()}, day.isoformat()
    st["arb_prev"] = {s: [src.spot_open(s, day)] for s in ARB}
    # 포트폴리오 평가
    vals = dict(A=0.5 * st["turtle_idx"] + 0.5 * st["arb_idx"], B=st["turtle_idx"], C=st["arb_idx"])
    for k, v in vals.items():
        st["peak"][k] = max(st["peak"][k], v)
        st["mdd"][k] = min(st["mdd"][k], v / st["peak"][k] - 1)
    rec.update({k: round(v * START_KRW) for k, v in vals.items()}, gross=sum(abs(x) for x in new_w.values()))
    new = not os.path.exists(LOG)
    pd.DataFrame([rec]).to_csv(LOG, mode="a", header=new, index=False)
    return st, rec


def report(st, rec):
    def won(x):
        return f"{x:,.0f}원"
    tr = st["trades"]
    rs = np.array([t["ret"] for t in tr]) if tr else np.array([])
    log = pd.read_csv(LOG)
    lines = [f"📊 가상 매매 {rec['date']} [{VERSION}] (시작 {st['start_date']}, 각 1,000만원)", ""]
    names = dict(A="A 터틀50+차익50", B="B 터틀100", C="C 차익100")
    for k in "ABC":
        v = rec[k]
        prev_v = log[k].iloc[-2] if len(log) >= 2 else START_KRW
        lines.append(f"{names[k]}: {won(v)} (오늘 {v - prev_v:+,.0f} / 누적 {(v / START_KRW - 1) * 100:+.2f}% / 최대낙폭 {st['mdd'][k] * 100:.1f}%)")
    lines.append("")
    if len(rs):
        w, l_ = rs[rs > 0], rs[rs <= 0]
        pr = (w.mean() / -l_.mean()) if len(w) and len(l_) else float("nan")
        lines.append(f"터틀 종료 거래 {len(rs)}건 | 승률 {(rs > 0).mean() * 100:.0f}% | 손익비 {pr:.2f}")
    else:
        lines.append("터틀 종료 거래 아직 없음")
    pos = sorted(st["w"].items(), key=lambda x: -abs(x[1]))
    lines.append(f"터틀 포지션 {len(pos)}개, 총 노출 {rec['gross']:.2f}배")
    for s, w in pos[:8]:
        lines.append(f"  {s} {'롱' if w > 0 else '숏'} {abs(w) * 100:.0f}%")
    if rec.get("funding_ann") == rec.get("funding_ann"):
        lines.append(f"BTC·ETH 펀딩비(연율 환산): {rec['funding_ann']:+.1f}%")
    if dt.date.fromisoformat(rec["date"]).weekday() == 0 and len(log) >= 2:   # 월요일(한국 09:10)엔 주간 요약
        lines += ["", f"🗓 주간 요약 ({VERSION})"]
        days = (dt.date.fromisoformat(rec["date"]) - dt.date.fromisoformat(st["start_date"])).days or 1
        for k in "ABC":
            wk = log[k].iloc[-1] / log[k].iloc[max(0, len(log) - 8)] - 1
            tot = log[k].iloc[-1] / START_KRW - 1
            ann = (1 + tot) ** (365 / days) - 1 if days >= 30 else float("nan")
            exp_r, exp_dd = EXPECT[k]
            flag = "⚠️ 백테스트 최악 낙폭 초과 → 점검 필요" if st["mdd"][k] * 100 < exp_dd else "정상 범위"
            ann_s = f"연환산 {ann * 100:+.0f}%" if ann == ann else "연환산은 30일 후부터"
            lines.append(f"{k}: 이번 주 {wk * 100:+.2f}% / {ann_s} (기대 연 {exp_r}%) / 낙폭 {st['mdd'][k] * 100:.1f}% (기대 최악 {exp_dd}%) → {flag}")
        wk_tr = [t for t in tr if t["exit_date"] > (dt.date.fromisoformat(rec["date"]) - dt.timedelta(days=7)).isoformat()]
        if wk_tr:
            r7 = np.array([t["ret"] for t in wk_tr])
            lines.append(f"이번 주 터틀 종료 거래 {len(r7)}건, 승률 {(r7 > 0).mean() * 100:.0f}%")
    return "\n".join(lines)


def send_telegram(text):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        print(text)
        return
    data = urllib.parse.urlencode(dict(chat_id=chat, text=text)).encode()
    urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data), timeout=30)


def run(src, today=None, quiet=False):
    today = today or dt.datetime.now(dt.timezone.utc).date()
    st = load_state()
    syms = src.tradable()
    days = [today] if st is None else \
        [dt.date.fromisoformat(st["last_date"]) + dt.timedelta(days=i) for i in range(1, (today - dt.date.fromisoformat(st["last_date"])).days + 1)]
    rec = None
    for d in days:
        st, rec = step(src, st, d, syms)
        save_state(st)
    if rec and not quiet:
        send_telegram(report(st, rec))
    return st, rec


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="바이낸스 연결만 확인")
    a = ap.parse_args()
    try:
        if a.check:
            s = LiveSource()
            print("거래 가능 코인:", len(s.tradable()), "개 / BTC 최근 시가:", s.fut_daily("BTC", dt.datetime.now(dt.timezone.utc).date()).open.iloc[-1])
        else:
            run(LiveSource())
    except Exception as e:  # noqa: BLE001
        msg = f"⚠️ 가상 매매 봇 오류: {e!r}"
        print(msg)
        try:
            send_telegram(msg)
        except Exception:  # noqa: BLE001
            pass
        raise
PAPERBOT_V2_EOF
$SSH 'cd /opt/paperbot && TS=$(date -u +%Y%m%d) && sudo mkdir -p archive && \
  { [ -f state.json ] && sudo mv state.json archive/state_v1_26coins_$TS.json || true; } && \
  { [ -f daily_log.csv ] && sudo mv daily_log.csv archive/daily_log_v1_26coins_$TS.csv || true; } && \
  sudo cp paper_bot.py archive/paper_bot_v1.py 2>/dev/null || true'
$SSH 'sudo tee /opt/paperbot/paper_bot.py >/dev/null' < "$F1"
$SSH 'sudo systemctl start paperbot.service && sudo journalctl -u paperbot -n 3 --no-pager | tail -n 3'

echo "[3/4] 꼬리 잡기 가상 매매 설치"
F2=$(mktemp)
cat > "$F2" <<'WICKCODE_EOF'
#!/usr/bin/env python3
"""꼬리 잡기 실시간 가상 매매 (실제 주문 없음).

청산(바이낸스+바이비트) 10초 합계가 기준을 넘으면 -> 1초 뒤 가격 기준 0.3%/0.5% 떨어진 곳에 가상 지정가
  롱청산 몰림 -> 아래에 매수 / 숏청산 몰림 -> 위에 매도 (5분 유효)
체결·청산 판정은 바이낸스 선물 실제 체결(aggTrade) 하나하나로:
  일반 체결 = 가격이 지정가를 뚫음 / 엄격 체결 = 0.05% 더 뚫음
청산 조합 12개(익절 +0.3/+0.5/+1%/감지가 복귀 x 손절 0.5/1/2%), 최대 1시간 보유
비용: 지정가 0.02%, 시장가(손절·시간) 0.07%
기록: data/wick/trades.csv  /  매일 UTC 00:15 텔레그램 요약
"""
import argparse
import asyncio
import collections
import csv
import json
import os
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone

import websockets

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, "data", "wick")
SYMS = ["ETHUSDT", "SOLUSDT", "XRPUSDT", "DOGEUSDT", "BNBUSDT", "BTCUSDT"]
WINDOW_MS = 10_000
THRESHOLDS = [100_000, 250_000]
OFFSETS = [0.003, 0.005]
VALID_MS = 300_000
COOLDOWN_MS = 600_000
STRICT = 0.0005
HOLD_MS = 3_600_000
MAKER, TAKER = 0.0002, 0.0007
SLS = [0.005, 0.01, 0.02]
FIELDS = ["detect_ms", "sym", "dir", "T", "X", "strict", "fill_ms", "fill_px", "tp", "sl", "exit_ms", "exit_px", "reason", "ret"]

liq = {(s, side): collections.deque() for s in SYMS for side in ("long", "short")}
liq_sum = collections.defaultdict(float)
last_px = {}
cooldown = {}
orders = []        # 대기 지정가
positions = []     # 체결된 가상 포지션
stats = {"liq": 0, "trades": 0, "signals": 0}


def write_trade(row):
    os.makedirs(OUT, exist_ok=True)
    path = os.path.join(OUT, "trades.csv")
    new = not os.path.exists(path)
    with open(path, "a", newline="") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        if new:
            w.writeheader()
        w.writerow(row)


def on_liq(sym, side, usd, ts_ms):
    if sym not in SYMS:
        return
    stats["liq"] += 1
    dq = liq[(sym, side)]
    dq.append((ts_ms, usd))
    liq_sum[(sym, side)] += usd
    while dq and dq[0][0] < ts_ms - WINDOW_MS:
        liq_sum[(sym, side)] -= dq.popleft()[1]
    for T in THRESHOLDS:
        key = (sym, side, T)
        if liq_sum[(sym, side)] >= T and ts_ms - cooldown.get(key, -10**15) >= COOLDOWN_MS:
            cooldown[key] = ts_ms
            stats["signals"] += 1
            asyncio.get_running_loop().call_later(1.0, place_orders, sym, side, T, ts_ms)


def place_orders(sym, side, T, detect_ms):
    p0 = last_px.get(sym)
    if not p0:
        return
    d = 1 if side == "long" else -1       # 롱청산 -> 매수(+1), 숏청산 -> 매도(-1)
    now = int(time.time() * 1000)
    for X in OFFSETS:
        lim = p0 * (1 - d * X)
        for strict in (False, True):
            orders.append(dict(sym=sym, d=d, T=T, X=X, strict=strict, lim=lim, p0=p0, detect_ms=detect_ms, expire=now + VALID_MS))


def on_trade(sym, p, ts_ms):
    last_px[sym] = p
    # 1) 포지션 청산 판정 (체결 직후 같은 체결에선 익절 판정 안 함)
    for pos in positions[:]:
        if pos["sym"] != sym:
            continue
        d, lim = pos["d"], pos["lim"]
        move = d * (p / lim - 1)
        done = []
        for v in pos["open"]:
            tp, sl = v
            reason = None
            if -move >= sl:
                ret, reason = -sl - MAKER - TAKER, "손절"
            elif move >= tp and ts_ms > pos["fill_ms"]:
                ret, reason = tp - 2 * MAKER, "익절"
            elif ts_ms - pos["fill_ms"] >= HOLD_MS:
                ret, reason = move - MAKER - TAKER, "시간"
            if reason:
                done.append(v)
                write_trade(dict(detect_ms=pos["detect_ms"], sym=sym, dir="롱청산→매수" if d > 0 else "숏청산→매도", T=pos["T"],
                                 X=pos["X"], strict=pos["strict"], fill_ms=pos["fill_ms"], fill_px=round(lim, 6), tp=round(tp, 5),
                                 sl=sl, exit_ms=ts_ms, exit_px=p, reason=reason, ret=round(ret, 6)))
                stats["trades"] += 1
        for v in done:
            pos["open"].remove(v)
        if not pos["open"]:
            positions.remove(pos)
    # 2) 대기 지정가 체결/만료
    for o in orders[:]:
        if o["sym"] != sym:
            continue
        if ts_ms > o["expire"]:
            orders.remove(o)
            continue
        edge = o["lim"] * (1 - o["d"] * (STRICT if o["strict"] else 0))
        filled = p < edge if o["d"] > 0 else p > edge
        if filled:
            orders.remove(o)
            back = o["X"] / (1 - o["d"] * o["X"])
            variants = [(tp, sl) for tp in (0.003, 0.005, 0.01, back) for sl in SLS]
            positions.append(dict(o, fill_ms=ts_ms, open=variants))


async def binance_liq():
    url = "wss://fstream.binance.com/market/ws/!forceOrder@arr"
    while True:
        try:
            async with websockets.connect(url, ping_interval=60, max_size=2**20) as ws:
                async for m in ws:
                    o = json.loads(m).get("o", {})
                    if o:
                        px, q = float(o.get("ap") or o["p"]), float(o.get("z") or o["q"])
                        on_liq(o["s"], "long" if o["S"] == "SELL" else "short", px * q, int(o["T"]))
        except Exception as e:  # noqa: BLE001
            print("[binance liq] 재접속:", repr(e)[:120], flush=True)
            await asyncio.sleep(5)


async def bybit_liq():
    url = "wss://stream.bybit.com/v5/public/linear"
    while True:
        try:
            async with websockets.connect(url, ping_interval=None, max_size=2**20) as ws:
                await ws.send(json.dumps({"op": "subscribe", "args": [f"allLiquidation.{s}" for s in SYMS]}))

                async def ping():
                    while True:
                        await asyncio.sleep(20)
                        await ws.send(json.dumps({"op": "ping"}))
                pt = asyncio.create_task(ping())
                try:
                    async for m in ws:
                        x = json.loads(m)
                        if str(x.get("topic", "")).startswith("allLiquidation"):
                            for dd in x.get("data", []):
                                on_liq(dd["s"], "long" if dd["S"] == "Buy" else "short", float(dd["p"]) * float(dd["v"]), int(dd["T"]))
                finally:
                    pt.cancel()
        except Exception as e:  # noqa: BLE001
            print("[bybit liq] 재접속:", repr(e)[:120], flush=True)
            await asyncio.sleep(5)


async def binance_trades():
    streams = "/".join(f"{s.lower()}@aggTrade" for s in SYMS)
    url = f"wss://fstream.binance.com/market/stream?streams={streams}"
    while True:
        try:
            async with websockets.connect(url, ping_interval=60, max_size=2**22) as ws:
                async for m in ws:
                    x = json.loads(m).get("data", {})
                    if x.get("e") == "aggTrade":
                        on_trade(x["s"], float(x["p"]), int(x["T"]))
        except Exception as e:  # noqa: BLE001
            print("[binance trades] 재접속:", repr(e)[:120], flush=True)
            await asyncio.sleep(5)


def summary(since_ms=None):
    path = os.path.join(OUT, "trades.csv")
    if not os.path.exists(path):
        return "아직 기록된 가상 거래가 없어요."
    rows = list(csv.DictReader(open(path)))
    if since_ms:
        rows = [r for r in rows if int(r["exit_ms"]) >= since_ms]
    groups = collections.defaultdict(list)
    fills = collections.defaultdict(set)
    for r in rows:
        k = (r["sym"].replace("USDT", ""), r["dir"], int(float(r["T"])) // 1000, float(r["X"]) * 100, r["strict"] == "True")
        groups[k].append(float(r["ret"]))
        fills[k].add(r["fill_ms"])
    lines = []
    for k in sorted(groups):
        rs = groups[k]
        avg = sum(rs) / len(rs) * 100
        win = sum(1 for x in rs if x > 0) / len(rs) * 100
        lines.append(f"{k[0]} {k[1]} ${k[2]}K {k[3]:.1f}%{' 엄격' if k[4] else ''}: 체결 {len(fills[k])}번, 평균 {avg:+.3f}%, 승률 {win:.0f}%")
    return "\n".join(lines) if lines else "해당 기간 가상 거래 없음"


def send_telegram(text):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        print(text, flush=True)
        return
    data = urllib.parse.urlencode(dict(chat_id=chat, text=text[:4000])).encode()
    try:
        urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data), timeout=30)
    except Exception as e:  # noqa: BLE001
        print("텔레그램 전송 실패:", repr(e)[:120], flush=True)


async def daily_report():
    sent_day = None
    while True:
        now = datetime.now(timezone.utc)
        if now.hour == 0 and now.minute >= 15 and sent_day != now.date():
            sent_day = now.date()
            day_ms = int(time.time() * 1000) - 86_400_000
            send_telegram("🪝 꼬리 잡기 가상 매매 (최근 24시간, 익절·손절 12조합 평균)\n" + summary(day_ms) +
                          "\n\n[시작 이후 누적]\n" + summary())
        await asyncio.sleep(30)


async def status():
    while True:
        await asyncio.sleep(300)
        print(f"[{datetime.now(timezone.utc):%m-%d %H:%M}Z] 청산 {stats['liq']} / 신호 {stats['signals']} / 대기주문 {len(orders)} / "
              f"보유 {len(positions)} / 종료기록 {stats['trades']}", flush=True)


async def main(seconds):
    tasks = [asyncio.create_task(f()) for f in (binance_liq, bybit_liq, binance_trades, daily_report, status)]
    if seconds:
        await asyncio.sleep(seconds)
        print(f"테스트 종료: 청산 {stats['liq']} / 신호 {stats['signals']} / 대기주문 {len(orders)} / 보유 {len(positions)} / "
              f"종료기록 {stats['trades']} / 가격 수신 {sorted(last_px)}", flush=True)
        for t in tasks:
            t.cancel()
    else:
        await asyncio.gather(*tasks)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--seconds", type=int, default=0)
    ap.add_argument("--test-threshold", type=float, default=0, help="테스트용: 기준 금액을 낮춰서 동작 확인")
    ap.add_argument("--summary", action="store_true", help="지금까지 기록 요약 출력")
    a = ap.parse_args()
    if a.summary:
        print(summary())
    else:
        if a.test_threshold:
            THRESHOLDS[:] = [a.test_threshold]
            VALID_MS, HOLD_MS = 60_000, 60_000
        asyncio.run(main(a.seconds))
WICKCODE_EOF
$SSH 'sudo tee /opt/liqcollector/collector/wick_paper.py >/dev/null' < "$F2"
$SSH 'sudo bash -s' <<'REMOTE_EOF'
set -e
cat > /etc/systemd/system/wickpaper.service <<UNIT
[Unit]
Description=Wick-catching paper trading (liquidation cascades)
After=network-online.target
Wants=network-online.target
[Service]
WorkingDirectory=/opt/liqcollector
EnvironmentFile=/opt/paperbot/.env
Environment=PYTHONUNBUFFERED=1
ExecStart=/opt/liqcollector/venv/bin/python /opt/liqcollector/collector/wick_paper.py
Restart=always
RestartSec=10
[Install]
WantedBy=multi-user.target
UNIT
systemctl daemon-reload
systemctl enable --now wickpaper >/dev/null
systemctl restart wickpaper
REMOTE_EOF

echo "[4/4] 확인 (20초 대기)"
sleep 20
$SSH 'echo "  청산 수집기: $(systemctl is-active liqcollector)"; echo "  가상매매 봇 타이머: $(systemctl is-active paperbot.timer)"; echo "  꼬리 잡기: $(systemctl is-active wickpaper)"'
echo
echo "완료! 텔레그램에 새 가상 매매(v2 메이저4) 첫 보고서가 왔는지 확인해주세요."
echo "꼬리 잡기 요약은 매일 한국시간 09:15쯤 와요."
