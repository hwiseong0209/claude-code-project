"""통계 퀀트 SQ1 (연구용, 봇과 무관)
교과서 도구 5개를 묶어 나스닥100 레버리지 비중을 정한다.
  1) GARCH(1,1)      : 내일 변동성 예측 (최우추정, 분산 타기팅)
  2) 2상태 HMM        : 좋은 국면 / 나쁜 국면 확률 (바움-웰치 EM, 전방 필터만 사용)
  3) 칼만 필터         : 추세(드리프트) 추정, 관측잡음 = GARCH 분산
  4) 시계열 모멘텀      : 1·3·6·12개월 수익 부호 평균 (Moskowitz-Ooi-Pedersen)
  5) 단기 역추세        : 5일 수익 z값
  → 릿지 회귀로 다음 21일 초과수익 예측 μ̂ (21일 퍼지)
  → 하프 켈리(머튼) 비중 L = 0.5 · μ̂ / σ̂²  (0~3배, 3배 = TQQQ 100%)
모든 추정은 매년 1월 1일, 그 전 데이터로만 (워크포워드). 숫자(0.5, 릿지 1.0, 칼만 1e-4, 밴드 0.25)는 미리 정하고 고르지 않음.
사용: python3 sq1.py [ablation]
"""
import sys, os, time, pickle, warnings, numpy as np, pandas as pd
warnings.filterwarnings("ignore")
sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot"]
import final_engine as E, nasdaq_bot as NB

SP = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/sq1"
os.makedirs(SP, exist_ok=True)
CACHE = f"{SP}/mkt.pkl"
KELLY, RIDGE, KAL_Q, BAND, FEE, H = 0.5, 1.0, 1e-4, 0.25, 0.001, 21
OOS0 = 1995


def load():
    if os.path.exists(CACHE):
        return pickle.load(open(CACHE, "rb"))
    _c = {}

    def loader(t):
        tt = "%5ENDX" if t == "%5EIXIC" else t
        if tt not in _c:
            _c[tt] = NB.http_json(f"https://query1.finance.yahoo.com/v8/finance/chart/{tt}?period1=-1420070400&period2={int(time.time())}&interval=1d")
        return _c[tt]
    E.LOADER = loader
    m = E.market("IXIC")
    e21, _ = E.run(m, **NB.PARAMS)
    pickle.dump((m, e21), open(CACHE, "wb"))
    return m, e21


# ---------------------------------------------------------------- 1) GARCH(1,1)
_AL, _BE = np.meshgrid(np.linspace(0.02, 0.20, 19), np.linspace(0.70, 0.985, 20))
GA, GB = _AL.ravel(), _BE.ravel()
_ok = GA + GB < 0.995
GA, GB = GA[_ok], GB[_ok]


def garch_fit(x):
    mu = x.mean(); x = x - mu; v = x.var(); om = v * (1 - GA - GB)
    s2 = np.full(GA.shape, v); ll = np.zeros(GA.shape)
    for xt in x:
        ll -= 0.5 * (np.log(s2) + xt * xt / s2)
        s2 = om + GA * xt * xt + GB * s2
    k = int(ll.argmax())
    return dict(a=GA[k], b=GB[k], v=v, mu=mu)


def garch_path(x, th):
    """out[t] = t 종가에 예측한 t+1 분산"""
    om = th["v"] * (1 - th["a"] - th["b"]); s2 = th["v"]; out = np.empty(len(x))
    for t, xt in enumerate(x):
        e = xt - th["mu"]; s2 = om + th["a"] * e * e + th["b"] * s2; out[t] = s2
    return out


# ---------------------------------------------------------------- 2) 2상태 가우시안 HMM
def _emis(x, th):
    return np.stack([np.exp(-0.5 * (x - th["m"][k]) ** 2 / th["v"][k]) / np.sqrt(2 * np.pi * th["v"][k]) for k in (0, 1)], 1) + 1e-300


def hmm_fit(x, th=None, it=60):
    if th is None:
        s = x.std()
        th = dict(m=np.array([0.08, -0.15]), v=np.array([(0.7 * s) ** 2, (1.8 * s) ** 2]),
                  A=np.array([[0.99, 0.01], [0.03, 0.97]]), p=np.array([0.5, 0.5]))
    T = len(x)
    for _ in range(it):
        B = _emis(x, th); A = th["A"]
        al = np.empty((T, 2)); c = np.empty(T)
        a = th["p"] * B[0]; c[0] = a.sum(); al[0] = a / c[0]
        for t in range(1, T):
            a = (al[t - 1] @ A) * B[t]; c[t] = a.sum(); al[t] = a / c[t]
        be = np.empty((T, 2)); be[-1] = 1.0
        for t in range(T - 2, -1, -1):
            be[t] = (A @ (B[t + 1] * be[t + 1])) / c[t + 1]
        g = al * be; g /= g.sum(1, keepdims=True)
        xi = (al[:-1, :, None] * A[None] * (B[1:] * be[1:])[:, None, :]) / c[1:, None, None]
        A2 = xi.sum(0); A2 /= A2.sum(1, keepdims=True)
        w = g.sum(0); mm = (g * x[:, None]).sum(0) / w; vv = (g * (x[:, None] - mm) ** 2).sum(0) / w
        th = dict(m=mm, v=np.maximum(vv, 1e-6), A=A2, p=g[0])
    return th


def hmm_filter(x, th):
    """좋은 국면(평균 높은 쪽) 확률, 그날까지 데이터만"""
    B = _emis(x, th); A = th["A"]; good = int(np.argmax(th["m"]))
    out = np.empty(len(x)); a = th["p"] * B[0]; a = a / a.sum(); out[0] = a[good]
    for t in range(1, len(x)):
        a = (a @ A) * B[t]; a = a / a.sum(); out[t] = a[good]
    return out


# ---------------------------------------------------------------- 3) 칼만 드리프트
def kalman_drift(x, R, q):
    mu, Pv = 0.0, 1e-6; out = np.empty(len(x))
    for t in range(len(x)):
        Rt = R[t - 1] if t else R[0]
        Pv += q; K = Pv / (Pv + Rt); mu += K * (x[t] - mu); Pv *= (1 - K); out[t] = mu
    return out


# ---------------------------------------------------------------- 신호 만들기 (워크포워드)
def build(m, use=("garch", "hmm", "trend", "rev"), lo=0.0):
    idx = m["idx"]; P = m["P"].astype(float)
    lr = np.log(P).diff().fillna(0).to_numpy()
    ex = (m["r1"] - m["cash"]).to_numpy()
    fwd = pd.Series(ex).rolling(H).mean().shift(-H).to_numpy()            # t+1..t+21 평균 초과수익
    lp = np.log(P.to_numpy())
    tsm = np.nanmean(np.column_stack([np.sign(lp - np.r_[np.full(h, np.nan), lp[:-h]]) for h in (21, 63, 126, 252)]), 1)
    rv20 = pd.Series(lr).rolling(20).var().bfill().to_numpy()
    years = idx.year.to_numpy()
    L = np.full(len(idx), np.nan); diag = {}
    th_h = None
    for Y in range(OOS0, years.max() + 1):
        tr = years < Y
        th_g = garch_fit(lr[tr][1:])
        s2 = garch_path(lr, th_g) if "garch" in use else rv20
        th_h = hmm_fit(lr[tr][1:] * 100, th_h, it=60 if th_h is None else 12)
        pg = hmm_filter(lr * 100, th_h)
        kal = kalman_drift(lr, s2, KAL_Q * lr[tr].var())
        z5 = (pd.Series(lr).rolling(5).sum().to_numpy()) / np.sqrt(5 * s2)
        cols = []
        if "hmm" in use: cols.append(pg - 0.5)
        if "trend" in use: cols += [tsm, kal / np.sqrt(s2)]
        if "rev" in use: cols.append(z5)
        X = np.column_stack(cols)
        n_tr = int(tr.sum()); fit = np.zeros(len(idx), bool); fit[260:max(n_tr - H, 260)] = True
        fit &= ~np.isnan(X).any(1) & ~np.isnan(fwd)
        mx, sx = X[fit].mean(0), X[fit].std(0) + 1e-12
        Z = (X - mx) / sx; yb = fwd[fit].mean(); n = fit.sum()
        beta = np.linalg.solve(Z[fit].T @ Z[fit] / n + RIDGE * np.eye(Z.shape[1]), Z[fit].T @ (fwd[fit] - yb) / n)
        cur = years == Y
        mu_hat = yb + Z[cur] @ beta
        L[cur] = np.clip(KELLY * mu_hat / s2[cur], lo, 3.0)
        diag[Y] = dict(garch=(round(th_g["a"], 3), round(th_g["b"], 3)), hmm_m=np.round(th_h["m"], 3), hmm_sd=np.round(np.sqrt(th_h["v"]), 2),
                       beta=np.round(beta * 1e4, 2), last=dict(pg=pg[cur][-1], tsm=tsm[cur][-1], kal=kal[cur][-1] / np.sqrt(s2[cur][-1]),
                       z5=z5[cur][-1], vol=np.sqrt(s2[cur][-1] * 252), mu=mu_hat[-1] * 252, L=L[cur][-1]))
    return pd.Series(L, idx), diag


# ---------------------------------------------------------------- 백테스트 (엔진과 같은 수익 혼합)
def _w(L):
    if L < 0: return np.array([1 + L, 0, 0, 0, -L])
    if L <= 1: return np.array([1 - L, L, 0, 0, 0])
    if L <= 2: return np.array([0, 2 - L, L - 1, 0, 0])
    return np.array([0, 0, 3 - L, L - 2, 0])


def backtest(m, Ls, lag=1, band=BAND, fee=FEE):
    R = np.column_stack([m["cash"], m["r1"], m["r2"], m["r3"], m["ri"]]).astype(float)
    Lv = Ls.to_numpy(); n = len(Lv); eq = np.empty(n); e, cur = 1.0, 0.0; w = _w(0.0); lev = np.empty(n)
    for t in range(n):
        if t:
            e *= 1 + float(w @ R[t])
        j = t - (lag - 1)
        tg = Lv[j] if j >= 0 and not np.isnan(Lv[j]) else 0.0
        if abs(tg - cur) >= band or (tg == 0 and cur != 0):
            w2 = _w(tg); e *= 1 - fee * np.abs(w2[1:] - w[1:]).sum(); w, cur = w2, tg
        eq[t] = e; lev[t] = cur
    return pd.Series(eq, Ls.index), pd.Series(lev, Ls.index)


def stats(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]
    y = (e.index[-1] - e.index[0]).days / 365.25; r = e.pct_change().dropna()
    yr = e.resample("YE").last().pct_change().dropna()
    return dict(cagr=((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100, mdd=(e / e.cummax() - 1).min() * 100,
                sharpe=r.mean() / r.std() * np.sqrt(252), worst=yr.min() * 100 if len(yr) else np.nan)


PER = (("1995-01-03", None, "1995~"), ("2002-01-02", None, "2002~"), ("2010-02-12", None, "2010~"),
       ("2018-01-02", None, "2018~"), ("2024-12-19", None, "최근2년"))


def line(nm, e):
    s = [stats(e, a, b) for a, b, _ in PER]
    return f"{nm:22s} " + " | ".join(f"{l} {x['cagr']:6.1f}%/{x['mdd']:6.1f}% S{x['sharpe']:.2f}" for (_, _, l), x in zip(PER, s))


if __name__ == "__main__":
    m, e21 = load()
    idx = m["idx"]
    print("데이터", idx[0].date(), "~", idx[-1].date(), flush=True)
    t0 = time.time()
    L, diag = build(m)
    eq, lev = backtest(m, L)
    print(f"(신호 계산 {time.time() - t0:.0f}초)", flush=True)
    pickle.dump(dict(L=L, eq=eq, lev=lev, diag=diag), open(f"{SP}/sq1_main.pkl", "wb"))
    qqq = (1 + m["r1"]).cumprod(); tq = (1 + m["r3"]).cumprod()
    print(line("나스닥100 보유(1배)", qqq)); print(line("3배 계속 보유", tq)); print(line("v21", e21)); print(line("SQ1", eq))
    rs, rv = eq.pct_change().fillna(0), e21.pct_change().fillna(0)
    combo = (1 + 0.5 * rs + 0.5 * rv).cumprod()
    print(line("SQ1 50 + v21 50", combo))
    oos = idx >= "1995-01-03"
    print(f"SQ1 평균 비중 {lev[oos].mean():.2f}배(3배=TQQQ 100%), 0배인 날 {(lev[oos] == 0).mean() * 100:.0f}%, 3배인 날 {(lev[oos] >= 2.99).mean() * 100:.0f}%, "
          f"일수익 상관(v21) {np.corrcoef(rs[oos], rv[oos])[0, 1]:.2f}", flush=True)
    for Y in (OOS0, 2002, 2010, 2018, idx.year.max()):
        print(Y, {k: v for k, v in diag[Y].items() if k != "last"})
    print("지금:", {k: round(float(v), 3) for k, v in diag[idx.year.max()]["last"].items()}, flush=True)
