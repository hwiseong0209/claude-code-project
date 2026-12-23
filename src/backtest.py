"""1분봉 기반 이벤트 백테스터 (익절/손절/시간청산, 시장가/지정가 진입).

보수적 가정
- 같은 1분봉 안에서 익절과 손절이 둘 다 닿으면 손절이 먼저 난 것으로 처리
- 지정가 진입은 가격이 지정가를 '뚫고' 내려가야(또는 올라가야) 체결로 인정
- 지정가가 체결된 그 1분봉 안에서는 익절 불가(손절은 가능)
- 손절은 갭으로 손절가를 넘어가면 그 봉 시가로 체결
비용
- 시장가(테이커) 0.05% + 슬리피지 0.02% = 0.07%
- 지정가(메이커) 0.02%
"""
import numpy as np
import pandas as pd

TAKER = 0.0007
MAKER = 0.0002
HMAX = 240


class PathSet:
    """이벤트별로 진입 이후 HMAX개 1분봉 경로(진입가 대비 유리/불리 방향 수익률)."""

    def __init__(self, k, entry_ts, direction, limit_off=0.0, fill_window=15):
        o, h, l, c = (k[x].to_numpy() for x in ["open", "high", "low", "close"])
        idx = k.index
        n = len(entry_ts)
        self.fav = np.full((n, HMAX), np.nan)   # 유리한 방향 최대 이동 (고가 for long)
        self.adv = np.full((n, HMAX), np.nan)   # 불리한 방향 최대 이동
        self.opn = np.full((n, HMAX), np.nan)
        self.cls = np.full((n, HMAX), np.nan)
        self.filled = np.zeros(n, dtype=bool)
        self.entry_px = np.full(n, np.nan)
        self.fill_ts = np.full(n, np.datetime64("NaT"), dtype="datetime64[ns]")
        self.limit = limit_off > 0
        d = np.asarray(direction)  # +1 long, -1 short
        for e, t in enumerate(entry_ts):
            i0 = idx.searchsorted(t)
            if i0 >= len(idx) - HMAX - fill_window:
                continue
            if self.limit:
                lp = o[i0] * (1 - d[e] * limit_off)
                w = slice(i0, i0 + fill_window)
                touch = (l[w] < lp) if d[e] > 0 else (h[w] > lp)
                if not touch.any():
                    continue
                s = i0 + int(np.argmax(touch))
                px = lp
            else:
                s, px = i0, o[i0]
            sl_ = slice(s, s + HMAX)
            if d[e] > 0:
                self.fav[e] = h[sl_] / px - 1
                self.adv[e] = l[sl_] / px - 1
                self.opn[e] = o[sl_] / px - 1
                self.cls[e] = c[sl_] / px - 1
            else:
                self.fav[e] = 1 - l[sl_] / px
                self.adv[e] = 1 - h[sl_] / px
                self.opn[e] = 1 - o[sl_] / px
                self.cls[e] = 1 - c[sl_] / px
            if self.limit:
                self.opn[e, 0] = 0.0  # 체결 봉은 지정가에 체결
            self.filled[e] = True
            self.entry_px[e] = px
            self.fill_ts[e] = idx[s].to_datetime64()

    def run(self, tp, sl, hold):
        """tp/sl: 비율(예 0.005), None이면 미사용. hold: 최대 보유 분."""
        m = self.filled
        fav, adv, opn, cls = self.fav[m, :hold], self.adv[m, :hold], self.opn[m, :hold], self.cls[m, :hold]
        n = fav.shape[0]
        big = hold + 1
        if tp is not None:
            tp_hit = fav >= tp
            if self.limit:
                tp_hit[:, 0] = False
            t_tp = np.where(tp_hit.any(1), tp_hit.argmax(1), big)
        else:
            t_tp = np.full(n, big)
        if sl is not None:
            sl_hit = adv <= -sl
            t_sl = np.where(sl_hit.any(1), sl_hit.argmax(1), big)
        else:
            t_sl = np.full(n, big)
        entry_cost = MAKER if self.limit else TAKER
        ret = np.empty(n)
        exit_bar = np.empty(n, dtype=int)
        reason = np.empty(n, dtype=object)
        rows = np.arange(n)
        is_sl = (t_sl <= t_tp) & (t_sl < big)
        is_tp = (t_tp < t_sl) & (t_tp < big)
        is_time = ~(is_sl | is_tp)
        if sl is not None:
            gap = opn[rows, np.minimum(t_sl, hold - 1)]
            sl_px = np.minimum(-sl, gap)  # 갭 하락 시 시가 체결
            ret[is_sl] = sl_px[is_sl] - entry_cost - TAKER
        ret[is_tp] = tp - entry_cost - MAKER if tp is not None else 0
        ret[is_time] = cls[is_time, hold - 1] - entry_cost - TAKER
        exit_bar[is_sl], exit_bar[is_tp], exit_bar[is_time] = t_sl[is_sl], t_tp[is_tp], hold - 1
        reason[is_sl], reason[is_tp], reason[is_time] = "SL", "TP", "TIME"
        return pd.DataFrame({"fill_ts": self.fill_ts[m], "ret": ret,
                             "bars": exit_bar + 1, "reason": reason})


def stats(r):
    r = np.asarray(r)
    if len(r) == 0:
        return dict(n=0, win=np.nan, avg=np.nan, pf=np.nan, avg_win=np.nan, avg_loss=np.nan, total=np.nan, mdd=np.nan)
    w, ls = r[r > 0], r[r <= 0]
    eq = np.cumsum(r)
    mdd = np.max(np.maximum.accumulate(np.concatenate([[0], eq])) - np.concatenate([[0], eq]))
    return dict(n=len(r), win=len(w) / len(r), avg=r.mean(),
                pf=w.sum() / -ls.sum() if ls.sum() < 0 else np.inf,
                avg_win=w.mean() if len(w) else 0, avg_loss=ls.mean() if len(ls) else 0,
                total=r.sum(), mdd=mdd)
