#!/usr/bin/env python3
"""나스닥 v15 월간 점검
 ① 지난달: 예상 범위 vs 실제 (전략 계산 + 실제 계좌를 주면 계좌도)
 ② 새 데이터로 v15 숫자 재검증: 바꿀 후보가 있는지 (엄격 기준, 봇은 절대 자동 변경 안 함)
 ③ 다음 달 예상 범위를 forecast_log.csv 에 기록 → 다음 달 점검 때 채점
사용: python3 monitor/monthly_check.py [--month 2026-12] [--acct 시작달러,끝달러,입출금달러] [--local] [--skip-sens]
"""
import sys, os, argparse, datetime as dt, pickle, warnings; warnings.filterwarnings("ignore")
ROOT = "/home/user/quant"; sys.path[:0] = [f"{ROOT}/src", f"{ROOT}/bot"]
import numpy as np, pandas as pd
import final_engine as E, nasdaq_bot as NB
from multiprocessing import Pool

MON = f"{ROOT}/monitor"; os.makedirs(f"{MON}/reports", exist_ok=True)
FLOG = f"{MON}/forecast_log.csv"
LIVE_START = "2026-12-02"           # 실전 시작일
MKS = ("NDX", "IXIC", "SPX")
B = dict(NB.PARAMS)

# ---------------- v15 숫자 바꾼 변형들 (12/3 민감도 검증과 같은 목록)
P1 = dict(vt=[0.4, 0.5, 0.7, 0.8, 1.0], ma=[200, 220, 230, 240, 260, 270, 300], floor=[85, 88, 92, 94], top=[97, 98, 100, 101], E=[98, 99, 101, 102],
          X=[93, 94, 96, 97], tstop=[10, 15, 25, 30], dist_k=[4, 5, 7, 8], dist_win=[20, 30], dist_thr=[0.0, 0.001, 0.003, 0.005],
          rsi_thr=[25, 28, 32, 35], tp=[0.05, 0.06, 0.08, 0.10, 0.15], hyb_profit=[0.02, 0.04, 0.05], rsi_stop=[0.2, 0.25, 0.35, 0.4, 1.0],
          band=[0.1, 0.15, 0.2, 0.3, 0.4])
P2 = dict(er=[0.3, 0.5], ext=[1.15, 1.25, 1.3], ext_k=[0.5, 0.8, 1.0], vol=[1.3, 1.7, 2.0], vol_k=[0.3, 0.7, 1.0], vts_k=[0.3, 0.7, 1.0], rate=[0.75, 1.25, 1.5],
          rate_k=[0.3, 0.7, 1.0], adx=[15, 25, 30], short_k=[1.5, 2.5, 3.0])
V = [("v15", B)]
for k, vs in P1.items():
    for v in vs: V.append((f"{k}={v}", dict(B, **{k: v})))
for k, vs in P2.items():
    for v in vs: V.append((f"ovl.{k}={v}", dict(B, ovl=dict(B["ovl"], **{k: v}))))
for N in (6, 7, 9, 10, 12): V.append((f"주선 N={N}", dict(B, bm=dict(B["bm"], N=N))))
for n in (40, 50, 70, 80, 90): V.append((f"반도체 n={n}", dict(B, semi=dict(B["semi"], n=n))))
for q in (0.8, 0.85, 0.95): V.append((f"반도체 q={q}", dict(B, semi=dict(B["semi"], q=q))))
for k in (0.33, 0.5): V.append((f"반도체 k={k}", dict(B, semi=dict(B["semi"], k=k))))
M = {}

def work(v):
    nm, kw = v; row = dict(name=nm)
    for mk in MKS:
        eq = E.run(M[mk], **kw)[0]
        for lab, a, b in (("is", "2002-01-01", "2013-12-31"), ("oos", "2014-01-01", None)):
            s = E.stats(eq, a, b); row[f"{mk}_{lab}_c"] = s["연복리"]; row[f"{mk}_{lab}_d"] = s["낙폭"]
    return row

def pos(L):
    return "롱" if L > 0.05 else ("숏" if L < -0.05 else "현금")

def state(bear):
    return "하락장" if bool(bear) else "상승장"

def pct(x): return f"{x * 100:+.1f}%"

def forecast(mret, mstate, st_now, upto):
    h = mret[(mret.index <= upto)].dropna(); s = mstate.reindex(h.index)
    g = h[s == st_now]
    if len(g) < 20: g = h; st_now = st_now + "(표본 부족→전체)"
    return dict(state=st_now, n=len(g), p10=g.quantile(.1), p50=g.median(), p90=g.quantile(.9), ploss=(g < 0).mean())

def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--month"); ap.add_argument("--acct"); ap.add_argument("--end", type=float); ap.add_argument("--flow", type=float, default=0.0)
    ap.add_argument("--local", action="store_true")
    ap.add_argument("--skip-sens", action="store_true"); a = ap.parse_args()
    if not a.local: E.LOADER = NB.live_loader
    for mk in MKS: M[mk] = E.market(mk)
    eq, info = E.run(M["NDX"], **B); eq = eq["2002-01-01":]
    L = pd.Series(info["Lmain"], index=info["ind"]["bear"].index).reindex(eq.index)
    BR = info["ind"]["bear"].reindex(eq.index).fillna(False).astype(bool)
    last = eq.index[-1]
    today = dt.date.today()
    month = pd.Period(a.month) if a.month else pd.Period(today, "M") - 1
    m0, m1 = month.start_time, month.end_time
    out = []; P = out.append
    P(f"# 나스닥 v15 월간 점검 — {month.year}년 {month.month}월  (데이터 마지막 날 {last.date()}, {'실시간 야후' if not a.local else '저장 데이터'})\n")
    if last < m1.normalize() - pd.Timedelta(days=4):
        P(f"⚠️ {month} 데이터가 아직 다 안 들어옴(마지막 {last.date()}). 월말 이후 다시 실행 필요.\n")
    em = eq.resample("ME").last(); mret = em.pct_change()
    mstate = BR.resample("ME").last().shift(1).map(lambda x: state(x) if pd.notna(x) else None)   # 그 달 시작할 때 상승장/하락장
    prev_end = eq[:m0 - pd.Timedelta(days=1)].index[-1]
    mon = eq[m0:m1]
    r_mon = mon.iloc[-1] / eq[prev_end] - 1
    st0 = state(BR[prev_end])
    # ---- ① 예상 vs 실제
    fl = pd.read_csv(FLOG, dtype={"month": str}) if os.path.exists(FLOG) else pd.DataFrame(columns=["month"])
    row = fl[fl.month == str(month)]
    if len(row):
        f = row.iloc[-1].to_dict(); src = f"지난달({f.get('made', '?')})에 기록한 예상"
    else:
        f = forecast(mret, mstate, st0, prev_end); src = "기록된 예상 없음 → 지난달 말까지 데이터로 소급 계산"
    inside = f["p10"] <= r_mon <= f["p90"]
    hist = mret[:prev_end].dropna(); rank = (hist < r_mon).mean()
    qqq = NB.raw_close("QQQ").close; tq = NB.raw_close("TQQQ").close
    def mr(s): s = s[:m1]; return s.iloc[-1] / s[:prev_end].iloc[-1] - 1
    P("## ① 예상이 맞았나")
    P(f"- 월초 상태: **{st0}** / 예상 범위(10~90%): {pct(f['p10'])} ~ {pct(f['p90'])}, 중앙 {pct(f['p50'])}, 손실 확률 {f['ploss'] * 100:.0f}%  ({src})")
    P(f"- 실제(전략 계산): **{pct(r_mon)}** → {'✅ 예상 범위 안' if inside else '❗ 예상 범위 밖'} (과거 {len(hist)}개월 중 {'상위' if rank >= .5 else '하위'} {((1 - rank) if rank >= .5 else rank) * 100:.0f}%)")
    P(f"- 참고: QQQ {pct(mr(qqq))}, TQQQ {pct(mr(tq))}")
    days = L[m0:m1].map(pos).value_counts()
    P(f"- 이달 보유: " + ", ".join(f"{k} {v}일" for k, v in days.items()) + f" / 하락장 판정 {int(BR[m0:m1].sum())}일 / 비중 바뀐 날 {(L[m0:m1].diff().abs() > 0.05).sum()}일")
    # 실행(체결) 기준과 엔진 차이의 평소 범위 (2010~ 실행 백테스트)
    try:
        ex = pickle.load(open(f"{ROOT}/research_v10/exec_v13v14s.pkl", "rb"))["eq"]
        d = (ex.resample("ME").last().pct_change() - em.pct_change()).dropna()["2010-03":]
        band = (d.quantile(.1), d.quantile(.9))
    except Exception:  # noqa: BLE001
        band = (-0.03, 0.03)
    ALOG = f"{MON}/account_log.csv"
    if a.end and not a.acct and os.path.exists(ALOG):      # 시작 금액은 기록에서: 지난달 말 기록 또는 이달 실전 시작 기록
        al = pd.read_csv(ALOG, parse_dates=["date"]); al = al[al.date < m1]
        if len(al):
            a.acct = f"{al.usd.iloc[-1]},{a.end},{a.flow}"
            if last >= m1.normalize() - pd.Timedelta(days=4):     # 월말 데이터까지 다 들어왔을 때만 말일 값 기록
                al2 = pd.read_csv(ALOG); al2 = al2[~((al2.date == str(mon.index[-1].date())) & ~al2.note.astype(str).str.contains("시작"))]
                pd.concat([al2, pd.DataFrame([dict(date=str(mon.index[-1].date()), usd=a.end, flow=a.flow, note=f"{month} 말 토스 달러")])]).to_csv(ALOG, index=False)
    if a.acct:
        s0, s1, fl_ = (float(x) for x in a.acct.split(","))
        r_acct = (s1 - fl_) / s0 - 1
        ls = pd.Timestamp(LIVE_START); base = eq[ls] if m0 <= ls <= m1 else eq[prev_end]   # 실전 시작한 달은 시작일 종가부터 비교
        gap = r_acct - (mon.iloc[-1] / base - 1)
        ok = band[0] <= gap <= band[1]
        P(f"- 실제 계좌: {pct(r_acct)} (시작 ${s0:,.0f} → 끝 ${s1:,.0f}, 입출금 ${fl_:,.0f}) / 전략 계산과 차이 {gap * 100:+.1f}%p → "
          f"{'✅ 평소 범위' if ok else '❗ 평소 범위 밖 — 주문·체결·보유 동기화 확인 필요'} (평소 {band[0] * 100:+.1f}~{band[1] * 100:+.1f}%p)")
    else:
        P(f"- 실제 계좌: 미입력 (월초·월말 토스 달러 평가금액과 입출금을 주면 비교. 평소 차이 {band[0] * 100:+.1f}~{band[1] * 100:+.1f}%p)")
    hit = None
    if len(fl) and "result" in fl:
        done = fl.dropna(subset=["result"]); hit = (done.result == "안").mean() if len(done) else None
    # ---- 건강 점검
    dd = eq / eq.cummax() - 1; c3 = (eq.iloc[-1] / eq[:last - pd.Timedelta(days=1095)].iloc[-1]) ** (1 / 3) - 1
    live = eq[LIVE_START:]; r_live = live.iloc[-1] / eq[:pd.Timestamp(LIVE_START) - pd.Timedelta(days=1)].iloc[-1] - 1 if len(live) else 0
    P("\n## 건강 점검 (고장 기준: 낙폭 −65% 초과 또는 3년 연복리 마이너스)")
    P(f"- 전략 고점 대비 지금 {dd.iloc[-1] * 100:.0f}% (사상 최악 {dd.min() * 100:.0f}%) / 최근 3년 연복리 {c3 * 100:.0f}% / 실전 시작({LIVE_START}) 이후 전략 계산 {pct(r_live)}")
    P(f"- 판정: {'❗ 고장 의심 — 점검 필요' if dd.iloc[-1] < -0.65 or c3 < 0 else '✅ 정상 범위'}")
    # ---- ② 업데이트 여부
    P("\n## ② v15 숫자를 바꿀지 (새 데이터 포함 재검증)")
    if a.skip_sens:
        P("- 생략(--skip-sens)")
    else:
        with Pool(3) as pool: rows = pool.map(work, V, chunksize=4)
        df = pd.DataFrame(rows); b = df.iloc[0]
        for lab in ("is", "oos"):
            df[f"d_{lab}"] = sum(df[f"{m}_{lab}_c"] - b[f"{m}_{lab}_c"] for m in MKS) / 3
            df[f"dd_{lab}"] = pd.concat([df[f"{m}_{lab}_d"] - b[f"{m}_{lab}_d"] for m in MKS], axis=1).min(axis=1)
        df["ok"] = (df.d_is >= 1) & (df.d_oos >= 1) & (df.dd_is >= -3) & (df.dd_oos >= -3)
        df.to_csv(f"{MON}/reports/{month}_variants.csv", index=False)
        P(f"- v15 지금 성적(엔진, 나스닥100): 2002~2013 {b['NDX_is_c']:.1f}%/{b['NDX_is_d']:.0f}%, 2014~ {b['NDX_oos_c']:.1f}%/{b['NDX_oos_d']:.0f}%")
        P(f"- 변형 {len(df) - 1}개 중 통과(세 시장 평균 두 기간 모두 +1%p 이상, 낙폭 3%p 이내): **{int(df.ok[1:].sum())}개**")
        top = df[1:].assign(mn=df[["d_is", "d_oos"]].min(axis=1)).sort_values("mn", ascending=False).head(3)
        for _, t in top.iterrows():
            P(f"  - {t['name']}: 앞 기간 {t.d_is:+.1f}%p, 뒤 기간 {t.d_oos:+.1f}%p, 낙폭 변화 {min(t.dd_is, t.dd_oos):+.1f}%p {'◀ 통과' if t.ok else ''}")
        P("- 결론: " + ("**바꿀 후보 있음** → 실행 백테스트 + 리플레이 100% 확인 후 사용자 허락받고 결정" if df.ok[1:].any() else "**v15 유지** (통과한 변형 없음)"))
    # ---- ③ 다음 달 예상 기록
    nxt = month + 1; st_now = state(BR.iloc[-1])
    fn = forecast(mret, mstate, st_now, last)
    P(f"\n## ③ 다음 달({nxt}) 예상 — 지금 상태 {st_now}")
    P(f"- 10~90% 범위 {pct(fn['p10'])} ~ {pct(fn['p90'])}, 중앙 {pct(fn['p50'])}, 손실 확률 {fn['ploss'] * 100:.0f}% (과거 같은 상태로 시작한 {fn['n']}개월 기준)")
    # 기록: 이번 달 채점 + 다음 달 예상
    fl = fl[~fl.month.isin([str(month), str(nxt)])] if len(fl) else fl
    rec = [dict(month=str(month), made=f.get("made", "소급"), state=f["state"], n=f["n"], p10=f["p10"], p50=f["p50"], p90=f["p90"], ploss=f["ploss"],
                actual=r_mon, result="안" if inside else "밖"),
           dict(month=str(nxt), made=str(today), state=fn["state"], n=fn["n"], p10=fn["p10"], p50=fn["p50"], p90=fn["p90"], ploss=fn["ploss"])]
    fl = pd.concat([fl, pd.DataFrame(rec)], ignore_index=True).sort_values("month"); fl.to_csv(FLOG, index=False)
    done = fl.dropna(subset=["result"]); done = done[done.made != "소급"]
    P(f"\n누적 채점(실전 예상만): 예상 범위 안 {(done.result == '안').sum()}/{len(done)}개월 (정상이면 약 80%)")
    txt = "\n".join(out); open(f"{MON}/reports/{month}.md", "w").write(txt); print(txt)

if __name__ == "__main__":
    main()
