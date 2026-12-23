"""mtf.py를 2년치 5종목(SOXL MU SNDK TQQQ QQQ)에. 인자: 1시간봉 종류(60m 정규장 / 60mx 장외 포함), 오더블럭 크기 제한(1=FVG 이하 / 99)"""
import sys, numpy as np, pandas as pd; SP, KIND, HI = sys.argv[1], sys.argv[2], float(sys.argv[3]); sys.path.insert(0, f"{SP}/day"); import mtf as M, tri3 as T3
T3.LIM["60mx"] = T3.LIM["60m"]; src = open(f"{SP}/day/mtf.py").read().replace('D1.tail(1100), "60m", tk, hi=1', f'D1, "{KIND}", tk, hi={HI}').replace("; D1 = D1.tail(1100)", "").replace("t1.normalize() + pd.Timedelta(hours=16)", "t1.normalize() + pd.Timedelta(hours=16 if KIND == '60m' else 20)").split('if __name__ == "__main__":')[0]
ns = {"KIND": KIND, "__name__": "m2"}; exec(src, ns); job, g = ns["job"], ns["g"]
X = pd.read_pickle(f"{SP}/day/bars5.pkl"); x = pd.concat([job((t, X[(t, KIND)], X[(t, "5m")], 192)) for t in ("SOXL", "MU", "SNDK", "TQQQ", "QQQ")]).reset_index(drop=True); x.to_pickle(f"{SP}/day/mtf2_{KIND}_{int(HI)}.pkl")
N = {"A1": "1시간봉만, 닿으면 손절", "A종": "1시간봉만, 종가 손절", "B5": "5분 장악형, 5분저점", "B1": "5분 장악형, 1시간저점", "C5": "5분 FVG 생기면", "D5": "5분 FVG 되돌림"}; y = x[x.touch]; out = [f"######## {KIND} 크기제한 {HI} 자리 {len(x)} 닿음 {len(y)}"]
for l, q in (("다", y), ("지지저항+추세", y[(y.cnt >= 3) & y.trend]), ("지지저항+추세+같은색", y[(y.cnt >= 3) & y.trend & y.three]), ("지지저항+추세+진짜겹침", y[(y.cnt >= 3) & y.trend & y.strict]), ("지지저항 추세반대", y[(y.cnt >= 3) & ~y.trend]), ("지지저항없음+추세", y[(y.cnt < 3) & y.trend]), ("속슬 다", y[y.tk == "SOXL"]), ("속슬 지지저항+추세", y[(y.tk == "SOXL") & (y.cnt >= 3) & y.trend])):
    out.append(f"== {l} {len(q)}"); out += [f"    {v} {g(q, k)}" for k, v in N.items()]
print("\n".join(out))
