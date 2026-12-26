"""12/26 사용자 생각: 봉 끝나기 5분 전 매수. 결과 보기 전 기준: 두 해 모두 지금(봉 끝난 뒤)보다 평균이 높고, 3·10·15·20·30분 전도 같은 방향이면 바꿀 가치 있음.
지금 방식 = 봉 끝 1분 뒤 알림, 2분 뒤 체결. 미리 방식 = m분 전 가격으로 RSI를 계산해 알림, 2분 뒤 체결. 체결 불리함·수수료는 live.py와 같음."""
import sys, os, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from core import *
J = pd.read_pickle(f"{SP}/x/J.pkl"); p = P(J); zt = pd.DatetimeIndex(p.zt); N = 14; M1 = pd.Timedelta(minutes=1)
def slip(t): m = t.hour * 60 + t.minute; return .0005 if 570 <= m < 960 else .0015 if 240 <= m < 1200 else .004
x = np.diff(p.c, prepend=p.c[0]); UU, WW = np.zeros(p.n), np.zeros(p.n); UU[N], WW[N] = np.clip(x, 0, None)[1:N + 1].mean(), np.clip(-x, 0, None)[1:N + 1].mean()
for i in range(N + 1, p.n): UU[i] = (UU[i - 1] * 13 + max(x[i], 0)) / 14; WW[i] = (WW[i - 1] * 13 + max(-x[i], 0)) / 14
def prov(i, m):
    """봉 끝 m분 전 가격과 그때 RSI. 그 봉에 아직 거래가 없으면 None"""
    k = zt.searchsorted(p.e[i] - m * M1) - 1
    if k < p.K[i - 1]: return None
    q = p.zc[k]; d = q - p.c[i - 1]; u, w = (UU[i - 1] * 13 + max(d, 0)) / 14, (WW[i - 1] * 13 + max(-d, 0)) / 14; return q, 100 * u / (u + w) if u + w else 50
def fill(t, side): k = min(zt.searchsorted(t), len(zt) - 1); return k, p.zo[k] * (1 + side * slip(zt[k]))
def run(mb=0, ms=0, catch=False, human=2, cancel=False):
    """cancel: 미리 샀는데 봉이 30 위로 끝나면 끝난 뒤 바로 팔고 다음 봉부터 다시 기다림. mb/ms: 매수/매도를 봉 끝 몇 분 전에 판단(0=봉 끝난 뒤). catch: 미리 못 잡은 신호는 봉 끝난 뒤에라도 매수"""
    T = []; i = 30; armed = True
    def look(i, m):
        if m: a = prov(i, m); return (a[0], a[1], p.e[i] - m * M1) if a else None
        return (p.c[i], p.r[i], p.e[i] + M1) if p.h[i] else None
    while i < p.n - 1:
        if p.r[i - 1] > 30: armed = True
        s = look(i, mb); fake = False
        if not (armed and s and s[1] <= 30):
            s = look(i, 0) if catch and mb else None
            if not (armed and s and s[1] <= 30):
                if p.r[i] > 30: armed = True
                i += 1; continue
        elif mb: fake = p.r[i] > 30
        p1, r1, t = s; k1, f1 = fill(t + human * M1, 1); av = p1; f2 = None; lim = p1 * (1 - .2); j = i; seen = False; why = "보유"; kx, fx = len(zt) - 1, p.zc[-1]; k0 = zt.searchsorted(t)
        if fake and cancel: kx, fx = fill(p.e[i] + (1 + human) * M1, -1); T.append((p.e[i], .5 * (fx / f1 - 1 - FEE), '취소', True, f1, False)); armed = True; i += 1; continue
        while j + 1 < p.n:
            j += 1; a, b = (k0 if j == i + 1 else p.K[j - 1]), p.K[j]; q = p.zc[a:b]; w = np.where(q <= lim)[0]; z = look(j, ms); kz = zt.searchsorted(z[2]) if z else 0; sell = z and z[1] >= 40 and z[0] / av - 1 - FEE > 0
            if len(w) and not (sell and kz <= a + w[0]): kx, fx = fill(zt[a + w[0]] + (1 + human) * M1, -1); why = "손절"; break
            if sell: kx, fx = fill(z[2] + human * M1, -1); why = "매도"; break
            if p.h[j] and not seen:
                y = look(j, mb)
                if y and y[0] < p.o[j] and y[1] <= 26 and y[1] < r1 and y[0] < p1: k2, f2 = fill(y[2] + human * M1, 1); av = 2 / (1 / p1 + 1 / y[0])
                seen = True
        v = .5 * (fx / f1 - 1 - FEE) + (.5 * (fx / f2 - 1 - FEE) if f2 else 0); T.append((p.e[i], v, why, fake, f1, bool(f2))); armed = why == "매도"; i = j + 1
    return pd.DataFrame(T, columns="d r why fake f1 add".split())
def show(n, t): m = t.d < "2025-12-24"; k = t.fake; print(f"{n:26s}", st(t.r), f"| 앞해 {t.r[m].mean():+.2%} 뒷해 {t.r[~m].mean():+.2%} | 가짜 {int(k.sum())}번" + (f" 평균 {t.r[k].mean():+.2%}" if k.any() else ""))
if __name__ == "__main__":
    A = run(); show("지금(봉 끝난 뒤)", A)
    for m in (3, 5, 10, 15, 20, 30): show(f"{m}분 전 매수", run(m)); show(f"{m}분 전 + 놓친 것 끝나고", run(m, catch=True))
    show("5분 전 매수·매도 둘 다", run(5, 5)); show("5분 전 매수 + 매도 + 놓친 것", run(5, 5, True))
    B = run(5); a, b = A.set_index("d"), B.set_index("d"); c = a.index.intersection(b.index); print("둘 다 산 것", len(c), "산 가격 차이(5분 전이 싸면 -)", f"평균 {(b.f1[c] / a.f1[c] - 1).mean():+.2%} 중간 {(b.f1[c] / a.f1[c] - 1).median():+.2%}", "| 수익", f"지금 {a.r[c].mean():+.2%} 5분 전 {b.r[c].mean():+.2%}"); print("지금만 산 것", [(str(d)[2:13], f"{v:+.1%}") for d, v in a.r[a.index.difference(b.index)].items()]); print("5분 전만 산 것", [(str(d)[2:13], f"{v:+.1%}", "가짜" if k else "") for d, v, k in zip(b.index, b.r, b.fake) if d not in a.index])
    n = miss = fk = 0; e = []
    for i in range(40, p.n):
        s = prov(i, 5) if p.h[i] else None
        if s and p.r[i - 1] > 30: g, h = s[1] <= 30, p.r[i] <= 30; n += g or h; miss += h and not g; fk += g and not h; e.append(p.c[i] / s[0] - 1)
    print("RSI가 30 아래로 처음 내려간 봉", n, "5분 전에 못 본 것", miss, "5분 전엔 신호였다 취소", fk, "| 마지막 5분 움직임 평균", f"{np.mean(np.abs(e)):.2%}")
