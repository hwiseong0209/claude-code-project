#!/usr/bin/env bash
# 5전략 혼합 가상매매 봇 설치 (오라클 클라우드 셸에서):  bash mixbot_setup.sh
#  - 서버 /opt/paperbot/mix_bot.py 에 설치, 매일 UTC 00:30(한국 09:30) 실행, 텔레그램 보고
#  - 텔레그램 설정은 기존 가상매매 봇 것을 그대로 사용 (토큰 다시 입력 필요 없음)
#  - 기존 봇(터틀·꼬리 잡기·청산 수집)은 건드리지 않음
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

echo "[2/4] 봇 파일 올리기"
F1=$(mktemp)
cat > "$F1" <<'MIXBOT_EOF'
#!/usr/bin/env python3
"""5전략 혼합 가상 매매 봇 — 1,000만원, 종가 기준, 실제 주문 없음.

매일 UTC 00:30(한국 09:30) 실행. 어제 종가까지 확정된 데이터로:
  1) 각 전략의 어제 하루 수익을 계산해 기록 (한 번 기록한 날짜는 다시 고치지 않음)
  2) 어제 종가 기준 새 포지션을 정하고 텔레그램으로 보고
모든 판단은 그날 종가까지의 데이터만 사용 (미래 데이터 안 씀).

전략(괄호: 체결·비용)
 S1 나스닥 변동성맞춤 : 목표 레버리지 = 25% / 최근 20일 변동성(최대 3배), QQQ·QLD·TQQQ로 맞춤, 0.25배 이상 차이날 때만 조정 (0.1%)
 S2 코너스 ETF 13개   : RSI2·더블7·누적RSI·%b 중 하나라도 보유 신호면 그 ETF 보유, 13개 균등 (종가, 0.07%)
 S3 코인 터틀         : BTC·ETH·XRP·SOL 선물, 10~55일 돌파 6개 평균, 1회 위험 1%, 총 노출 3배 이하, 실제 펀딩비 (종가, 0.07%)
 S4 VIX 매도          : VIX < VIX3M(콘탱고)일 때만 VIXY 0.5배 매도 (종가, 0.1%, 보수 연 1%)
 S5 코인 코너스       : BTC·ETH 현물에 S2와 같은 4개 규칙 (종가, 0.07%)
섞기: 최근 60일 변동성의 역수 비중(위험 균등). 계좌 낙폭 = 매일 종가 기준 계좌 평가금의 최고점 대비 하락.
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
STATE = os.path.join(HOME, "mix_state.json")
LOG = os.path.join(HOME, "mix_log.csv")
START_KRW = 10_000_000
VERSION = "v1 5전략 혼합·종가"
ETF13 = ["QQQ", "SPY", "IWM", "DIA", "XLK", "XLF", "XLE", "XLV", "XLY", "XLI", "XLP", "XLU", "XLB"]
COINS_T = ["BTC", "ETH", "XRP", "SOL"]
COINS_C = ["BTC", "ETH"]
SLEEVES = ["S1", "S2", "S3", "S4", "S5"]
NAMES = dict(S1="나스닥변동성", S2="코너스ETF", S3="코인터틀", S4="VIX매도", S5="코인코너스")
COST = 0.0007
LOOKBACKS, RISK, GROSS = [10, 15, 20, 30, 40, 55], 0.01, 3.0
CAP10 = {"BTC", "ETH"}
EXPECT = (13.7, -19)          # 백테스트(2020~2026, 이 봇 규칙 그대로) 1배: 연복리 13.7%, 최대낙폭 -19%
FIN = 0.05                    # 2배·3배 가정 시 빌린 돈 이자 연 5%


# ------------------------------------------------------------------ 데이터
def http_json(url, tries=5):
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
            with urllib.request.urlopen(req, timeout=30) as r:
                return json.loads(r.read())
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(4 * (i + 1))
    raise RuntimeError(f"요청 실패: {url.split('?')[0]} ({last!r})")


class LiveSource:
    F = "https://fapi.binance.com"
    S = "https://api.binance.com"

    def __init__(self, today=None):
        self.today = today or dt.datetime.now(dt.timezone.utc).date()

    def yahoo(self, t):
        p1 = int(time.time()) - 4 * 365 * 86400
        u = f"https://query1.finance.yahoo.com/v8/finance/chart/{urllib.parse.quote(t)}?period1={p1}&period2={int(time.time())}&interval=1d&events=div%2Csplit"
        r = http_json(u)["chart"]["result"][0]
        q = r["indicators"]["quote"][0]
        adj = r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]
        idx = pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert("America/New_York").date)
        df = pd.DataFrame({"close": q["close"], "adj": adj}, index=idx).dropna()
        df = df[~df.index.duplicated(keep="last")]
        return df[df.index.date < self.today]          # 오늘(진행 중) 제외

    def fut_daily(self, sym):
        rows = http_json(f"{self.F}/fapi/v1/klines?symbol={sym}USDT&interval=1d&limit=1000")
        df = pd.DataFrame([r[:5] for r in rows], columns=["t", "open", "high", "low", "close"]).astype(float)
        df.index = pd.to_datetime(pd.to_datetime(df.t, unit="ms", utc=True).dt.date)
        return df.drop(columns="t")[lambda d: d.index.date < self.today]

    def funding_daily(self, sym):
        rows = http_json(f"{self.F}/fapi/v1/fundingRate?symbol={sym}USDT&limit=1000")
        s = pd.Series([float(r["fundingRate"]) for r in rows],
                      index=pd.to_datetime(pd.to_datetime([int(r["fundingTime"]) for r in rows], unit="ms", utc=True).date))
        return s.groupby(level=0).sum()

    def spot_daily(self, sym):
        rows = http_json(f"{self.S}/api/v3/klines?symbol={sym}USDT&interval=1d&limit=1000")
        df = pd.DataFrame([r[:5] for r in rows], columns=["t", "open", "high", "low", "close"]).astype(float)
        df.index = pd.to_datetime(pd.to_datetime(df.t, unit="ms", utc=True).dt.date)
        return df.drop(columns="t")[lambda d: d.index.date < self.today]


# ------------------------------------------------------------------ 지표·규칙
def rsi(c, n):
    d = c.diff()
    up = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean()
    dn = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + up / dn)


def hold_path(entry, exit_):
    """종가 진입·종가 청산. pos[t]=1 이면 t일 종가부터 다음 날 종가까지 보유. 마지막 미청산 거래도 보유로 표시."""
    n = len(entry)
    pos = np.zeros(n)
    i = 0
    while i < n:
        if entry[i]:
            j = i + 1
            while j < n and not exit_[j]:
                j += 1
            pos[i:min(j, n)] = 1
            i = j + 1
        else:
            i += 1
    return pos


def connors_union(c):
    """RSI2 / 더블7 / 누적RSI / %b 합집합 포지션 (c: 종가 시리즈)"""
    up200 = (c > c.rolling(200).mean()).to_numpy()
    r2 = rsi(c, 2).to_numpy()
    ma, sd = c.rolling(20).mean(), c.rolling(20).std(ddof=0)
    pb = ((c - (ma - 2 * sd)) / (4 * sd)).to_numpy()
    low3 = (pd.Series(pb < 0.2).rolling(3).sum() == 3).to_numpy()
    cum = r2 + np.r_[np.nan, r2[:-1]]
    rules = [(up200 & (r2 < 10), (c > c.rolling(5).mean()).to_numpy()),
             (up200 & (c == c.rolling(7).min()).to_numpy(), (c == c.rolling(7).max()).to_numpy()),
             (up200 & (cum < 35), r2 > 65),
             (up200 & low3, pb > 0.8)]
    pos = np.zeros(len(c))
    for en, ex in rules:
        pos = np.maximum(pos, hold_path(en, ex))
    return pd.Series(pos, index=c.index)


def atr(H, L, C, n=20):
    pc = C.shift(1)
    tr = pd.concat([H - L, (H - pc).abs(), (L - pc).abs()]).groupby(level=0).max()
    return tr.rolling(n).mean()


def turtle_paths(H, L, C, N, risk):
    up, dn = H.rolling(N).max().shift(1), L.rolling(N).min().shift(1)
    xu, xd = H.rolling(N // 2).max().shift(1), L.rolling(N // 2).min().shift(1)
    a = atr(H, L, C)
    W = pd.DataFrame(0.0, index=C.index, columns=C.columns)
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
    return W


# ------------------------------------------------------------------ 전략별 일간 수익 (날짜 = 수익이 생긴 날)
def sleeves(src):
    info = {}
    # 공통: 미국 단기금리
    irx = src.yahoo("^IRX").close
    # S1
    q, q2, q3 = (src.yahoo(t).adj for t in ("QQQ", "QLD", "TQQQ"))
    idx = q.index
    rq, r2, r3 = q.pct_change().fillna(0), q2.reindex(idx).pct_change().fillna(0), q3.reindex(idx).pct_change().fillna(0)
    cash = (irx.reindex(idx).ffill() / 100 / 252).fillna(0)
    Lt = (0.25 / (rq.rolling(20).std() * np.sqrt(252))).clip(upper=3).fillna(0).round(1)
    w, out = (0.0, 0.0, 0.0), []
    for i in range(len(idx)):
        day = w[0] * rq.iloc[i] + w[1] * r2.iloc[i] + w[2] * r3.iloc[i] + (1 - sum(w)) * cash.iloc[i] if i else 0.0
        L = Lt.iloc[i]
        curL = w[0] + 2 * w[1] + 3 * w[2]
        if abs(L - curL) >= 0.25 or (L == 0 and curL > 0):
            nw = (L, 0.0, 0.0) if L <= 1 else ((2 - L, L - 1, 0.0) if L <= 2 else (0.0, 3 - L, L - 2))
            day -= 0.001 * sum(abs(a - b) for a, b in zip(nw, w))
            w = nw
        out.append(day)
    S1 = pd.Series(out, index=idx)
    info["S1"] = dict(target=float(Lt.iloc[-1]), w=dict(QQQ=w[0], QLD=w[1], TQQQ=w[2]))
    # S2
    P, R = {}, {}
    for t in ETF13:
        a = src.yahoo(t).adj if t != "QQQ" else q
        P[t], R[t] = connors_union(a), a.pct_change()
    P, R = pd.DataFrame(P), pd.DataFrame(R)
    Wt = P / len(ETF13)
    S2 = (Wt.shift(1) * R).sum(axis=1) - Wt.diff().abs().sum(axis=1).fillna(0) * COST
    info["S2"] = dict(hold=[t for t in ETF13 if P[t].iloc[-1] > 0])
    # S3
    fut = {s: src.fut_daily(s) for s in COINS_T}
    H, Lo, C = (pd.DataFrame({s: d[k] for s, d in fut.items()}) for k in ("high", "low", "close"))
    Wb = pd.concat([turtle_paths(H, Lo, C, N, RISK) for N in LOOKBACKS]).groupby(level=0).mean()
    capv = pd.Series({s: (10 if s in CAP10 else 5) for s in C.columns})
    Wb = Wb.clip(-capv, capv, axis=1)
    g = Wb.abs().sum(axis=1)
    Wb = Wb.mul((GROSS / g).clip(upper=1).fillna(1), axis=0)
    Fd = pd.DataFrame({s: src.funding_daily(s) for s in COINS_T}).reindex(C.index).fillna(0.0003)
    S3 = (Wb.shift(1) * (C.pct_change() - Fd)).sum(axis=1) - Wb.diff().abs().sum(axis=1).fillna(0) * COST
    info["S3"] = dict(w={s: float(v) for s, v in Wb.iloc[-1].items() if abs(v) > 1e-6})
    # S4
    vixy = src.yahoo("VIXY").adj
    vix, v3 = src.yahoo("^VIX").close.reindex(vixy.index).ffill(), src.yahoo("^VIX3M").close.reindex(vixy.index).ffill()
    pos = (vix < v3).astype(float) * 0.5
    c4 = (irx.reindex(vixy.index).ffill() / 100 / 252).fillna(0)
    p1 = pos.shift(1).fillna(0)
    S4 = -p1 * vixy.pct_change().fillna(0) - pos.diff().abs().fillna(0) * 0.001 - p1 * 0.01 / 252 + (1 - p1) * c4
    info["S4"] = dict(on=bool(pos.iloc[-1] > 0), vix=float(vix.iloc[-1]), vix3m=float(v3.iloc[-1]))
    # S5
    rs, held = [], []
    for s in COINS_C:
        c = src.spot_daily(s).close
        p = connors_union(c)
        rs.append((p.shift(1) * c.pct_change() - p.diff().abs().fillna(0) * COST) / len(COINS_C))
        if p.iloc[-1] > 0:
            held.append(s)
    S5 = pd.concat(rs, axis=1).fillna(0).sum(axis=1)
    info["S5"] = dict(hold=held)
    last = dict(US=q.index[-1], CRYPTO=min(C.index[-1], S5.index[-1]))
    return dict(S1=S1, S2=S2, S3=S3, S4=S4, S5=S5), info, last


def mix(series, upto):
    idx = pd.date_range("2019-01-01", upto, freq="D")
    D = pd.DataFrame({k: v.reindex(idx).fillna(0) for k, v in series.items()})
    vol = D.rolling(60, min_periods=20).std()
    w = (1 / vol).div((1 / vol).sum(axis=1), axis=0).shift(1)
    return D, w, (w * D).sum(axis=1)


# ------------------------------------------------------------------ 상태·기록·보고
def load_state():
    return json.load(open(STATE)) if os.path.exists(STATE) else None


def save_state(st):
    json.dump(st, open(STATE + ".tmp", "w"), ensure_ascii=False, indent=1)
    os.replace(STATE + ".tmp", STATE)


def run(src, quiet=False):
    series, info, last = sleeves(src)
    upto = min(last["US"] + pd.Timedelta(days=4), last["CRYPTO"])   # 코인 마감일까지, 미국은 휴장·주말 0
    # 미국 데이터가 아직 안 올라온 평일은 기록 보류
    yday = pd.Timestamp(src.today - dt.timedelta(days=1))
    if yday.weekday() < 5 and last["US"] < yday:
        upto = min(upto, yday - pd.Timedelta(days=1))
    D, W, M = mix(series, last["CRYPTO"])
    st = load_state()
    if st is None:
        st = dict(start=str(upto.date()), last=str(upto.date()), acct={"1": 1.0, "2": 1.0, "3": 1.0},
                  peak={"1": 1.0, "2": 1.0, "3": 1.0}, mdd={"1": 0.0, "2": 0.0, "3": 0.0})
        new_days = []
    else:
        new_days = [d for d in M.index if pd.Timestamp(st["last"]) < d <= upto]
    rows = []
    for d in new_days:
        r = float(M.loc[d])
        rec = dict(date=str(d.date()), mix=r)
        for L in ("1", "2", "3"):
            k = int(L)
            st["acct"][L] *= 1 + k * r - (k - 1) * FIN / 365
            st["peak"][L] = max(st["peak"][L], st["acct"][L])
            st["mdd"][L] = min(st["mdd"][L], st["acct"][L] / st["peak"][L] - 1)
            rec[f"acct{L}"] = round(st["acct"][L] * START_KRW)
        for s in SLEEVES:
            rec[s] = float(D.loc[d, s])
            rec[f"w_{s}"] = float(W.loc[d, s]) if not np.isnan(W.loc[d, s]) else 0.0
        rows.append(rec)
        st["last"] = str(d.date())
    if rows:
        pd.DataFrame(rows).to_csv(LOG, mode="a", header=not os.path.exists(LOG), index=False)
    save_state(st)
    wnext = (1 / D.rolling(60, min_periods=20).std().iloc[-1])
    wnext = (wnext / wnext.sum()).fillna(0)
    text = report(st, rows, info, wnext)
    if not quiet:
        send_telegram(text)
    return st, rows, text


def report(st, rows, info, wnext):
    won = lambda x: f"{x:,.0f}원"  # noqa: E731
    a1 = st["acct"]["1"] * START_KRW
    last_r = rows[-1]["mix"] if rows else 0.0
    lines = [f"📈 5전략 혼합 가상매매 {st['last']} [{VERSION}]", f"(시작 {st['start']}, 1,000만원, 종가 기준)", ""]
    lines.append(f"계좌 1배: {won(a1)} (최근일 {last_r * 100:+.2f}% / 누적 {(st['acct']['1'] - 1) * 100:+.2f}% / 계좌낙폭 최대 {st['mdd']['1'] * 100:.1f}%)")
    for L in ("2", "3"):
        lines.append(f"  {L}배였다면: {won(st['acct'][L] * START_KRW)} (누적 {(st['acct'][L] - 1) * 100:+.2f}% / 최대낙폭 {st['mdd'][L] * 100:.1f}%)")
    if len(rows) > 1:
        lines.append(f"  이번에 반영된 날짜 {len(rows)}일: {rows[0]['date']} ~ {rows[-1]['date']}")
    lines += ["", "비중(위험 균등): " + " · ".join(f"{NAMES[s]} {wnext[s] * 100:.0f}%" for s in SLEEVES)]
    if rows:
        lines.append("최근일 전략별: " + " · ".join(f"{NAMES[s]} {rows[-1][s] * 100:+.2f}%" for s in SLEEVES))
    i1 = info["S1"]
    hold1 = " + ".join(f"{k} {v * 100:.0f}%" for k, v in i1["w"].items() if v > 0) or "현금"
    lines += ["", "보유 (어제 종가 기준)",
              f" 나스닥: {hold1} (목표 {i1['target']:.1f}배)",
              f" 코너스ETF: {', '.join(info['S2']['hold']) or '없음'} ({len(info['S2']['hold'])}/13)",
              " 코인터틀: " + (", ".join(f"{s} {'롱' if v > 0 else '숏'} {abs(v) * 100:.1f}%" for s, v in sorted(info['S3']['w'].items(), key=lambda x: -abs(x[1])) if abs(v) >= 0.001) or "없음") + " (전략 자금 대비)",
              f" VIX매도: {'켬 0.5배' if info['S4']['on'] else '끔'} (VIX {info['S4']['vix']:.1f} / VIX3M {info['S4']['vix3m']:.1f})",
              f" 코인코너스: {', '.join(info['S5']['hold']) or '없음'}"]
    last_d = dt.date.fromisoformat(st["last"])
    if os.path.exists(LOG) and dt.datetime.now(dt.timezone.utc).weekday() == 0:
        log = pd.read_csv(LOG)
        days = (last_d - dt.date.fromisoformat(st["start"])).days or 1
        wk = (1 + log.mix.tail(7)).prod() - 1
        tot = st["acct"]["1"] - 1
        ann = (1 + tot) ** (365 / days) - 1 if days >= 30 else float("nan")
        flag = "⚠️ 백테스트 최악 낙폭 초과 → 점검 필요" if st["mdd"]["1"] * 100 < EXPECT[1] else "정상 범위"
        lines += ["", "🗓 주간 요약", f"최근 7일 {wk * 100:+.2f}% / " + (f"연환산 {ann * 100:+.0f}%" if ann == ann else "연환산은 30일 후부터") +
                  f" (기대 연 {EXPECT[0]}%) / 계좌낙폭 {st['mdd']['1'] * 100:.1f}% (기대 최악 {EXPECT[1]}%) → {flag}"]
    return "\n".join(lines)


def send_telegram(text):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        print(text)
        return
    data = urllib.parse.urlencode(dict(chat_id=chat, text=text[:4000])).encode()
    urllib.request.urlopen(urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendMessage", data=data), timeout=30)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--check", action="store_true", help="데이터 연결만 확인")
    a = ap.parse_args()
    try:
        if a.check:
            s = LiveSource()
            print("야후 QQQ 마지막 종가일:", s.yahoo("QQQ").index[-1].date(), "/ 바이낸스 BTC 선물 마지막 일봉:", s.fut_daily("BTC").index[-1].date(),
                  "/ 현물:", s.spot_daily("BTC").index[-1].date())
        else:
            run(LiveSource())
    except Exception as e:  # noqa: BLE001
        msg = f"⚠️ 5전략 혼합 봇 오류: {e!r}"
        print(msg)
        try:
            send_telegram(msg)
        except Exception:  # noqa: BLE001
            pass
        raise
MIXBOT_EOF
$SSH 'sudo tee /opt/paperbot/mix_bot.py >/dev/null' < "$F1"

echo "[3/4] 매일 자동 실행 설정 + 데이터 연결 확인"
$SSH 'sudo bash -s' <<'REMOTE_EOF'
set -e
cd /opt/paperbot
[ -f .env ] || { echo "  텔레그램 설정(.env)이 없어요. 기존 가상매매 봇 설치를 먼저 해주세요."; exit 1; }
cat > /etc/systemd/system/mixbot.service <<'UNIT'
[Unit]
Description=5-strategy mix paper trading bot (daily close basis)
Wants=network-online.target
After=network-online.target
[Service]
Type=oneshot
WorkingDirectory=/opt/paperbot
EnvironmentFile=/opt/paperbot/.env
ExecStart=/opt/paperbot/venv/bin/python /opt/paperbot/mix_bot.py
UNIT
cat > /etc/systemd/system/mixbot.timer <<'UNIT'
[Unit]
Description=Run mix bot daily at 00:30 UTC (09:30 KST)
[Timer]
OnCalendar=*-*-* 00:30:00 UTC
Persistent=true
[Install]
WantedBy=timers.target
UNIT
systemctl daemon-reload
systemctl enable --now mixbot.timer >/dev/null
echo "  연결 확인:"
venv/bin/python mix_bot.py --check
REMOTE_EOF

echo "[4/4] 첫 실행 (가상 계좌 시작 + 텔레그램 보고서)"
$SSH 'sudo systemctl start mixbot.service; sudo journalctl -u mixbot -n 25 --no-pager | tail -n 25'
echo
echo "완료! 텔레그램에 '5전략 혼합 가상매매' 첫 보고서가 왔는지 확인해주세요. 이후 매일 한국시간 09:30쯤 와요."
echo "  상태 보기: $SSH 'systemctl status mixbot.timer --no-pager | head -5'"
