"""초 단위 청산 추종 검증 (양방향).

롱 대량청산 -> 숏 / 숏 대량청산 -> 롱
데이터: 실제 청산(Tardis 무료 샘플: 매달 1일, 바이낸스+바이비트, 1/1000초) + 바이낸스 선물 전체 체결(aggTrades)
진입: 청산 합계가 기준을 넘은 초(감지) + L초 뒤 가격
비용: 진입·청산 각 0.07% (테이커 0.05% + 슬리피지 0.02%) = 왕복 0.14%
검증: 앞(2022~2024.06) / 뒤(2024.07~2026.11) 나눠서 둘 다 플러스인지 확인
"""
import glob
import io
import os
import re
import sys
import zipfile

import numpy as np
import pandas as pd

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from common import DATA, REPORTS  # noqa: E402

RAW = os.path.join(DATA, "raw")
COST = 0.0014
SPLIT = pd.Timestamp("2024-07-01", tz="UTC").value // 10**9


def sec_prices(sym):
    cache = os.path.join(DATA, f"sec_{sym}.parquet")
    if os.path.exists(cache):
        return pd.read_parquet(cache)
    out = []
    for f in sorted(glob.glob(os.path.join(RAW, "aggtrades", f"{sym}-aggTrades-*.zip"))):
        with zipfile.ZipFile(f) as z:
            raw = z.read(z.namelist()[0])
        hdr = not raw[:1].isdigit()
        d = pd.read_csv(io.BytesIO(raw), header=0 if hdr else None, usecols=[1, 5])
        d.columns = ["price", "t"]
        t = d["t"].astype("int64")
        t = np.where(t > 1e14, t // 1000, t)
        d["s"] = t // 1000
        g = d.groupby("s")["price"].agg(["last", "max", "min"])
        out.append(g)
        print("  ", os.path.basename(f), len(g), flush=True)
    df = pd.concat(out).sort_index()
    df = df[~df.index.duplicated()]
    df.columns = ["close", "high", "low"]
    df.to_parquet(cache)
    return df


def liqs(coin):
    files = {}
    for f in glob.glob(os.path.join(RAW, "tardis", "*.csv.gz")):
        ex, sym, d = re.match(r".*/(.+?)_(.+?)_(\d{4}-\d{2}-\d{2})", f).groups()
        if sym in (coin, "PERPETUALS") and ((ex, d) not in files or sym == coin):
            files[(ex, d)] = f
    rows = []
    for (ex, d), f in files.items():
        x = pd.read_csv(f, usecols=["symbol", "timestamp", "side", "price", "amount"])
        x = x[x.symbol == coin]
        rows.append(pd.DataFrame({"s": x.timestamp.astype("int64") // 10**6, "usd": x.price * x.amount,
                                  "long_liq": x.side == "sell"}))
    return pd.concat(rows)


def full_seconds(px):
    """초 단위 연속 배열 (체결 없는 초는 직전 가격)."""
    idx = px.index.to_numpy()
    days = np.unique(idx // 86400)
    secs = np.concatenate([np.arange(d * 86400, (d + 1) * 86400) for d in days])
    p = px.reindex(secs)
    p["close"] = p["close"].ffill().bfill()
    p["high"] = p["high"].fillna(p["close"])
    p["low"] = p["low"].fillna(p["close"])
    return secs, p["close"].to_numpy(), p["high"].to_numpy(), p["low"].to_numpy()


def events(lq, secs, side_long, W, T, cooldown=600):
    """롱청산(side_long=True) 또는 숏청산 이벤트 감지 초 목록."""
    x = lq[lq.long_liq == side_long].groupby("s").usd.sum()
    arr = pd.Series(0.0, index=secs)
    common = x.index.intersection(arr.index)
    arr.loc[common] = x.loc[common].to_numpy()
    v = arr.to_numpy()
    cs = np.concatenate([[0], np.cumsum(v)])
    roll = cs[W:] - cs[:-W]                       # 끝이 i+W-1 인 W초 합계
    hit = np.flatnonzero(roll >= T) + W - 1
    out, last = [], -10**12
    day = secs // 86400
    for i in hit:
        if secs[i] - last >= cooldown and i - W + 1 >= 0 and day[i - W + 1] == day[i]:
            out.append(i)
            last = secs[i]
    return np.array(out, dtype=int), v


def run():
    P = {s: full_seconds(sec_prices(s)) for s in ["BTCUSDT", "ETHUSDT"]}
    L = {c: liqs(c) for c in ["BTCUSDT", "ETHUSDT"]}
    pairs = [("BTCUSDT", "BTCUSDT"), ("BTCUSDT", "ETHUSDT"), ("ETHUSDT", "ETHUSDT")]
    HOLDS = [10, 30, 60, 180, 300, 900]
    TPSL = [(0.002, 0.002), (0.003, 0.003), (0.005, 0.005), (0.005, 0.0025), (0.01, 0.005)]
    QUIET = [15, 30]
    rows = []
    for sig, tgt in pairs:
        secs_s, _, _, _ = P[sig]
        secs_t, C, H, Lo = P[tgt]
        pos_t = {s: i for i, s in enumerate(secs_t)} if False else None
        for side_long in (True, False):
            d = -1 if side_long else 1                      # 롱청산 -> 숏(-1), 숏청산 -> 롱(+1)
            for W in (10, 30, 60):
                for T in (250_000, 500_000, 1_000_000, 2_000_000):
                    ev, vol = events(L[sig], secs_s, side_long, W, T)
                    if len(ev) < 5:
                        continue
                    ev_secs = secs_s[ev]
                    for lat in (1, 5):
                        j0 = np.searchsorted(secs_t, ev_secs + lat)
                        ok = (j0 + 900 < len(secs_t)) & (secs_t[np.minimum(j0, len(secs_t) - 1)] == ev_secs + lat)
                        j0 = j0[ok]
                        es = ev_secs[ok]
                        if len(j0) < 5:
                            continue
                        E = C[j0]
                        res = {}
                        for h in HOLDS:
                            res[f"{h}초"] = d * (C[j0 + h] / E - 1)
                        for tp, sl in TPSL:
                            r = np.empty(len(j0))
                            for k, j in enumerate(j0):
                                hh, ll = H[j + 1:j + 901] / E[k] - 1, Lo[j + 1:j + 901] / E[k] - 1
                                fav = -ll if d < 0 else hh
                                adv = hh if d < 0 else -ll
                                i_tp = np.argmax(fav >= tp) if (fav >= tp).any() else 10**9
                                i_sl = np.argmax(adv >= sl) if (adv >= sl).any() else 10**9
                                if i_sl <= i_tp and i_sl < 10**9:
                                    r[k] = -sl
                                elif i_tp < 10**9:
                                    r[k] = tp
                                else:
                                    r[k] = d * (C[j + 900] / E[k] - 1)
                            res[f"익{tp*100:.1f}/손{sl*100:.2f}"] = r
                        # 청산이 Q초 동안 멈추면 탈출 (신호 코인 기준)
                        sig_pos = np.searchsorted(secs_s, es + lat)
                        for Q in QUIET:
                            r = np.empty(len(j0))
                            for k in range(len(j0)):
                                a = sig_pos[k]
                                seg = vol[a:a + 900] > 0
                                quiet_end = 899
                                run_ = 0
                                for t_ in range(len(seg)):
                                    run_ = 0 if seg[t_] else run_ + 1
                                    if run_ >= Q:
                                        quiet_end = t_
                                        break
                                r[k] = d * (C[j0[k] + quiet_end] / E[k] - 1)
                            res[f"청산멈춤{Q}초"] = r
                        is_mask = es < SPLIT
                        for ex_name, r in res.items():
                            net = r - COST
                            for per, m in (("앞", is_mask), ("뒤", ~is_mask), ("전체", np.ones(len(r), bool))):
                                if m.sum() == 0:
                                    continue
                                g = net[m]
                                rows.append(dict(신호=sig[:3], 매매=tgt[:3], 방향="롱청산→숏" if side_long else "숏청산→롱",
                                                 창=W, 기준=T, 지연=lat, 청산=ex_name, 기간=per, n=len(g),
                                                 승률=(g > 0).mean() * 100, 평균=g.mean() * 100, 그로스=(r[m]).mean() * 100,
                                                 t값=g.mean() / (g.std(ddof=1) / np.sqrt(len(g))) if len(g) > 2 and g.std() > 0 else np.nan))
            print("done", sig, tgt, flush=True)
    res = pd.DataFrame(rows)
    res.to_parquet(os.path.join(REPORTS, "liq_seconds.parquet"))
    return res


if __name__ == "__main__":
    res = run()
    piv = res.pivot_table(index=["신호", "매매", "방향", "창", "기준", "지연", "청산"], columns="기간",
                          values=["n", "승률", "평균", "그로스", "t값"]).reset_index()
    piv.columns = [a if not b else f"{a}_{b}" for a, b in piv.columns]
    both = piv[(piv["평균_앞"] > 0) & (piv["평균_뒤"] > 0) & (piv["n_앞"] >= 10) & (piv["n_뒤"] >= 10)]
    print("조합 수:", len(piv), "| 앞·뒤 모두 플러스(각 10건 이상):", len(both))
    pd.set_option("display.width", 260)
    pd.set_option("display.max_columns", 30)
    cols = ["신호", "매매", "방향", "창", "기준", "지연", "청산", "n_앞", "승률_앞", "평균_앞", "n_뒤", "승률_뒤", "평균_뒤", "평균_전체", "t값_전체", "그로스_전체"]
    print(both.sort_values("t값_전체", ascending=False)[cols].head(25).round(2).to_string(index=False))
    print("\n[그로스(수수료 전) 평균 분포 - 전체 기간, 방향별]")
    allp = piv[piv["n_전체"] >= 20]
    print(allp.groupby("방향")["그로스_전체"].describe(percentiles=[.1, .5, .9]).round(3).to_string())
