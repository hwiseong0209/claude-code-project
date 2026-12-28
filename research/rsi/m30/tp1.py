"""12/28 사용자 질문: 속슬 30분봉 RSI 25 이하에 사서 1%만 먹고 나오기. 1분봉으로 순서를 따짐. 익절 = 수수료 0.2% 빼고 1% 남는 가격(+1.2%)에 지정가, 손절도 걸어 둔 주문(같은 1분에 둘 다 닿으면 손절로 봄). 비교 = 아무 때나 사서 같은 방법.
결과: 손절 -20%면 128번 승 93%인데 평균 -0.36%(본전에 95% 필요), 손절 -5%면 승 80% 평균 -0.11%(84% 필요). 아무 때나 사도 승률이 같음(94%, 80%) -> 쓰지 않음."""
import sys; sys.dont_write_bytecode = True; sys.path.insert(0, "/home/user/claude-code-project/research/rsi/m30"); sys.argv = sys.argv[:2]
import io, contextlib
with contextlib.redirect_stdout(io.StringIO()): from rsi25 import *
T = m.index; H, L_, O_, C_ = (m[x].values for x in "hloc")
def go(S, tp, st, one=True):
    """S = 산 때(30분봉 번호)"""
    R = []; free = T[0]
    for i in S:
        t0 = b.index[i] + pd.Timedelta("30min")
        if one and t0 < free: continue
        a = T.searchsorted(t0); p = b.c.values[i]; up, dn = p * (1 + tp + FEE), p * (1 - st) if st else -1.; k, x, w = a, C_[-1], "보유"
        while k < len(T):
            z = slice(k, k + 2000); hu, hd = H[z] >= up, L_[z] <= dn; q = np.flatnonzero(hu | hd)
            if len(q): k += q[0]; x, w = (min(O_[k], dn), "손절") if hd[q[0]] else (max(O_[k], up), "익절"); break
            k += 2000
        k = min(k, len(T) - 1); R.append((t0, x / p - 1 - FEE, w, (T[k] - t0).total_seconds() / 3600)); free = T[k]
    return pd.DataFrame(R, columns="d r w h".split())
g = np.random.default_rng(1); S = first(r, 25); A = np.sort(g.choice(np.arange(100, len(b) - 50), 1500, replace=False))
def line(n, x, y): print(f"{n}: {len(x)}번 승 {(x.r > 0).mean():.1%} 평균 {x.r.mean():+.2%} 걸린 시간 중간 {x.h.median():.1f}시간 평균 {x.h.mean():.0f} 최장 {x.h.max() / 24:.0f}일 하루 안 {(x.h <= 24).mean():.0%} 진 것 {(x.r <= 0).sum()} 전액 {np.prod(1 + x.r) - 1:+.0%} | 아무 때 승 {(y.r > 0).mean():.1%} 평균 {y.r.mean():+.2%}")
for st in (0, .2, .1, .05, .03, .02, .01): line(f"익절 1% 손절 {f'-{st:.0%}' if st else '없음'}", go(S, .01, st), go(A, .01, st, False))
for k in (20, 30): line(f"RSI {k} 익절 1% 손절 -20%", go(first(r, k), .01, .2), go(A, .01, .2, False)); line(f"RSI {k} 익절 1% 손절 -5%", go(first(r, k), .01, .05), go(A, .01, .05, False))
x = go(S, .01, .2); print("손절 -20%일 때 진 것", [(str(d)[:10], f"{v:+.0%}") for d, v, w in zip(x.d, x.r, x.w) if w != "익절"]); print("해마다", {int(k): f"승 {(v > 0).mean():.0%} 평균 {v.mean():+.2%} ({len(v)})" for k, v in x.groupby(x.d.dt.year).r}); n = go(S, .01, 0); print("손절 없을 때 가장 오래 물린 것", n.nlargest(3, "h")[["d", "r", "w", "h"]].to_string())
