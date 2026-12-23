#!/usr/bin/env python3
"""나스닥 v21 주간 점검
 ① 전략 계산: v21 시작(12/4 종가) 상태에서 봇 주문표를 그대로 체결했다고 가정한 계좌 (실행 백테스트와 같은 함수)
 ② 이번 주 전략 수익이 과거 1주 범위(전체 / 반등 구간) 안인지
 ③ 실제 계좌(토스 달러)를 주면: 실제 수익 vs 전략 계산 차이
사용: python3 monitor/weekly_check.py [--end 토스달러 --flow 입출금달러] [--local] [--asof YYYY-MM-DD]
"""
import sys, os, json, argparse, pickle, warnings; warnings.filterwarnings("ignore")
ROOT = "/home/user/quant"; sys.path[:0] = [f"{ROOT}/src", f"{ROOT}/bot"]
import numpy as np, pandas as pd
import final_engine as E, nasdaq_bot as NB

MON = f"{ROOT}/monitor"; GDIR = f"{MON}/grids_live"; WLOG = f"{MON}/week_log.csv"; os.makedirs(GDIR, exist_ok=True)
_SF = f"{MON}/start.json"      # 실제 시작 보유(개인 파일, 저장소에 안 올림). 없으면 예시 값
START = json.load(open(_SF)) if os.path.exists(_SF) else dict(date="2026-12-04", ht=100.0, hp=0.0, hs=0.0, cash=1000.0)
GAP_OK = 0.005                                                           # 실제-전략 주간 차이 허용 ±0.5%p


def split_factors(t, idx):
    """실제(분할 전) 가격 = 수정가 x 비율. exec_bt.split_factors와 같은 식, 데이터는 지금 로더(실시간/저장)"""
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
    fT, sT = split_factors("TQQQ", idx); fS, sS = split_factors(NB.SHORT, idx); fX, sX = split_factors("SOXL", idx)
    so = NB.raw_ohlc("SOXL").reindex(idx).mul(fX, axis=0)
    xa = NB.adj_close("SOXX"); xa = xa[xa.index <= idx[-1]]
    up = xa.diff().clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
    dn = (-xa.diff().clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
    return q, t3 * fT, ps * fS, so, xa, up, dn, {"TQQQ": sT, NB.SHORT: sS, "SOXL": sX}


def path(M, st, start, grid, px):
    """start 종가 보유 st에서, 매일 봇 주문표(make_ticket) -> 다음 날 종가 체결(apply_ticket). 실행 백테스트(sim_p.run)와 같은 순서"""
    q, T, S, so, xa, up, dn, SPL = px
    idx = M["idx"]; pos = {d: i for i, d in enumerate(idx)}
    ht, hp, hs, cash = st["ht"], st["hp"], st["hs"], st["cash"]; sx = st.get("sx") or NB.new_sx()
    B0 = pd.Timestamp(start)
    c00 = float(so.close[B0]) if not pd.isna(so.close[B0]) else 0.0
    rows = [dict(date=B0, eq=cash + ht * float(T[B0]) + hp * float(S[B0]) + (hs * c00 if hs > 0 else 0.0), ht=ht, hp=hp, hs=hs, cash=cash, fills=[])]
    for B in idx[pos[B0]:]:
        k = pos[B] + 1
        if k >= len(idx): break
        N = idx[k]
        if pd.isna(T[N]) or pd.isna(S[N]): break
        g = grid(B, k)
        c0 = float(so.close[B]) if not pd.isna(so.close[B]) else 0.0
        xs = (float(xa[B]), float(up[B]), float(dn[B])) if B in xa.index else None
        orders, sxo, bud = NB.make_ticket(g, ht, hp, cash, hs, sx, float(q[B]), float(T[B]), float(S[B]), c0, xs, cfg=NB.SOXL_CFG)
        tk = dict(orders=orders, soxl=sxo, budget=bud)
        skip = set()                                  # 분할 날: 보유 수량 환산, 그 종목 주문은 미체결 (실행 백테스트와 같음)
        for sym in ("TQQQ", NB.SHORT):
            if N in SPL[sym]:
                if sym == "TQQQ": ht = float(round(ht * SPL[sym][N]))
                else: hp = float(round(hp * SPL[sym][N]))
                skip.add(sym)
        if N in SPL["SOXL"]:
            r_ = SPL["SOXL"][N]; hs = float(round(hs * r_)); sx = dict(sx, avg=sx["avg"] / r_); skip.add("SOXL")
        O1, H1, C1 = (float(so.open[N]), float(so.high[N]), float(so.close[N])) if not pd.isna(so.close[N]) else (np.nan,) * 3
        ht, hp, cash, hs, sx, fills = NB.apply_ticket(tk, ht, hp, cash, hs, sx, float(T[N]), float(S[N]), O1, H1, C1, N, skip=skip)
        eq = cash + ht * float(T[N]) + hp * float(S[N]) + (hs * C1 if hs > 0 else 0.0)
        rows.append(dict(date=N, eq=eq, ht=ht, hp=hp, hs=hs, cash=cash, fills=fills))
    return pd.DataFrame(rows).set_index("date")


def live_grid(M):
    def g(B, k):
        fn = f"{GDIR}/{B.date()}.pkl"
        if os.path.exists(fn): return pickle.load(open(fn, "rb"))
        v = NB.grid_targets(NB.slice_market(M, k)); pickle.dump(v, open(fn, "wb")); return v
    return g


def pct(x): return f"{x * 100:+.1f}%"


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--end", type=float); ap.add_argument("--flow", type=float, default=0.0)
    ap.add_argument("--local", action="store_true"); ap.add_argument("--asof"); a = ap.parse_args()
    if not a.local: E.LOADER = NB.live_loader
    M = E.market("NDX")
    if a.asof: M = NB.slice_market(M, int((M["idx"] <= pd.Timestamp(a.asof)).sum()))
    px = prices(M); idx = M["idx"]; last = idx[-1]
    if last <= pd.Timestamp(START["date"]):
        print(f"아직 v21 시작({START['date']}) 이후 거래일 데이터 없음 (마지막 {last.date()}). 다음 거래일 종가 이후 다시 실행."); return
    p = path(M, START, START["date"], live_grid(M), px)
    eq = p["eq"]
    wl = pd.read_csv(WLOG, parse_dates=["date"]) if os.path.exists(WLOG) else pd.DataFrame([dict(date=pd.Timestamp(START["date"]), usd=np.nan, flow=0.0, note="v21 시작")])
    prev = wl[wl.date < last].iloc[-1]; d0 = pd.Timestamp(prev.date)
    d0 = eq.index[eq.index <= d0][-1]
    r_s = eq[last] / eq[d0] - 1; r_cum = eq[last] / eq.iloc[0] - 1
    BD = json.load(open(f"{MON}/week_bands.json"))
    q = px[0]
    bs = pd.Series(E.bounce_signal(M["P"].to_numpy(), NB.PARAMS["bounce"]), idx)     # 그날 반등 보유일(엔진과 같은 lag)
    wk = idx[(idx > d0) & (idx <= last)]
    in_bounce = bool(bs[wk].all())                                                    # 이번 기간 전부 반등 보유일이면 반등 범위로 비교
    held = 0
    for v in bs[::-1]:
        if not v: break
        held += 1
    bi = NB.bounce_info(M["P"].to_numpy())
    band = BD["bounce_engine_2002"] if in_bounce else BD["all_exec_2010"]
    out = []; P = out.append
    P(f"# 나스닥 v21 주간 점검 — {d0.date()} 종가 → {last.date()} 종가  ({'실시간 야후' if not a.local else '저장 데이터'})\n")
    P("## ① 전략 계산 (v21 주문표대로 체결했다고 가정)")
    P(f"- 이번 기간 **{pct(r_s)}** / v21 시작({START['date']}) 이후 {pct(r_cum)}  (계좌 ${eq.iloc[0]:,.0f} → ${eq[last]:,.0f})")
    h = p.loc[last]
    P(f"- {last.date()} 보유: TQQQ {h.ht:.0f}주, {NB.SHORT} {h.hp:.0f}주, SOXL {h.hs:.0f}주, 현금 ${h.cash:,.0f}")
    fl = [(d.date(), f) for d, ff in p.loc[p.index > d0, "fills"].items() for f in ff]
    P("- 이번 기간 체결: " + ("없음" if not fl else ", ".join(f"{d} {f[0]} {f[1]} {f[2]:.0f}주 @{f[3]:.2f}" for d, f in fl[:12]) + (f" 외 {len(fl) - 12}건" if len(fl) > 12 else "")))
    spl = [f"{k} {d.date()} x{r_:g}" for k, v in px[7].items() for d, r_ in v.items() if d > pd.Timestamp(START["date"])]
    if spl: P("- ⚠️ v21 시작 이후 주식 분할: " + ", ".join(spl) + " → 수량은 분할 전 기준으로 계산됨, 토스 보유 수량과 맞는지 확인")
    t_adj = NB.raw_close("TQQQ").close
    P(f"- QQQ {pct(q[last] / q[d0] - 1)}, TQQQ {pct(t_adj[last] / t_adj[d0] - 1)}")
    if bi and bi.get("on"):
        P(f"- 반등 보유 중: {last.date()}까지 {held}일째/{bi['hold']}일 (손절선 QQQ 종가 {q[last] * bi['lo_ratio']:.2f} 이하, 지금 {q[last]:.2f})")
    elif held == 0 and bs[wk].any():
        P("- 반등 구간: 이번 기간 중 끝남")
    P("\n## ② 과거 1주 범위와 비교")
    nm = "반등 구간 1주(2002~, " if in_bounce else "전체 1주(실행 백테스트 2010~, "
    ok = band["p10"] <= r_s <= band["p90"]
    P(f"- {nm}{band['n']}주): 하위10% {pct(band['p10'])} / 중간 {pct(band['p50'])} / 상위10% {pct(band['p90'])}, 손실 확률 {band['ploss'] * 100:.0f}%")
    if len(wk) > 5: P(f"- 참고: 이번 기간이 {len(wk)}거래일이라 1주 범위는 참고용")
    P(f"- 판정: {'✅ 범위 안' if ok else ('❗ 하위10% 아래 — 한 번은 흔함, 연속이면 의심' if r_s < band['p10'] else '❗ 상위10% 위 (운 좋은 주)')}")
    P("\n## ③ 실제 계좌 vs 전략 계산")
    if a.end and not np.isnan(prev.usd):
        r_a = (a.end - a.flow) / prev.usd - 1; gap = r_a - r_s
        P(f"- 실제: {pct(r_a)} (${prev.usd:,.0f} → ${a.end:,.0f}, 입출금 ${a.flow:,.0f}) / 전략 {pct(r_s)} / 차이 **{gap * 100:+.2f}%p** → "
          f"{'✅ 정상(±0.5%p 이내)' if abs(gap) <= GAP_OK else '❗ 차이 큼 — 체결 안 된 주문·수동 매매·보유 동기화 확인'}")
        wl2 = wl[wl.date != last]
        pd.concat([wl2, pd.DataFrame([dict(date=last, usd=a.end, flow=a.flow, note="주말 토스 달러")])]).to_csv(WLOG, index=False, date_format="%Y-%m-%d")
    elif a.end:
        P("- 기준 금액이 없어 이번 값은 기록만 함(다음 주부터 비교)")
        wl2 = wl[wl.date != last]
        pd.concat([wl2, pd.DataFrame([dict(date=last, usd=a.end, flow=a.flow, note="주말 토스 달러")])]).to_csv(WLOG, index=False, date_format="%Y-%m-%d")
    else:
        P(f"- 미입력: {last.date()} 종가 기준 토스 달러 평가금액과 이번 주 입출금(달러)을 주면 비교")
    txt = "\n".join(out); print(txt)
    os.makedirs(f"{MON}/reports", exist_ok=True); open(f"{MON}/reports/week_{last.date()}.md", "w").write(txt + "\n")


if __name__ == "__main__":
    main()
