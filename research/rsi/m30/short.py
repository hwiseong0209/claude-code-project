"""12/28 사용자 질문: 속슬 RSI가 낮을 때 차라리 숏(SOXS)? 신호는 속슬 30·60분봉 RSI(14), 산 것은 SOXS. SOXS 1분봉이 없어 속슬 1분봉으로 만듦(뉴욕 16시 종가 기준 하루 움직임을 뒤집음). 야후 SOXS 60분봉과 비교해 확인. 비용 0.2%.
합격(결과 보기 전): 한 번 평균 플러스, 이웃 RSI도 플러스, 아무 때나 산 SOXS보다 나음.
결과: 불합격. 30분봉은 RSI 21~28 모두 마이너스. 60분봉 26 이하 숏(1% 익절, 손절 -20%)만 91번 승 97% +0.54%인데 21은 -1.50%, 28은 -0.13%라 믿기 어려움."""
import sys, io, contextlib; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/rsi/m30"); sys.argv = sys.argv[:2]
with contextlib.redirect_stdout(io.StringIO()): import rsi25 as Q; from rsi25 import *
import json, urllib.request as U
day = (m.index + pd.Timedelta("8h")).date; g0 = m.groupby(day); ref = g0.c.last().shift(1); base = pd.Series(1., ref.index); chg = (g0.c.last() / ref - 1).fillna(0); base = (1 - chg).cumprod().shift(1).fillna(1.) * 100; R0 = pd.Series(day, m.index).map(ref).fillna(m.o.iloc[0]).values; B0 = pd.Series(day, m.index).map(base).values; inv = lambda x: B0 * (1 - (x / R0 - 1)); s = pd.DataFrame({"o": inv(m.o.values), "h": inv(m.l.values), "l": inv(m.h.values), "c": inv(m.c.values)}, index=m.index)
j = json.load(U.urlopen(U.Request("https://query1.finance.yahoo.com/v8/finance/chart/SOXS?range=730d&interval=60m&includePrePost=false", headers={"User-Agent": "Mozilla/5.0"}), timeout=25))["chart"]["result"][0]; y = pd.Series(j["indicators"]["quote"][0]["close"], pd.to_datetime(j["timestamp"], unit="s", utc=True).tz_convert("America/New_York")).dropna(); y = y[(y.index.minute == 30) & (y.index.hour < 15)]; z = s.c.reindex(y.index + pd.Timedelta("59min"), method="ffill"); a, c = y.pct_change().values, z.pct_change().values; k = (np.abs(a) < .3) & (y.index >= m.index[0] + pd.Timedelta("2D")); print("만든 SOXS와 진짜 시간 수익 상관", round(np.corrcoef(a[k], c[k])[0, 1], 4), "평균 차이", f"{np.mean(c[k] - a[k]):+.4%}")
T = m.index; H, L_, O_, C_ = (s[x].values for x in "hloc")
def go(t0s, tp, st, cap=None, one=True):
    R = []; free = T[0]
    for t0 in t0s:
        if one and t0 < free: continue
        a = T.searchsorted(t0); p = C_[a - 1]; up, dn = p * (1 + tp + FEE) if tp else 9e99, p * (1 - st); e = T.searchsorted(t0 + pd.Timedelta(cap)) if cap else len(T); k, x, w = a, None, "보유"
        while k < e:
            z = slice(k, min(k + 2000, e)); hu, hd = H[z] >= up, L_[z] <= dn; q = np.flatnonzero(hu | hd)
            if len(q): k += q[0]; x, w = (min(O_[k], dn), "손절") if hd[q[0]] else (max(O_[k], up), "익절"); break
            k = z.stop
        k = min(k, len(T) - 1); x = C_[k] if x is None else x; R.append((t0, x / p - 1 - FEE, w)); free = T[k]
    return pd.DataFrame(R, columns="d r w".split())
f = lambda x: f"{len(x)}번 승 {(x.r > 0).mean():.0%} 평균 {x.r.mean():+.2%}"; g = np.random.default_rng(1)
for tf in ("30min", "60min"):
    b = bars(m, tf); r = rsi(b.c).values; at = lambda S: b.index[S] + pd.Timedelta(tf); A = at(np.sort(g.choice(np.arange(100, len(b) - 200), 1200, replace=False))); print("##", tf)
    for n, S in [(f"RSI {k} 이하에 숏", first(r, k)) for k in (21, 24, 26, 28)] + [(f"RSI {k} 이상에 숏", first(-r, -k)) for k in (70, 74, 78)] + [("아무 때", None)]:
        t = A if S is None else at(S); o = S is not None; print(f"{n}: 1% 익절·손절 -20% {f(go(t, .01, .2, one=o))} | 손절 -5% {f(go(t, .01, .05, one=o))} | 4시간 뒤 {f(go(t, 0, .2, '4h', o))} | 하루 뒤 {f(go(t, 0, .2, '1D', o))} | 3일 뒤 {f(go(t, 0, .2, '3D', o))}")
