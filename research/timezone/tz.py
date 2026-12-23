"""시차 매매: 아시아가 낮에 매긴 값과 미국 개장가의 차이. 인자: 저장 폴더"""
import sys, time, os, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore"); D = sys.argv[1]
sys.path.insert(0, "/home/user/claude-code-project/bot"); import nasdaq_bot as NB; from concurrent.futures import ThreadPoolExecutor
def get(t, tz):
    f = f"{D}/{t.replace('^', '_')}.pkl"
    if os.path.exists(f): return pd.read_pickle(f)
    r = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{t.replace('^', '%5E')}?period1=900000000&period2={int(time.time())}&interval=1d")["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    x = pd.DataFrame({k: q[k] for k in ("open", "high", "low", "close")}, index=pd.to_datetime(pd.to_datetime(r["timestamp"], unit="s", utc=True).tz_convert(tz).date)); x["adj"] = r["indicators"].get("adjclose", [{"adjclose": q["close"]}])[0]["adjclose"]
    x = x.dropna(); x = x[~x.index.duplicated(keep="last")]; k = x.adj / x.close
    for c in ("open", "high", "low"): x[c] *= k
    x["close"] = x.adj; x = x[(x.open > 0) & (x.close > 0)]; x.to_pickle(f); return x
K, T, J, H, N = "Asia/Seoul", "Asia/Taipei", "Asia/Tokyo", "Asia/Hong_Kong", "America/New_York"
S = {"005930.KS": K, "000660.KS": K, "^KS11": K, "2330.TW": T, "^TWII": T, "8035.T": J, "6857.T": J, "^N225": J, "^HSI": H, "SOXX": N, "SOXL": N, "SOXS": N, "EWY": N, "EWT": N, "EWJ": N, "FXI": N}
with ThreadPoolExecutor(8) as ex: X = dict(zip(S, ex.map(lambda t: get(t, S[t]), S)))
def feat(us, asia, W=250):
    u = X[us]; d = u.index; O = pd.DataFrame({"pc": u.close.shift(1), "o": u.open, "h": u.high, "l": u.low, "c": u.close, "gap": u.open / u.close.shift(1) - 1, "ur": u.close.pct_change().shift(1)}, index=d); prev = pd.Series(d, d).shift(1); a = []
    for t in asia:
        c = X[t].close; now = c.reindex(d); base = pd.Series(c.reindex(c.index.union(d)).ffill().reindex(prev.values).values, d); a.append(now / base - 1)
    O["a"] = pd.concat(a, axis=1).mean(axis=1, skipna=False); return O.dropna()
def sig(O, cols, W=250):
    A = np.column_stack([np.ones(len(O))] + [O[c].values for c in cols]); y = O.gap.values; p = np.full(len(O), np.nan); s = p.copy()
    for i in range(W, len(O)): b = np.linalg.lstsq(A[i - W:i], y[i - W:i], rcond=None)[0]; p[i] = A[i] @ b; s[i] = (y[i - W:i] - A[i - W:i] @ b).std()
    Q = O.copy(); Q["p"] = p; Q["z"] = (y - p) / s; return Q.dropna()
def trades(Q, k=1., L=3, fee=.002):
    e = lambda x, s: 1 + s * L * (x / Q.pc - 1); tg = Q.pc * (1 + Q.p); lo, sh = Q.z <= -k, Q.z >= k
    xl = np.where(Q.h >= tg, tg, Q.c); xs = np.where(Q.l <= tg, tg, Q.c); rl = e(xl, 1) / e(Q.o, 1) - 1 - fee; rs = e(xs, -1) / e(Q.o, -1) - 1 - fee
    return rl[lo], rs[sh], (Q.h >= tg)[lo].mean(), (Q.l <= tg)[sh].mean()
def f(r):
    r = np.asarray(r); g, l = r[r > 0].mean(), -r[r <= 0].mean(); return f"{len(r)}번 승 {(r > 0).mean():.0%} 손익비 {g / l:.2f} 본전 {1 / (1 + g / l):.0%} 평균 {r.mean():+.2%} t {r.mean() / r.std() * len(r) ** .5:+.1f}"
if __name__ == "__main__":
    O = feat("SOXX", ["005930.KS", "000660.KS"]); Q = sig(O, ["a", "ur"]); print("기간", Q.index[0].date(), "~", Q.index[-1].date(), len(Q), "| 갭과 한국 수익 상관", round(O.gap.corr(O.a), 2)); c5 = Q.index[-1] - pd.DateOffset(years=5)
    l, s, tl, ts = trades(Q); print("SOXL", f(l), f"목표 닿음 {tl:.0%}", "\n   최근5년", f(l[l.index >= c5]), "\n   그 전 ", f(l[l.index < c5])); print("SOXS", f(s), f"목표 닿음 {ts:.0%}", "\n   최근5년", f(s[s.index >= c5]), "\n   그 전 ", f(s[s.index < c5])); b = pd.concat([l, s]).sort_index(); print("합계", f(b)); print("수수료 전 평균 SOXL", f"{l.mean() + .002:+.2%}", "SOXS", f"{s.mean() + .002:+.2%}")
    al = (1 + 3 * (Q.c / Q.pc - 1)) / (1 + 3 * (Q.o / Q.pc - 1)) - 1 - .002; print("아무 날 개장 매수 종가 매도", f(al)); G = Q.copy(); G["p"] = 0.; G["z"] = Q.gap / Q.gap.rolling(250).std().shift(1); G = G.dropna(); gl, gs, *_ = trades(G); print("한국 없이 갭 하락 매수", f(gl), "\n한국 없이 갭 상승 숏 ", f(gs))
    for k in (.5, 1.5, 2): l2, s2, *_ = trades(Q, k); print("기준", k, "SOXL", f(l2), "| SOXS", f(s2))
    R = X["SOXL"]; q = l.index.intersection(R.index); m = Q.loc[q]; hit = m.h >= m.pc * (1 + m.p); print("실제 SOXL 개장→종가(목표 못 닿은 날)", f"{(R.close / R.open - 1).loc[q][~hit].mean():+.2%}", "계산", f"{(l.loc[q][~hit] + .002).mean():+.2%}")
    print("\n안 쓴 짝 (3배, 수수료 뺌)")
    for n, us, a in (("TSMC→SOXX", "SOXX", ["2330.TW"]), ("도쿄일렉트론→SOXX", "SOXX", ["8035.T"]), ("어드반테스트→SOXX", "SOXX", ["6857.T"]), ("코스피→EWY", "EWY", ["^KS11"]), ("대만→EWT", "EWT", ["^TWII"]), ("닛케이→EWJ", "EWJ", ["^N225"]), ("항셍→FXI", "FXI", ["^HSI"])):
        q = sig(feat(us, a), ["a", "ur"]); l, s, *_ = trades(q); print(f"  {n:16s} 롱 {f(l)} | 숏 {f(s)}")
