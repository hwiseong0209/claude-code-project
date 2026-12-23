"""사용자 방식(꺾일 때 매도)과 내 시험(+1% 매도)의 차이. R17 사용 + 산 뒤 최고점."""
import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/koru/t14.py").read().split("rows = []")[0]); R = pd.read_pickle(f"{SP}/koru/R17.pkl"); q = R[(R.av >= .013) & (R.mn > 0)].drop_duplicates("d").copy(); hi, tm = [], []
for x, h in zip(q.d, q.h):
    k = day(x, B) if x >= B.index[0].date() else day(x, E, 3); k = day(x, yk) if k is None else k; w = k.reindex(pd.date_range(T(x, "09:00"), T(x, "09:59"), freq="1min")).ffill(); z = w[T(x, h):T(x, "09:29")]; hi.append(z.h.max() / w.o[T(x, h)] - 1); tm.append(f"{z.h.idxmax():%H:%M}")
q["최고30"], q["최고시각"] = hi, tm; cut = pd.Timestamp("2026-10-01").date()
for n, s in (("6월~12월", q), ("10월~12월", q[q.d >= cut]), ("6~9월", q[q.d < cut])):
    for m in ("익1", "익2", "꺾"): v = s[m]; print(n, m, g(v), "이긴 수", (v > 0).sum(), f"이길때 {v[v>0].mean():+.2%} 질때 {v[v<=0].mean():+.2%} | 수수료 전 이길때 {v[v>0].mean()+FEE:+.2%} | 1% 넘게(수수료 뒤) 번 날 {(v>=.01).sum()}")
    print("   30분까지 최고점이 +1.2%(수수료 뒤 +1%) 넘은 날", f"{(s.최고30>=.012).sum()}/{len(s)}", "최고점 중간값", f"{s.최고30.median():+.1%}")
s = q[q.d >= cut]; print(s[["d", "h", "av", "익1", "익2", "꺾", "lo", "최고30", "최고시각"]].assign(**{c: (s[c] * 100).round(1) for c in ("av", "익1", "익2", "꺾", "lo", "최고30")}).to_string(index=False))
