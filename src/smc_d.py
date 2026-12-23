"""D전략: 유동성 스윕(Fake out/Trap) + FVG 근거 겹침 — 백테스트.

규칙 (롱 기준, 숏은 가격을 뒤집어 같은 규칙 적용)
1) 스윙 저점: 좌우 N개 봉보다 낮은 저점. 오른쪽 N개 봉이 마감돼야 확정(미래정보 없음).
2) 스윕: 확정된 스윙 저점을 꼬리로 깨고 같은 봉에서 위로 마감(Fake out),
         또는 아래로 마감했다가 3봉 안에 다시 위로 마감(Trap).  스윕 극단 = 그동안의 최저가.
3) FVG: 스윕 후 10봉 안에 상승 FVG (1번 고가 < 3번 저가, 2번이 양봉이고 몸통이 앞뒤 몸통의 2배 이상).
        그 사이 스윕 극단 아래로 다시 내려가면 무효.
4) 진입: FVG 상단(3번 캔들 저가)에 지정가. 20봉 안에 안 닿으면 진입 안 함.
         진입 전에 익절 목표에 먼저 닿으면 셋업 종료(진입 안 함).
5) 손절: 스윕 극단(꼬리 끝).
6) 익절: '전량' = 진입가 위 가장 가까운 확정 스윙 고점에서 전량.
         '반익반본' = 거기서 절반, 나머지는 손절을 본전으로 옮기고 다음 스윙 고점까지.
7) 시간 제한: 5분봉 12시간, 15분봉 48시간 지나면 시장가 정리.
체결은 1분봉으로 판정(보수적): 같은 1분봉에서 손절·익절이 겹치면 손절, 지정가 체결 봉에선 익절 불가.
비용: 지정가 0.02%, 시장가/손절 0.05% + 슬리피지 0.02%.
자금관리: 한 번 손절 시 계좌의 f(1%/2%) 손실이 되도록 포지션 크기 결정, 단 레버리지 한도 적용.
"""
import os
import sys

import numpy as np
import pandas as pd
from numpy.lib.stride_tricks import sliding_window_view

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402

MAKER, TAKER = 0.0002, 0.0007
IS_END = pd.Timestamp("2025-01-01", tz="UTC")
CAP = {"BTCUSDT": 10, "ETHUSDT": 10, "SOLUSDT": 5, "SOXLUSDT": 5, "SNDKUSDT": 5, "MUUSDT": 5, "SKHYNIXUSDT": 5}
HOLD_MIN = {"5min": 720, "15min": 2880}


def load(sym):
    k = pd.read_parquet(os.path.join(DATA, f"{sym}_1m.parquet"))
    return k


def resample(k, tf):
    b = k.resample(tf, label="left", closed="left").agg(
        {"open": "first", "high": "max", "low": "min", "close": "last"}).dropna()
    return b


def pivots(h, l, N):
    """확정 시점 기준 스윙 고/저점 목록: (확정 봉 인덱스, 가격)."""
    w = 2 * N + 1
    hm = sliding_window_view(h, w).max(axis=1)
    lm = sliding_window_view(l, w).min(axis=1)
    centers = np.arange(N, len(h) - N)
    ph = centers[h[N:len(h) - N] >= hm]
    pl = centers[l[N:len(l) - N] <= lm]
    return (ph + N, h[ph]), (pl + N, l[pl])


def find_setups(b, N, K=10, W=20):
    """롱 셋업 목록. b는 (필요시 뒤집힌) TF 봉."""
    o, h, l, c = (b[x].to_numpy() for x in ["open", "high", "low", "close"])
    n = len(c)
    (sh_conf, sh_px), (sl_conf, sl_px) = pivots(h, l, N)
    body = np.abs(c - o)
    # FVG 후보: 가운데 봉 k
    fvg = np.zeros(n, dtype=bool)
    k = np.arange(1, n - 1)
    nb = np.maximum(body[k - 1], body[k + 1])
    fvg[k] = (c[k] > o[k]) & (h[k - 1] < l[k + 1]) & (body[k] >= 2 * nb) & (body[k] > 0)
    # 스윕 이벤트
    events = {}
    for conf, p in zip(sl_conf, sl_px):
        s0 = conf + 1
        if s0 >= n:
            continue
        seg = l[s0:min(n, s0 + 500)]
        br = np.flatnonzero(seg < p)
        if len(br) == 0:
            continue
        s = s0 + br[0]
        if c[s] > p:                       # Fake out: 같은 봉에서 복귀
            e, ext = s, l[s]
        else:                              # Trap: 3봉 안에 위로 마감하면 인정
            back = np.flatnonzero(c[s + 1:min(n, s + 4)] > p)
            if len(back) == 0:
                continue
            e = s + 1 + back[0]
            ext = l[s:e + 1].min()
        if e not in events or ext < events[e][1]:
            events[e] = (p, ext)
    setups = []
    for e, (lvl, ext) in sorted(events.items()):
        cand = np.flatnonzero(fvg[e:min(n - 1, e + K + 1)])
        if len(cand) == 0:
            continue
        kk = e + cand[0]
        if kk + 1 >= n or l[e + 1:kk + 2].min(initial=np.inf) < ext:
            continue
        entry = l[kk + 1]
        if entry <= ext:
            continue
        # 진입가 위 가장 가까운 확정 스윙 고점 (최근 30개 중)
        m = np.searchsorted(sh_conf, kk + 1, side="right")
        recent = sh_px[max(0, m - 30):m]
        above = np.sort(recent[recent > entry])
        if len(above) == 0:
            continue
        tp1 = above[0]
        tp2 = above[1] if len(above) > 1 else np.nan
        setups.append(dict(sweep_bar=e, fvg_bar=kk, start_bar=kk + 2, end_bar=min(n, kk + 2 + W),
                           entry=entry, sl=ext, tp1=tp1, tp2=tp2))
    return setups


def simulate(setups, bidx, m1, hold, mode):
    """1분봉으로 체결/청산 판정. m1 = (t, o, h, l, c) (필요시 뒤집힌)."""
    t1, o1, h1, l1, c1 = m1
    out = []
    busy_until = -1
    for s in setups:
        a = np.searchsorted(t1, bidx[s["start_bar"]])
        z = np.searchsorted(t1, bidx[s["end_bar"]]) if s["end_bar"] < len(bidx) else len(t1)
        if a >= len(t1) or a < busy_until:
            continue
        E, SL, TP1, TP2 = s["entry"], s["sl"], s["tp1"], s["tp2"]
        fill = np.flatnonzero(l1[a:z] < E)
        tp_pre = np.flatnonzero(h1[a:z] >= TP1)
        if len(fill) == 0 or (len(tp_pre) and tp_pre[0] < fill[0]):
            continue
        f = a + fill[0]
        end = min(len(t1), f + hold)
        L, H, O, C = l1[f:end], h1[f:end], o1[f:end], c1[f:end]
        sl_hit = L <= SL
        tp_hit = H >= TP1
        tp_hit[0] = False                      # 체결 봉에선 익절 불가
        i_sl = np.argmax(sl_hit) if sl_hit.any() else 10**9
        i_tp = np.argmax(tp_hit) if tp_hit.any() else 10**9
        d = (E - SL) / abs(E)
        absE = abs(E)

        def sl_px(i):
            return min(SL, O[i]) if i > 0 else SL
        if i_sl <= i_tp and i_sl < 10**9:          # 손절
            ret = (sl_px(i_sl) - E) / absE - MAKER - TAKER
            exit_i, why = i_sl, "손절"
        elif i_tp < 10**9:                          # 1차 익절
            if mode == "전량" or np.isnan(TP2):
                if mode == "전량":
                    ret = (TP1 - E) / absE - 2 * MAKER
                    exit_i, why = i_tp, "익절"
                else:
                    r1 = (TP1 - E) / absE - 2 * MAKER
                    # 나머지 절반: 본전 손절 / 시간 정리
                    L2 = L[i_tp + 1:]
                    be = np.flatnonzero(L2 <= E)
                    if len(be):
                        r2 = -MAKER - TAKER
                        exit_i = i_tp + 1 + be[0]
                    else:
                        r2 = (C[-1] - E) / absE - MAKER - TAKER
                        exit_i = len(L) - 1
                    ret, why = 0.5 * r1 + 0.5 * r2, "절반익절"
            else:
                r1 = (TP1 - E) / absE - 2 * MAKER
                L2, H2 = L[i_tp + 1:], H[i_tp + 1:]
                be = np.flatnonzero(L2 <= E)
                t2 = np.flatnonzero(H2 >= TP2)
                ib = be[0] if len(be) else 10**9
                it = t2[0] if len(t2) else 10**9
                if it < ib:
                    r2, exit_i, why = (TP2 - E) / absE - 2 * MAKER, i_tp + 1 + it, "2차익절"
                elif ib < 10**9:
                    r2, exit_i, why = -MAKER - TAKER, i_tp + 1 + ib, "절반익절후본전"
                else:
                    r2, exit_i, why = (C[-1] - E) / absE - MAKER - TAKER, len(L) - 1, "절반익절후시간"
                ret = 0.5 * r1 + 0.5 * r2
        else:                                       # 시간 정리
            ret = (C[-1] - E) / absE - MAKER - TAKER
            exit_i, why = len(L) - 1, "시간"
        busy_until = f + exit_i + 1
        out.append(dict(fill_ts=pd.Timestamp(t1[f], tz="UTC"), exit_ts=pd.Timestamp(t1[f + exit_i], tz="UTC"),
                        d=d, ret=ret, R=ret / d, why=why, rr=(TP1 - E) / (E - SL)))
    return pd.DataFrame(out)


def run_symbol(sym, tf, N, mode):
    k = load(sym)
    b = resample(k, tf)
    t1 = k.index.values.astype("datetime64[ns]").astype(np.int64)
    m1 = (t1, *(k[x].to_numpy() for x in ["open", "high", "low", "close"]))
    m1_short = (t1, -k["open"].to_numpy(), -k["low"].to_numpy(), -k["high"].to_numpy(), -k["close"].to_numpy())
    bidx = b.index.values.astype("datetime64[ns]").astype(np.int64)
    b_short = pd.DataFrame({"open": -b.open, "high": -b.low, "low": -b.high, "close": -b.close}, index=b.index)
    res = []
    for side, bb, mm in (("롱", b, m1), ("숏", b_short, m1_short)):
        st = find_setups(bb, N)
        tr = simulate(st, bidx, mm, HOLD_MIN[tf], mode)
        if len(tr):
            tr["side"] = side
            res.append(tr)
    if not res:
        return pd.DataFrame()
    tr = pd.concat(res).sort_values("exit_ts").reset_index(drop=True)
    tr["sym"], tr["tf"], tr["N"], tr["mode"] = sym, tf, N, mode
    return tr


def account(tr, f, cap):
    """한 번 손절 시 계좌 f 손실이 되게 포지션 크기를 정하되 레버리지 한도 cap 적용. 복리."""
    lev = np.minimum(f / tr["d"].to_numpy(), cap)
    acc = lev * tr["ret"].to_numpy()
    eq = np.cumprod(1 + np.maximum(acc, -1))
    mdd = (eq / np.maximum.accumulate(eq) - 1).min() if len(eq) else 0
    capped = (f / tr["d"].to_numpy() > cap).mean() if len(tr) else 0
    return eq[-1] if len(eq) else 1.0, mdd, capped


def max_streak(r):
    best = cur = 0
    for x in r:
        cur = cur + 1 if x <= 0 else 0
        best = max(best, cur)
    return best


def summarize(tr, sym):
    rows = []
    periods = [("전체", np.ones(len(tr), bool))]
    if sym in ("BTCUSDT", "ETHUSDT", "SOLUSDT"):
        periods = [("2022~24", (tr.fill_ts < IS_END).to_numpy()), ("2025~26", (tr.fill_ts >= IS_END).to_numpy())]
    for pname, m in periods:
        g = tr[m]
        if len(g) == 0:
            continue
        r = g["ret"].to_numpy()
        w, ls = r[r > 0], r[r <= 0]
        row = dict(기간=pname, 거래수=len(g), 승률=round((r > 0).mean() * 100, 1),
                   평균R=round(g["R"].mean(), 2), 손익비=round(w.mean() / -ls.mean(), 2) if len(w) and len(ls) else np.nan,
                   최대연패=max_streak(r), 손절폭중앙=round(g["d"].median() * 100, 2),
                   수수료R=round(((MAKER + TAKER) / g["d"]).median(), 2))
        for f in (0.01, 0.02):
            eq, mdd, capped = account(g, f, CAP[sym])
            row[f"계좌({int(f*100)}%위험)"] = f"x{eq:.2f}"
            row[f"낙폭({int(f*100)}%)"] = f"{mdd*100:.0f}%"
        row["레버리지한도걸림"] = f"{account(g, 0.01, CAP[sym])[2]*100:.0f}%"
        rows.append(row)
    return rows


if __name__ == "__main__":
    syms = sys.argv[1].split(",") if len(sys.argv) > 1 else ["BTCUSDT", "ETHUSDT", "SOLUSDT", "SOXLUSDT", "SNDKUSDT", "MUUSDT", "SKHYNIXUSDT"]
    all_tr, rows = [], []
    for sym in syms:
        for tf in ["5min", "15min"]:
            for N in [3, 5]:
                for mode in ["전량", "반익반본"]:
                    tr = run_symbol(sym, tf, N, mode)
                    if tr.empty:
                        continue
                    all_tr.append(tr)
                    for r in summarize(tr, sym):
                        rows.append(dict(종목=sym.replace("USDT", ""), 봉=tf.replace("min", "분"), N=N, 익절=mode, **r))
                    print("done", sym, tf, N, mode, len(tr), flush=True)
    res = pd.DataFrame(rows)
    pd.concat(all_tr).to_parquet(os.path.join(REPORTS, "smc_d_trades.parquet"))
    res.to_csv(os.path.join(REPORTS, "smc_d_summary.csv"), index=False)
    pd.set_option("display.width", 260)
    pd.set_option("display.max_columns", 30)
    print(res.to_string(index=False))
