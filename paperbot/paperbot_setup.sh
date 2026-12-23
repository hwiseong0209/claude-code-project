#!/usr/bin/env bash
# 가상 매매 봇 설치 (오라클 클라우드 셸에서 실행):  bash paperbot_setup.sh
# 1) 텔레그램 봇 토큰 입력(화면에 안 보임)  2) 봇에게 보낸 메시지로 내 채팅 ID 자동 확인
# 3) 수집 서버(liq-collector)에 봇 설치 + 매일 한국시간 09:10 자동 실행 등록  4) 첫 보고서 전송
# 다시 실행하면 프로그램만 업데이트되고, 기존 가상 계좌 기록(state.json)은 그대로 유지됨.
set -euo pipefail
NAME=liq-collector
KEY=~/.ssh/liq
[ -f "$KEY" ] || { echo "접속 키(~/.ssh/liq)가 없어요. 수집기 설치 때 쓰던 클라우드 셸인지 확인해주세요."; exit 1; }

echo "[1/5] 텔레그램 봇 토큰을 붙여넣고 엔터 (입력해도 화면에 안 보이는 게 정상이에요)"
read -rsp "토큰: " TOKEN; echo
ME=$(curl -sS -m 20 "https://api.telegram.org/bot${TOKEN}/getMe" || true)
echo "$ME" | grep -q '"ok":true' || { echo "토큰이 맞지 않아요. BotFather가 준 토큰을 다시 확인해주세요."; exit 1; }
BOTNAME=$(echo "$ME" | python3 -c "import sys,json; print(json.load(sys.stdin)['result']['username'])")
echo "  봇 확인: @$BOTNAME"

echo "[2/5] 텔레그램에서 @$BOTNAME 에게 아무 메시지나 보내주세요. (최대 3분 기다림)"
CHAT=""
for i in $(seq 1 36); do
  CHAT=$(curl -sS -m 20 "https://api.telegram.org/bot${TOKEN}/getUpdates" | python3 -c "
import sys,json
d=json.load(sys.stdin).get('result',[])
ids=[u.get('message',{}).get('chat',{}).get('id') for u in d if u.get('message')]
print(ids[-1] if ids else '')" || true)
  [ -n "$CHAT" ] && break
  sleep 5
done
[ -n "$CHAT" ] || { echo "메시지를 못 찾았어요. 봇에게 메시지를 보낸 뒤 다시 실행해주세요."; exit 1; }
echo "  채팅 확인 완료"

echo "[3/5] 서버 찾기"
T="${OCI_TENANCY:-$(grep -m1 '^tenancy' ~/.oci/config 2>/dev/null | cut -d= -f2 | tr -d ' ')}"
INST=$(oci compute instance list --compartment-id "$T" --display-name "$NAME" --lifecycle-state RUNNING --query 'data[0].id' --raw-output)
IP=$(oci compute instance list-vnics --instance-id "$INST" --query 'data[0]."public-ip"' --raw-output)
echo "  서버 IP: $IP"
SSH="ssh -i $KEY -o StrictHostKeyChecking=accept-new -o BatchMode=yes ubuntu@$IP"

echo "[4/5] 서버에 봇 설치 (pandas 설치 때문에 2~5분)"
BOTFILE=$(mktemp)
cat > "$BOTFILE" <<'BOTCODE_EOF'
#!/usr/bin/env python3
"""가상 매매 봇 — 1,000만원 x 3개 구성 비교 (실제 주문 없음).

  A: 터틀 혼합 50% + 펀딩비 차익 50%   (각 500만원, 따로 굴림)
  B: 터틀 혼합 100%
  C: 펀딩비 차익 100%

터틀 혼합: 10/15/20/30/40/55일 돌파 6개를 같은 비중으로 섞음. 각 거래 1회 위험 0.25%(2xATR 손절),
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
LOOKBACKS, RISK, GROSS = [10, 15, 20, 30, 40, 55], 0.0025, 3.0
CAP10 = {"BTC", "ETH"}
UNIVERSE = ("BTC ETH BNB XRP ADA DOGE LTC BCH TRX XLM LINK ETC DASH ZEC NEO IOTA ATOM VET ONT QTUM "
            "DOT SOL AVAX UNI FIL NEAR").split()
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
    lines = [f"📊 가상 매매 {rec['date']} (시작 {st['start_date']}, 각 1,000만원)", ""]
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
BOTCODE_EOF
$SSH 'sudo mkdir -p /opt/paperbot && sudo tee /opt/paperbot/paper_bot.py >/dev/null' < "$BOTFILE"
printf 'TELEGRAM_TOKEN=%s\nTELEGRAM_CHAT_ID=%s\n' "$TOKEN" "$CHAT" | $SSH 'sudo tee /opt/paperbot/.env >/dev/null && sudo chmod 600 /opt/paperbot/.env'
$SSH 'sudo bash -s' <<'REMOTE_EOF'
set -e
cd /opt/paperbot
[ -x venv/bin/python ] || python3 -m venv venv
venv/bin/pip install -q --upgrade pip >/dev/null
venv/bin/pip install -q pandas numpy
cat > /etc/systemd/system/paperbot.service <<'UNIT'
[Unit]
Description=Paper trading bot (daily report)
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
WorkingDirectory=/opt/paperbot
EnvironmentFile=/opt/paperbot/.env
ExecStart=/opt/paperbot/venv/bin/python /opt/paperbot/paper_bot.py
UNIT
cat > /etc/systemd/system/paperbot.timer <<'UNIT'
[Unit]
Description=Run paper trading bot daily at 00:10 UTC (09:10 KST)
[Timer]
OnCalendar=*-*-* 00:10:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now paperbot.timer >/dev/null
echo "  바이낸스 연결 확인:"
venv/bin/python paper_bot.py --check
REMOTE_EOF

echo "[5/5] 첫 실행 (가상 계좌 시작 + 텔레그램 보고서 전송)"
$SSH 'sudo systemctl start paperbot.service && sudo journalctl -u paperbot -n 20 --no-pager | tail -n 20'
echo
echo "완료! 텔레그램에 첫 보고서가 왔는지 확인해주세요. 이후 매일 한국시간 09:10쯤 자동으로 와요."
