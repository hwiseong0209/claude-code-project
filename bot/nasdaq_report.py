#!/usr/bin/env python3
"""나스닥 v22 점검 (v22: D+RSI) — 서버에서 자동, Claude 토큰 없이
 - 주간: 토요일 10:17(한국) 텔레그램 — 이번 주 전략 계산 수익 vs 과거 1주 범위, 보유·체결, 반등 구간
 - 월간: 매달 말일 종가 데이터가 다 들어온 뒤 첫 10:17/18:17 — 누적 vs 기댓값 범위, 이달 예상 채점, 건강, 다음 달 예상, 변형 재검증
 - 실제 계좌: 텔레그램 '평가 15200' (입출금 있으면 '평가 15200 입금 500' / '출금 300') → 같은 기간 전략 계산과 차이
 - 백업: 토요일 주간 점검 때 상태·기록 파일(.env 제외)을 텔레그램 파일로
전략 계산 = v21 시작(12/4 종가 보유)에서 봇 주문표(make_ticket)를 다음 날 종가에 그대로 체결(apply_ticket)
           — 실행 백테스트(sim_p.run)와 같은 순서·분할 처리 (monitor/weekly_check.py와 같은 코드, 4구간 차이 0 확인)
사용: python3 nasdaq_report.py --auto | --week | --month [YYYY-MM] | --eval 15200 [--flow 500] | --warm | --backup   [--dry]
"""
import argparse
import datetime as dt
import io
import json
import os
import pickle
import re
import sys
import tarfile
import urllib.request
import uuid
import warnings

warnings.filterwarnings("ignore")
HOME = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HOME)
sys.path.insert(0, os.path.join(os.path.dirname(HOME), "src"))
import numpy as np  # noqa: E402
import pandas as pd  # noqa: E402
import nasdaq_bot as NB  # noqa: E402
import final_engine as E  # noqa: E402

SDIR = NB.SDIR
GDIR = os.path.join(SDIR, "grids_live")
RDIR = os.path.join(SDIR, "reports")
WLOG = os.path.join(SDIR, "week_log.csv")          # 실제 토스 달러 기록 (주간·월간 같이)
FLOG = os.path.join(SDIR, "forecast_log.csv")      # 월간 예상 범위 기록·채점
RST = os.path.join(SDIR, "report_state.json")      # 보낸 점검·답 기다리는 날짜
START_FILE = os.path.join(SDIR, "report_start.json")   # v21_5: 계좌 기록 새로 시작할 때 nasdaq_watch.py --set-hold가 씀
START = NB.load_json(START_FILE) or dict(date="2026-12-04", ht=0.0, hp=0.0, hs=0.0, cash=10000.0, usd=10000.0)   # 예시 값. 실제 시작 값은 서버의 START_FILE
GAP_W, GAP_M = 0.005, 0.01                         # 실제-전략 차이 정상 범위: 주 ±0.5%p, 월 ±1%p
# v22: 1주 범위 = D+RSI 실전 백테스트 2000~ (전체 1403주, 반등 구간 95주)
WEEK_BAND = dict(all={'n': 1403, 'p10': -0.0628, 'p50': 0.0063, 'p90': 0.0847, 'ploss': 0.39, 'name': '전체 1주(실행 2000~'},
                 bounce={'n': 95, 'p10': -0.1053, 'p50': 0.0151, 'p90': 0.1505, 'ploss': 0.43, 'name': '반등 구간 1주(실행 2000~'})
# v22: 누적 수익 과거 범위 (D+RSI 실전 백테스트 2000~): 개월, 이름, 하위10%, 중간, 상위10%, 손실확률
HORIZON = [(1, '1개월', -0.1088, 0.0407, 0.1962, 0.34), (3, '3개월', -0.1125, 0.1164, 0.4305, 0.27), (6, '6개월', -0.0579, 0.2437, 0.706, 0.16), (12, '1년', 0.0145, 0.5679, 1.3417, 0.09), (24, '2년', 0.3096, 1.513, 4.0095, None), (36, '3년', 0.8033, 2.9582, 11.9021, None)]
# v22: 과거 분포 5% 간격 21점 (D+RSI 실전 백테스트 2000~, 반등 주 = 그중 반등 구간 주) -> '상위 몇 %'
PCT = {"week_all":{"n":1403,"q":[-0.3491,-0.0899,-0.0628,-0.0418,-0.0289,-0.0203,-0.0124,-0.0045,0.0,0.0014,0.0063,0.0112,0.0186,0.0271,0.0372,0.0443,0.0548,0.0649,0.0847,0.1118,0.4513]},"week_bounce":{"n":95,"q":[-0.1356,-0.1196,-0.1053,-0.0899,-0.0625,-0.0291,-0.0228,-0.0123,-0.0062,0.0065,0.0151,0.0202,0.0342,0.0405,0.0532,0.0654,0.0825,0.1017,0.1505,0.2043,0.2799]},"m1":{"n":6745,"q":[-0.3714,-0.1484,-0.1088,-0.0808,-0.0528,-0.0296,-0.0107,0.0022,0.0159,0.0277,0.0407,0.0542,0.0703,0.0864,0.1041,0.1225,0.1419,0.165,0.1962,0.2484,0.8379]},"m3":{"n":6703,"q":[-0.4314,-0.1714,-0.1125,-0.0761,-0.0439,-0.0121,0.0159,0.0406,0.0662,0.0914,0.1164,0.145,0.1726,0.2019,0.2312,0.2632,0.3024,0.3567,0.4305,0.5485,1.6633]},"m6":{"n":6640,"q":[-0.4552,-0.162,-0.0579,-0.0039,0.0316,0.07,0.1017,0.1386,0.1745,0.2112,0.2437,0.2753,0.3173,0.3587,0.4004,0.4473,0.5013,0.5744,0.706,1.0518,3.3515]},"m12":{"n":6514,"q":[-0.368,-0.0639,0.0145,0.0982,0.1745,0.2543,0.3193,0.3804,0.4423,0.5045,0.5679,0.6357,0.6933,0.7559,0.8268,0.9153,1.0076,1.0999,1.3417,1.8053,6.5069]}}
PCT_NAME = dict(week_all="과거 전체 주", week_bounce="과거 반등 구간 주", m1="과거 1개월", m3="과거 3개월", m6="과거 6개월", m12="과거 1년")


def top_pct(x, key):
    """과거 분포에서 x보다 좋았던 비율 = '상위 몇 %' (5% 간격 표 사이는 직선으로)"""
    q = PCT[key]["q"]
    if x >= q[-1]:
        return "상위 1% 안 (과거 최고 수준)"
    if x <= q[0]:
        return "하위 1% 안 (과거 최저 수준)"
    below = float(np.interp(x, q, np.linspace(0, 100, len(q))))
    top = max(1, round(100 - below))
    return f"상위 {top}%" if top <= 50 else f"하위 {max(1, round(below))}%"


BOUNCE_BAND = dict(p10=-0.134, p50=0.234, p90=0.524, win=0.62, n=13)
FORECAST_SEED = """month,made,state,n,p10,p50,p90,ploss,actual,result
2026-11,소급,상승장,234.0,-0.0973931502866821,0.0425689903435031,0.1854597822125654,0.3931623931623931,0.2587485653130577,밖
2026-12,2026-12-03,하락장,62.0,-0.07201426057494446,0.060409592210784124,0.20609409667952314,0.27419354838709675,,
"""
EXPECT_TXT = """📐 v22 기댓값 (실전 백테스트 2000~ · 하위10% / 중간 / 상위10% · 손실확률)
• 1주: 전체 −6.3 / +0.6 / +8.5% (39%) · 반등 주 −10.5 / +1.5 / +15.0% (43%)
• 1개월 −10.9 / +4.1 / +19.6% (34%)
• 3개월 −11.2 / +11.6 / +43.0% (27%)
• 6개월 −5.8 / +24.4 / +70.6% (16%)
• 1년 +1.5 / +56.8 / +134.2% (9%)
• 반등 40일 구간(13번): −13.4 / +23.4 / +52.4%, 이긴 비율 62%
• 고장 의심: 고점 대비 −65% 넘게 하락 또는 3년 연복리 마이너스
• 확정 판단엔 몇 년 필요(1~2달 결과로 맞다/틀렸다 판단 금지)"""
LOCAL = os.environ.get("NASDAQ_LOCAL") == "1"      # 시험용: 저장 데이터


def _live():
    if not LOCAL and E.LOADER is None:
        E.LOADER = NB.live_loader


def pct(x):
    return f"{x * 100:+.1f}%"


def _me():
    try:
        pd.Series([1.0], index=pd.DatetimeIndex(["2020-01-31"])).resample("ME").last()
        return "ME"
    except Exception:  # noqa: BLE001
        return "M"


def load_rs():
    return NB.load_json(RST) or dict(month="2026-11", week=None, pending=None)


def seed():
    os.makedirs(GDIR, exist_ok=True)
    os.makedirs(RDIR, exist_ok=True)
    if not os.path.exists(WLOG):
        pd.DataFrame([dict(date=START["date"], usd=START["usd"], flow=0.0, note=f"v22 시작 {START['date']} 종가 기준 계좌")]).to_csv(WLOG, index=False)
    if not os.path.exists(FLOG):
        open(FLOG, "w").write(FORECAST_SEED)


# ------------------------------------------------------------------ 전략 계산 (monitor/weekly_check.py와 같은 코드)
def split_factors(t, idx):
    r = (E.LOADER or (lambda x: json.load(open(os.path.join(E.Y, f"{x}.json")))))(t)["chart"]["result"][0]
    ev = r.get("events", {}).get("splits", {})
    sp = sorted((pd.Timestamp(pd.to_datetime(int(k), unit="s").date()), v["numerator"] / v["denominator"]) for k, v in ev.items())
    fac = pd.Series(1.0, index=idx)
    for d, rr in sp:
        fac[idx < d] *= rr
    return fac, {d: rr for d, rr in sp}


def prices(M):
    idx = M["idx"]
    q, t3, ps = (NB.raw_close(t).reindex(idx).close for t in ("QQQ", "TQQQ", NB.SHORT))
    fT, sT = split_factors("TQQQ", idx)
    fS, sS = split_factors(NB.SHORT, idx)
    fX, sX = split_factors("SOXL", idx)
    so = NB.raw_ohlc("SOXL").reindex(idx).mul(fX, axis=0)
    xa = NB.adj_close("SOXX")
    xa = xa[xa.index <= idx[-1]]
    up = xa.diff().clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-xa.diff().clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    return q, t3 * fT, ps * fS, so, xa, up, dn, {"TQQQ": sT, NB.SHORT: sS, "SOXL": sX}


def path(M, st, start, grid, px):
    q, T, S, so, xa, up, dn, SPL = px
    idx = M["idx"]
    pos = {d: i for i, d in enumerate(idx)}
    ht, hp, hs, cash = st["ht"], st["hp"], st["hs"], st["cash"]
    sx = st.get("sx") or NB.new_sx()
    B0 = pd.Timestamp(start)
    c00 = float(so.close[B0]) if not pd.isna(so.close[B0]) else 0.0
    rows = [dict(date=B0, eq=NB.liq(cash, ht, hp, hs, float(T[B0]), float(S[B0]), c00), ht=ht, hp=hp, hs=hs, cash=cash, fills=[])]   # v21_6: 수수료 뺀 값
    for B in idx[pos[B0]:]:
        k = pos[B] + 1
        if k >= len(idx):
            break
        N = idx[k]
        if pd.isna(T[N]) or pd.isna(S[N]):
            break
        g = grid(B, k)
        c0 = float(so.close[B]) if not pd.isna(so.close[B]) else 0.0
        xs = (float(xa[B]), float(up[B]), float(dn[B])) if B in xa.index else None
        orders, sxo, bud = NB.make_ticket(g, ht, hp, cash, hs, sx, float(q[B]), float(T[B]), float(S[B]), c0, xs, cfg=NB.SOXL_CFG)
        tk = dict(orders=orders, soxl=sxo, budget=bud)
        skip = set()
        for sym in ("TQQQ", NB.SHORT):
            if N in SPL[sym]:
                if sym == "TQQQ":
                    ht = float(round(ht * SPL[sym][N]))
                else:
                    hp = float(round(hp * SPL[sym][N]))
                skip.add(sym)
        if N in SPL["SOXL"]:
            r_ = SPL["SOXL"][N]
            hs = float(round(hs * r_))
            sx = dict(sx, avg=sx["avg"] / r_)
            skip.add("SOXL")
        O1, H1, C1 = (float(so.open[N]), float(so.high[N]), float(so.close[N])) if not pd.isna(so.close[N]) else (np.nan,) * 3
        ht, hp, cash, hs, sx, fills = NB.apply_ticket(tk, ht, hp, cash, hs, sx, float(T[N]), float(S[N]), O1, H1, C1, N, skip=skip)
        eq = NB.liq(cash, ht, hp, hs, float(T[N]), float(S[N]), C1)                     # v21_6: 수익률은 수수료 뺀 값
        rows.append(dict(date=N, eq=eq, ht=ht, hp=hp, hs=hs, cash=cash, fills=fills))
    return pd.DataFrame(rows).set_index("date")


def live_grid(M):
    os.makedirs(GDIR, exist_ok=True)

    def g(B, k):
        fn = os.path.join(GDIR, f"{B.date()}.pkl")
        if os.path.exists(fn):
            try:
                return pickle.load(open(fn, "rb"))
            except Exception:  # noqa: BLE001
                pass
        v = NB.grid_targets(NB.slice_market(M, k))
        tmp = fn + f".{os.getpid()}.tmp"
        pickle.dump(v, open(tmp, "wb"))
        os.replace(tmp, fn)
        return v
    return g


def strategy(asof=None):
    _live()
    seed()
    M = E.market("NDX")
    if asof:
        M = NB.slice_market(M, int((M["idx"] <= pd.Timestamp(asof)).sum()))
    idx = M["idx"]
    last = idx[-1]
    if last <= pd.Timestamp(START["date"]):
        return None
    px = prices(M)
    p = path(M, START, START["date"], live_grid(M), px)
    bs = pd.Series(E.bounce_signal(M["P"].to_numpy(), NB.PARAMS["bounce"]), idx)   # 그날 반등 보유일(엔진과 같은 lag)
    bi = NB.bounce_info(M["P"].to_numpy())
    return dict(M=M, px=px, p=p, eq=p["eq"], bs=bs, bi=bi, last=last, idx=idx)


def _held(bs, upto):
    n = 0
    for v in bs[:upto][::-1]:
        if not v:
            break
        n += 1
    return n


def bounce_line(R, upto=None):
    bs, q, idx = R["bs"], R["px"][0], R["idx"]
    upto = upto or R["last"]
    held = _held(bs, upto)
    bi = R["bi"]
    if held and upto == R["last"] and bi and bi.get("on"):
        end = upto.date()
        for _ in range(bi["hold"] - held):
            end = NB.next_session(end)
        return (f"🚀 반등 {held}일째/{bi['hold']}일 (끝 예정 {end:%m/%d}, 손절선 QQQ 종가 {q[upto] * bi['lo_ratio']:.2f} 이하 → 원래 규칙, "
                f"지금 {q[upto]:.2f})")
    return None


def bounce_runs(bs):
    """반등 보유 구간들 [(첫날, 마지막날)]"""
    out, s = [], None
    for d, v in bs.items():
        if v and s is None:
            s = d
        if not v and s is not None:
            out.append((s, prev))
            s = None
        prev = d
    if s is not None:
        out.append((s, None))         # 진행 중
    return out


# ------------------------------------------------------------------ 주간
def week_report(R, title="📋 나스닥 v22 주간 점검", ask=True):
    eq, idx, last, q = R["eq"], R["idx"], R["last"], R["px"][0]
    mon = last - pd.Timedelta(days=last.weekday())
    d0 = idx[idx < mon][-1] if (idx < mon).any() else eq.index[0]
    d0 = max(d0, eq.index[0])
    r_w, r_c = eq[last] / eq[d0] - 1, eq[last] / eq.iloc[0] - 1
    wk = idx[(idx > d0) & (idx <= last)]
    inb = bool(len(wk)) and bool(R["bs"][wk].all())
    b = WEEK_BAND["bounce" if inb else "all"]
    ok = b["p10"] <= r_w <= b["p90"]
    h = R["p"].loc[last]
    fl = [(d, f) for d, ff in R["p"].loc[R["p"].index > d0, "fills"].items() for f in ff]
    t_adj = NB.raw_close("TQQQ").close
    L = [f"{title} — 미국 {last:%m/%d} 종가까지",
         "전략 계산(주문표대로 체결했다고 가정)",
         f"• 이번 주 {pct(r_w)} · {eq.index[0]:%m/%d} 시작 이후 {pct(r_c)} (${eq.iloc[0]:,.0f} → ${eq[last]:,.0f})",
         f"• 과거 {b['name']}, {b['n']}주): {pct(b['p10'])} ~ {pct(b['p90'])}, 중간 {pct(b['p50'])} → "
         + ("✅ 범위 안" if ok else ("❗ 하위10% 아래 (한 번은 흔함, 연속이면 의심)" if r_w < b["p10"] else "❗ 상위10% 위 (운 좋은 주)")),
         f"• 보유 TQQQ {h.ht:.0f} · {NB.SHORT} {h.hp:.0f}" + (f" · SOXL {h.hs:.0f}" if h.hs else "") + f" · 현금 ${h.cash:,.0f}",
         "• 이번 주 체결: " + ("없음" if not fl else ", ".join(f"{d:%m/%d} {f[0]} {f[1].replace('LOC ', '')} {f[2]:.0f}주 @{f[3]:.2f}" for d, f in fl[:6])
                           + (f" 외 {len(fl) - 6}건" if len(fl) > 6 else "")),
         f"• QQQ {pct(q[last] / q[d0] - 1)} · TQQQ {pct(t_adj[last] / t_adj[d0] - 1)}"]
    bl = bounce_line(R)
    if bl:
        L.append("• " + bl)
    elif len(wk) and R["bs"][wk].any():
        L.append("• 반등 구간 이번 주에 끝남 → 원래 규칙")
    spl = [f"{k} {d:%m/%d} x{r_:g}" for k, v in R["px"][7].items() for d, r_ in v.items() if d > pd.Timestamp(START["date"])]
    if spl:
        L.append("• ⚠️ 주식 분할: " + ", ".join(spl) + " → 토스 보유 수량 확인('보유 …')")
    if ask:
        L.append("실제 계좌 → 토스 달러 평가금액을 보내 주세요: 평가 15200 (이번 주 입출금 있었으면: 평가 15200 입금 500 / 출금 300)")
    return "\n".join(L)


def week_short(R):
    """v21_5: 주간 메시지 = 전략이 지금 과거 기준 상위 몇 %인지만 (사용자 선택 12/19)"""
    eq, idx, last = R["eq"], R["idx"], R["last"]
    mon = last - pd.Timedelta(days=last.weekday())
    d0 = idx[idx < mon][-1] if (idx < mon).any() else eq.index[0]
    d0 = max(d0, eq.index[0])
    r_w, r_c = eq[last] / eq[d0] - 1, eq[last] / eq.iloc[0] - 1
    wk = idx[(idx > d0) & (idx <= last)]
    key = "week_bounce" if (len(wk) and bool(R["bs"][wk].all())) else "week_all"
    L = [f"📊 v22 전략 위치 · 미국 {last:%m/%d} 종가까지", "(주문표대로 했다고 가정한 전략 성적)", "",
         f"이번 주 {pct(r_w)}", f"→ {PCT_NAME[key]} {PCT[key]['n']}개 중 {top_pct(r_w, key)}"]
    days = (last - eq.index[0]).days
    hz = [m for m in (1, 3, 6, 12) if days >= m * 30.44 * 0.9]
    if hz:
        k = f"m{hz[-1]}"
        L += ["", f"시작 후 {pct(r_c)} ({eq.index[0]:%m/%d}~, {days // 7}주)", f"→ {PCT_NAME[k]} 구간 중 {top_pct(r_c, k)}"]
    else:
        L += ["", f"시작 후 {pct(r_c)} ({eq.index[0]:%m/%d}~) · 1개월 지나면 누적 위치도 보여 드려요"]
    return "\n".join(L)


# ------------------------------------------------------------------ 실제 계좌 기록·비교 ('평가 …')
def record_eval(value, flow=0.0, session=None, R=None):
    """session = 그 값이 반영한 마지막 미국 종가 날짜(보낸 시각의 last_done_session). 없으면 데이터 마지막 날"""
    R = R or strategy()
    if R is None:
        return f"아직 v22 시작({START['date'][5:].replace('-', '/')}) 이후 데이터가 없음"
    rs = load_rs()
    pend = rs.get("pending") or {}
    d = pd.Timestamp(session or R["last"])
    if d > R["last"]:
        return (f"⏳ 미국 {d:%m/%d} 종가 데이터가 아직 안 들어와서 비교 못 함(기록 안 함) → 몇 시간 뒤 같은 메시지를 다시 보내 주세요"
                " (주말에 보내면 금요일 종가 기준)")
    if d not in R["eq"].index:
        d = R["eq"].index[R["eq"].index <= d][-1]
    wl = pd.read_csv(WLOG, parse_dates=["date"])
    prev = wl[wl.date < d]
    eq = R["eq"]
    L = [f"✅ 기록: 미국 {d:%m/%d} 종가 기준 토스 ${value:,.0f}" + (f" (입출금 ${flow:+,.0f})" if flow else "")]
    if len(prev):
        pr = prev.iloc[-1]
        p0 = eq.index[eq.index <= pd.Timestamp(pr.date)][-1]
        ra, rsg = (value - flow) / pr.usd - 1, eq[d] / eq[p0] - 1
        gap = ra - rsg
        L.append(f"• {pd.Timestamp(pr.date):%m/%d}→{d:%m/%d}: 실제 {pct(ra)} vs 전략 {pct(rsg)} → 차이 {gap * 100:+.2f}%p "
                 + ("✅ 정상(±0.5%p)" if abs(gap) <= GAP_W else "❗ 차이 큼 — 안 된 주문·직접 매매·'보유 …' 동기화 확인"))
    nxt = NB.next_session(d.date())
    if nxt.month != d.month:                                     # 말일 값이면 월간 비교도
        m0 = pd.Timestamp(d.year, d.month, 1)
        base = wl[wl.date < m0]
        base = base.iloc[-1] if len(base) else wl.iloc[0]
        fls = wl[(wl.date > pd.Timestamp(base.date)) & (wl.date < d)].flow.sum() + flow
        b0 = eq.index[eq.index <= pd.Timestamp(base.date)][-1]
        ra, rsg = (value - fls) / base.usd - 1, eq[d] / eq[b0] - 1
        gap = ra - rsg
        L.append(f"• {d.month}월({pd.Timestamp(base.date):%m/%d}→{d:%m/%d}): 실제 {pct(ra)} vs 전략 {pct(rsg)} → 차이 {gap * 100:+.2f}%p "
                 + ("✅ 정상(±1%p)" if abs(gap) <= GAP_M else "❗ 차이 큼 — 주문·체결·'보유 …' 동기화 확인"))
    wl = pd.concat([wl[wl.date != d], pd.DataFrame([dict(date=d, usd=value, flow=flow, note="토스 달러(텔레그램 평가)")])]).sort_values("date")
    wl.to_csv(WLOG, index=False, date_format="%Y-%m-%d")
    if pend and pd.Timestamp(pend.get("date")) <= d:
        rs["pending"] = None
        NB.save_json(RST, rs)
    return "\n".join(L)


# ------------------------------------------------------------------ 월간
P1 = dict(vt=[0.4, 0.5, 0.7, 0.8, 1.0], ma=[200, 220, 230, 240, 260, 270, 300], floor=[85, 88, 92, 94], top=[97, 98, 100, 101], E=[98, 99, 101, 102],
          X=[93, 94, 96, 97], tstop=[10, 15, 25, 30], dist_k=[4, 5, 7, 8], dist_win=[20, 30], dist_thr=[0.0, 0.001, 0.003, 0.005],
          rsi_thr=[25, 28, 32, 35], tp=[0.05, 0.06, 0.08, 0.10, 0.15], hyb_profit=[0.02, 0.04, 0.05], rsi_stop=[0.2, 0.25, 0.35, 0.4, 1.0],
          band=[0.1, 0.15, 0.2, 0.3, 0.4])
P2 = dict(er=[0.3, 0.5], ext=[1.15, 1.25, 1.3], ext_k=[0.5, 0.8, 1.0], vol=[1.3, 1.7, 2.0], vol_k=[0.3, 0.7, 1.0], vts_k=[0.3, 0.7, 1.0], rate=[0.75, 1.25, 1.5],
          rate_k=[0.3, 0.7, 1.0], adx=[15, 25, 30], short_k=[1.5, 2.5, 3.0])


def variants():
    B = dict(NB.PARAMS)
    V = [("v22", B)]
    for k, vs in P1.items():
        for v in vs:
            V.append((f"{k}={v}", dict(B, **{k: v})))
    for k, vs in P2.items():
        for v in vs:
            V.append((f"ovl.{k}={v}", dict(B, ovl=dict(B["ovl"], **{k: v}))))
    for n in (6, 7, 9, 10, 12):
        V.append((f"주선 N={n}", dict(B, bm=dict(B["bm"], N=n))))
    for n in (40, 50, 70, 80, 90):
        V.append((f"반도체 n={n}", dict(B, semi=dict(B["semi"], n=n))))
    for x in (0.8, 0.85, 0.95):
        V.append((f"반도체 q={x}", dict(B, semi=dict(B["semi"], q=x))))
    for x in (0.33, 0.5):
        V.append((f"반도체 k={x}", dict(B, semi=dict(B["semi"], k=x))))
    return V


def sens_check():
    """v21 숫자 하나씩 바꾼 변형 108개 x 세 시장(나스닥100·나스닥종합·S&P500), 2002~2013 / 2014~ (12/3 기준과 같음)"""
    MK = {mk: E.market(mk) for mk in ("NDX", "IXIC", "SPX")}
    rows = []
    for nm, kw in variants():
        row = dict(name=nm)
        for mk, m in MK.items():
            eq = E.run(m, **kw)[0]
            for lab, a, b in (("is", "2002-01-01", "2013-12-31"), ("oos", "2014-01-01", None)):
                s = E.stats(eq, a, b)
                row[f"{mk}_{lab}_c"], row[f"{mk}_{lab}_d"] = s["연복리"], s["낙폭"]
        rows.append(row)
    df = pd.DataFrame(rows)
    b = df.iloc[0]
    for lab in ("is", "oos"):
        df[f"d_{lab}"] = sum(df[f"{m}_{lab}_c"] - b[f"{m}_{lab}_c"] for m in MK) / 3
        df[f"dd_{lab}"] = pd.concat([df[f"{m}_{lab}_d"] - b[f"{m}_{lab}_d"] for m in MK], axis=1).min(axis=1)
    df["ok"] = (df.d_is >= 1) & (df.d_oos >= 1) & (df.dd_is >= -3) & (df.dd_oos >= -3)
    return df


def _state(x):
    return "하락장" if bool(x) else "상승장"


def _forecast(mret, mstate, st_now, upto):
    h = mret[mret.index <= upto].dropna()
    s = mstate.reindex(h.index)
    g = h[s == st_now]
    if len(g) < 20:
        g, st_now = h, st_now + "(표본 부족→전체)"
    return dict(state=st_now, n=len(g), p10=g.quantile(.1), p50=g.median(), p90=g.quantile(.9), ploss=(g < 0).mean())


def month_report(month, R=None, sens=True):
    month = pd.Period(month, "M")
    R = R or strategy()
    m0, m1 = month.start_time, month.end_time.normalize()
    eq = R["eq"]
    em = eq[eq.index <= m1]
    me = em.index[-1]
    base = eq.index[eq.index < m0]
    b0 = base[-1] if len(base) else eq.index[0]
    r_m, r_c = em[me] / eq[b0] - 1, em[me] / eq.iloc[0] - 1
    months = max(1, round((me - eq.index[0]).days / 30.44))
    hz = [h for h in HORIZON if h[0] <= months][-1]
    L = [f"📅 나스닥 v22 월간 점검 — {month.year}년 {month.month}월 (미국 {me:%m/%d} 종가까지)",
         "① 전략 계산(주문표대로 체결 가정)",
         f"• 이달 {pct(r_m)} ({b0:%m/%d}→{me:%m/%d}) · {eq.index[0]:%m/%d} 시작 이후 {pct(r_c)} (${eq.iloc[0]:,.0f} → ${em[me]:,.0f})",
         f"• 시작 후 {months}개월 → 과거 {hz[1]} 범위 {pct(hz[2])} ~ {pct(hz[4])}, 중간 {pct(hz[3])} → "
         + ("✅ 범위 안" if hz[2] <= r_c <= hz[4] else ("❗ 하위10% 아래 = 기댓값보다 나쁨 (한 번은 흔함, 연속이면 의심)" if r_c < hz[2] else "❗ 상위10% 위 (운 좋음)"))]
    # 반등 구간
    for s, e in bounce_runs(R["bs"]):
        if e is not None and m0 <= e <= m1:
            s0 = eq.index[eq.index < s]
            s0 = s0[-1] if len(s0) else eq.index[0]
            rb = eq[e] / eq[s0] - 1
            ok = BOUNCE_BAND["p10"] <= rb <= BOUNCE_BAND["p90"]
            L.append(f"• 반등 구간 끝({s:%m/%d}~{e:%m/%d}, {s0:%m/%d} 종가부터): {pct(rb)} vs 과거 {BOUNCE_BAND['n']}번 {pct(BOUNCE_BAND['p10'])} / "
                     f"{pct(BOUNCE_BAND['p50'])} / {pct(BOUNCE_BAND['p90'])} → " + ("✅ 범위 안" if ok else "❗ 범위 밖"))
    if me == R["last"]:
        bl = bounce_line(R)
        if bl:
            L.append("• " + bl)
    # 엔진: 이달 예상 채점, 건강, 다음 달 예상
    B = dict(NB.PARAMS)
    eqE, info = E.run(R["M"], **B)
    eqE = eqE["2002-01-01":]
    BR = info["ind"]["bear"].reindex(eqE.index).fillna(False).astype(bool)
    ME = _me()
    mret = eqE.resample(ME).last().pct_change()
    mstate = BR.resample(ME).last().shift(1).map(lambda x: _state(x) if pd.notna(x) else None)
    pe = eqE[eqE.index < m0].index[-1]
    r_e = eqE[eqE.index <= m1].iloc[-1] / eqE[pe] - 1
    fl = pd.read_csv(FLOG, dtype={"month": str}) if os.path.exists(FLOG) else pd.DataFrame(columns=["month"])
    row = fl[fl.month == str(month)]
    f = row.iloc[-1].to_dict() if len(row) else _forecast(mret, mstate, _state(BR[pe]), pe)
    inside = f["p10"] <= r_e <= f["p90"]
    L.append(f"② 이달 예상(월초 {f['state']}): {pct(f['p10'])} ~ {pct(f['p90'])} vs 엔진 계산 {pct(r_e)} → {'✅ 안' if inside else '❗ 밖'}")
    dd = eqE / eqE.cummax() - 1
    c3 = (eqE.iloc[-1] / eqE[:eqE.index[-1] - pd.Timedelta(days=1095)].iloc[-1]) ** (1 / 3) - 1
    pdd = (em / em.cummax() - 1).iloc[-1]
    bad = dd.iloc[-1] < -0.65 or c3 < 0
    L.append(f"③ 건강: 전략 고점 대비 {pdd * 100:.0f}% (엔진 {dd.iloc[-1] * 100:.0f}%, 사상 최악 {dd.min() * 100:.0f}%) · 최근 3년 연복리 {c3 * 100:.0f}% → "
             + ("❗ 고장 의심 — 점검 필요" if bad else "✅ 정상"))
    nxt = month + 1
    st_now = _state(BR[eqE.index <= m1].iloc[-1])
    fn = _forecast(mret, mstate, st_now, m1)
    L.append(f"④ 다음 달({nxt.month}월) 예상 — 지금 {st_now}: {pct(fn['p10'])} ~ {pct(fn['p90'])}, 중간 {pct(fn['p50'])}, 손실 확률 {fn['ploss'] * 100:.0f}% (과거 {fn['n']}개월)")
    fl = fl[~fl.month.isin([str(month), str(nxt)])] if len(fl) else fl
    rec = [dict(month=str(month), made=f.get("made", "소급"), state=f["state"], n=f["n"], p10=f["p10"], p50=f["p50"], p90=f["p90"], ploss=f["ploss"],
                actual=r_e, result="안" if inside else "밖"),
           dict(month=str(nxt), made=str(dt.date.today()), state=fn["state"], n=fn["n"], p10=fn["p10"], p50=fn["p50"], p90=fn["p90"], ploss=fn["ploss"])]
    fl = pd.concat([fl, pd.DataFrame(rec)], ignore_index=True).sort_values("month")
    fl.to_csv(FLOG, index=False)
    done = fl.dropna(subset=["result"])
    done = done[done.made != "소급"]
    if len(done):
        L.append(f"• 예상 채점 누적: 범위 안 {(done.result == '안').sum()}/{len(done)}개월 (정상이면 약 80%)")
    if sens:
        try:
            df = sens_check()
            df.to_csv(os.path.join(RDIR, f"{month}_variants.csv"), index=False)
            n_ok = int(df.ok[1:].sum())
            if n_ok:
                names = ", ".join(df[1:][df.ok[1:]].name.head(5))
                L.append(f"⑤ 변형 {len(df) - 1}개 재검증: 통과 {n_ok}개 ({names}) → 후보일 뿐, 봇은 그대로. "
                         f"Claude에게 이 한 줄만: '월간 후보 검증 {month}: {names}'")
            else:
                L.append(f"⑤ 변형 {len(df) - 1}개 재검증(세 시장·두 기간 +1%p·낙폭 3%p 이내): 통과 0개 → v22 유지")
        except Exception as e:  # noqa: BLE001
            L.append(f"⑤ 변형 재검증 실패({e!r}) → 다음 달 다시")
    L.append("실제 계좌 → 말일 토스 달러 평가금액을 보내 주세요: 평가 15200 (이달 입출금 있었으면: 평가 15200 입금 500 / 출금 300)")
    return "\n".join(L)


# ------------------------------------------------------------------ 백업
def backup_bytes():
    buf = io.BytesIO()
    total = 0
    with tarfile.open(fileobj=buf, mode="w:gz") as tf:
        for d in (SDIR, os.path.dirname(SDIR), RDIR):
            if not os.path.isdir(d):
                continue
            for f in sorted(os.listdir(d)):
                fp = os.path.join(d, f)
                if (os.path.isfile(fp) and not f.startswith(".") and f.endswith((".json", ".csv", ".txt", ".md"))
                        and os.path.getsize(fp) < 5e6 and total < 3e7):
                    total += os.path.getsize(fp)
                    tf.add(fp, arcname=os.path.relpath(fp, os.path.dirname(SDIR)))
    return buf.getvalue()


def send_doc(name, data, caption=""):
    tok, chat = os.environ.get("TELEGRAM_TOKEN"), os.environ.get("TELEGRAM_CHAT_ID")
    if not tok or not chat:
        print(f"[파일] {name} {len(data):,}B {caption}")
        return
    b = uuid.uuid4().hex
    body = b"".join([f'--{b}\r\nContent-Disposition: form-data; name="chat_id"\r\n\r\n{chat}\r\n'.encode(),
                     f'--{b}\r\nContent-Disposition: form-data; name="caption"\r\n\r\n{caption}\r\n'.encode(),
                     f'--{b}\r\nContent-Disposition: form-data; name="document"; filename="{name}"\r\nContent-Type: application/gzip\r\n\r\n'.encode(),
                     data, f"\r\n--{b}--\r\n".encode()])
    req = urllib.request.Request(f"https://api.telegram.org/bot{tok}/sendDocument", data=body,
                                 headers={"Content-Type": f"multipart/form-data; boundary={b}"})
    urllib.request.urlopen(req, timeout=60)


def backup(dry=False):
    data = backup_bytes()
    name = f"nasdaq_backup_{dt.date.today():%Y%m%d}.tar.gz"
    if dry:
        print(f"[백업] {name} {len(data):,}B")
    else:
        send_doc(name, data, "🗄 주간 백업 — 서버가 사라져도 이 파일로 이어서 계산")


# ------------------------------------------------------------------ 자동 실행 (타이머: 매일 한국 10:17·18:17)
def say(text, dry):
    print(text) if dry else NB.send_telegram(text)


def auto(dry=False, now=None):
    _live()
    seed()
    now = now or NB.now_et()
    k = NB._kst(now)
    last = NB.last_done_session(now)
    rs = load_rs()
    did = []
    cand = pd.Period(last, "M") if NB.next_session(last).month != last.month else pd.Period(last, "M") - 1
    need_m = str(cand) > str(rs.get("month") or "") and cand >= pd.Period(START["date"], "M")
    need_w = k.weekday() in (5, 6) and rs.get("week") != str(last)
    if not (need_m or need_w):
        R = strategy()                                 # 격자 미리 계산(텔레그램 명령 빠르게)
        print("할 일 없음, 마지막 거래일", last, "전략 계좌", None if R is None else round(float(R["eq"].iloc[-1]), 2))
        return did
    if not NB.data_fresh(last):
        print("데이터 아직 없음", last)
        return did
    R = strategy()
    if R is None:
        return did
    kinds = []
    if need_m:
        txt = month_report(cand, R)
        open(os.path.join(RDIR, f"{cand}.md"), "w").write(txt + "\n")     # v21_5: 월간 점검은 보내지 않고 저장만 (사용자 선택 12/19)
        rs["month"] = str(cand)
        kinds.append("month")
        did.append("month")
    if need_w:
        txt = week_report(R, ask=False)
        say(week_short(R), dry)                                            # v21_5: 짧게 '상위 몇 %'만
        open(os.path.join(RDIR, f"week_{R['last'].date()}.md"), "w").write(txt + "\n")
        rs["week"] = str(last)
        kinds.append("week")
        did.append("week")
        try:
            backup(dry)
        except Exception as e:  # noqa: BLE001
            print("백업 실패", e)
    rs["pending"] = dict(date=str(R["last"].date()), kinds=kinds)
    NB.save_json(RST, rs)
    return did


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--auto", action="store_true")
    ap.add_argument("--week", action="store_true")
    ap.add_argument("--month", nargs="?", const="prev")
    ap.add_argument("--eval", type=float)
    ap.add_argument("--flow", type=float, default=0.0)
    ap.add_argument("--warm", action="store_true")
    ap.add_argument("--backup", action="store_true")
    ap.add_argument("--asof")
    ap.add_argument("--nosens", action="store_true")
    ap.add_argument("--dry", action="store_true")
    a = ap.parse_args()
    NB.LIVE = not LOCAL
    try:
        if a.auto:
            auto(a.dry)
        elif a.warm:
            R = strategy(a.asof)
            print("격자 준비 끝", None if R is None else R["last"].date())
        elif a.backup:
            backup(a.dry)
        else:
            R = strategy(a.asof)
            if R is None:
                print("아직 v22 시작 이후 데이터 없음")
            elif a.eval is not None:
                say(record_eval(a.eval, a.flow, session=a.asof, R=R), a.dry)
            elif a.month:
                mo = (pd.Period(R["last"], "M") - 1) if a.month == "prev" else a.month
                say(month_report(mo, R, sens=not a.nosens), a.dry)
            else:
                say(week_report(R, ask=False), a.dry)
    except Exception as e:  # noqa: BLE001
        msg = f"⚠️ 나스닥 점검 오류: {e!r} (주문표와 무관, 다음 실행 때 다시 시도)"
        print(msg)
        if a.auto and not a.dry:
            try:
                NB.send_telegram(msg)
            except Exception:  # noqa: BLE001
                pass
        raise
