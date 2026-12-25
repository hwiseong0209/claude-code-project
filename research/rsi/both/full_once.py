"""1차에 전액 vs 절반+추매 절반. 그리고 규칙을 만들 때 안 본 2024년(야후 시간봉, 대략)"""
import sys, os, numpy as np, pandas as pd; sys.dont_write_bytecode = True; SP = sys.argv[1]; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__))); from both import sim, s
J = pd.read_pickle(f"{SP}/x/J.pkl"); Y = pd.read_pickle(f"{SP}/x/yh60.pkl")[0][1]
for n, z in (("1분봉 2년", J), ("야후 2.9년", Y)):
    H = sim(z, "A"); F = sim(z, "A", add=0); F["r"] = F.r * 2
    for k, t in (("절반+추매", H), ("1차에 전액", F)):
        print(n, k, s(t), "| 큰 손실", [(f"{d:%y-%m-%d}", f"{x:+.0%}", f"{2000 * x:+,.0f}만") for d, x in zip(t.d, t.r) if x < -.12]); o = t[t.d < "2024-12-20"]
        if len(o): print("     안 본 2024년만", s(o))
    st = H[H.why == "손절"]; print("   손절 때 손실: 절반만", st.r[st.n == 1].round(3).tolist(), "추매까지", st.r[st.n == 2].round(3).tolist())
z = Y.c; z = z[z.index < "2024-12-20"]; print("2024년 속슬 그냥 보유", f"{z.iloc[-1] / z.iloc[0] - 1:+.0%}", f"낙폭 {(z / z.cummax() - 1).min():.0%}", z.index[0].date())
