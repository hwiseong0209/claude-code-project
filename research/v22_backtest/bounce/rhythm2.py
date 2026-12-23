"""국룰 심화: 반등장 연속 상승(3일+, 4일) 뒤 조정 — 조건별(상승폭·RSI·250선 이격·바닥 후 일수·거래량·몇 번째 묶음) + 조정 기다려 사기 시험.
반등장 = 250선 아래 지그재그 8% 저점, '저점에서 +8% 확인된 날'부터 저점 뒤 60일까지(실시간으로 알 수 있는 구간)."""
import sys, json, numpy as np, pandas as pd
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/bounce"; sys.path.insert(0, D)
from swings import zigzag
def load(t):
    r = json.load(open(f"{D}/data/{t}.json"))["chart"]["result"][0]; q = r["indicators"]["quote"][0]
    df = pd.DataFrame({k: q[k] for k in ("close", "volume")}, pd.to_datetime(r["timestamp"], unit="s").normalize()).dropna(subset=["close"])
    return df[~df.index.duplicated()]
def rsi(s, n=14):
    d = s.diff(); u = d.clip(lower=0).ewm(alpha=1 / n, adjust=False).mean(); w = (-d.clip(upper=0)).ewm(alpha=1 / n, adjust=False).mean()
    return 100 - 100 / (1 + u / w)
def build(t):
    df = load(t); p = df.close; v = p.to_numpy(); n = len(v); r = p.pct_change().fillna(0).to_numpy()
    ma = p.rolling(250).mean().to_numpy(); R = rsi(p).to_numpy(); vol = df.volume.replace(0, np.nan).to_numpy()
    reb = np.zeros(n, bool); since = np.full(n, -1)
    for i0, tp in zigzag(p, 0.08):
        if tp != "L" or np.isnan(ma[i0]) or v[i0] >= ma[i0]: continue
        c = next((j for j in range(i0 + 1, min(i0 + 61, n)) if v[j] >= v[i0] * 1.08), None)
        if c is None: continue
        reb[c:min(i0 + 61, n)] = True; since[c:min(i0 + 61, n)] = np.arange(c, min(i0 + 61, n)) - i0
    S = []; k = 0; cnt = {}
    for i in range(1, n - 1):
        k = k + 1 if r[i] > 0 else 0
        if k >= 3 and r[i + 1] <= 0 and reb[i]:          # i = 연속 상승 마지막 날(다음 날 안 오름)
            bt = i - since[i]; cnt[bt] = cnt.get(bt, 0) + 1
            S.append(dict(i=i, k=k, b=since[i], nth=cnt[bt]))
    rows = []
    r3 = 3 * r - 0.0095 / 252
    for s in S:
        i, k = s["i"], s["k"]
        if i + 25 >= n: continue
        hi = v[i]; j = i + 1; low = hi; lj = i
        while j <= i + 20 and v[j] <= hi:
            if v[j] < low: low, lj = v[j], j
            j += 1
        rec = j - i if (j <= i + 20 and v[j] > hi) else np.nan
        # 조정 기다려 사기: 다음날부터 10일 안에 종가가 streak 고점 대비 -x% 이하면 그 종가에 매수(LOC 지정가), 못 사면 10일째 종가 매수 / 아예 안 사기
        def grow(e):                                     # e일 종가 매수 → i+25일 종가까지 TQQQ 근사 배수
            return float(np.exp(np.log1p(r3[e + 1:i + 26]).sum()))
        out = dict(s, gain=hi / v[i - k] - 1, rsi=R[i], gap=v[i] / ma[i] - 1, depth=low / hi - 1, lowday=lj - i, rec=rec,
                   broke=v[i + 1:i + 21].min() < v[i - k], f10=v[i + 10] / v[i] - 1, f20=v[i + 20] / v[i] - 1,
                   volr=np.nanmean(vol[i - k + 1:i + 1]) / np.nanmean(vol[i - k - 20:i - k + 1]) if i - k - 20 > 0 else np.nan,
                   last=r[i], buy1=grow(i + 1), yr=p.index[i].year, date=p.index[i])
        for x in (0.01, 0.02, 0.03):
            e = next((jj for jj in range(i + 1, i + 11) if v[jj] <= hi * (1 - x)), None)
            out[f"w{int(x*100)}"] = grow(e) if e is not None else grow(i + 10)
            out[f"w{int(x*100)}_hit"] = e is not None
        rows.append(out)
    return pd.DataFrame(rows), p
def summ(d):
    return pd.Series({"횟수": len(d), "조정 중앙%": d.depth.median() * 100, "깊은조정(≤-4%)%": (d.depth <= -0.04).mean() * 100,
                      "저점까지 중앙(일)": d.lowday.median(), "5일내 신고가%": (d.rec <= 5).mean() * 100, "20일내 신고가%": d.rec.notna().mean() * 100,
                      "출발점 깨짐%": d.broke.mean() * 100, "20일 뒤 중앙%": d.f20.median() * 100})
if __name__ == "__main__":
  for t, lab in (("%5ENDX", "나스닥100 1985~"), ("%5EIXIC", "나스닥종합 1971~ (표본 늘리기용)")):
      A, p = build(t)
      print(f"\n================ {lab}: 반등장 3일+ 연속상승 {len(A)}번 (4일 {int((A.k==4).sum())}, 5일+ {int((A.k>=5).sum())}) ================")
      print("조정 저점까지 일수 분포(%):", (A.lowday.clip(upper=6).value_counts(normalize=True).sort_index() * 100).round(0).to_dict())
      print(" (0 = 다음날부터 바로 신고가 / 6 = 6일 이상)")
      G = {"연속 길이": pd.cut(A.k, [2, 3, 4, 99], labels=["3일", "4일", "5일+"]),
           "상승폭": pd.cut(A.gain, [-1, .04, .07, 9], labels=["<4%", "4~7%", "7%+"]),
           "RSI(14)": pd.cut(A.rsi, [0, 50, 60, 70, 100], labels=["<50", "50~60", "60~70", "70+"]),
           "250선 이격": pd.cut(A.gap, [-9, -.20, -.10, 0, 9], labels=["-20%↓", "-20~-10", "-10~0", "250선 위"]),
           "바닥 뒤 일수": pd.cut(A.b, [0, 15, 30, 61], labels=["~15일", "16~30", "31~60"]),
           "몇 번째 묶음": pd.cut(A.nth, [0, 1, 2, 99], labels=["첫째", "둘째", "셋째+"]),
           "마지막날 상승": pd.cut(A["last"], [-1, .01, .02, 9], labels=["<1%", "1~2%", "2%+"]),
           "거래량(평소 대비)": pd.cut(A.volr, [0, .9, 1.1, 99], labels=["줄어듦", "비슷", "늘어남"])}
      for g, c in G.items():
          T = A.groupby(c, observed=True).apply(summ).round(1)
          print(f"\n[{g}]"); print(T.to_string())
      print("\n[조정 기다려 사기 vs 다음날 바로 사기] (TQQQ 근사, 연속상승 끝 +25일까지 배수, 못 사면 10일째 종가에 삼)")
      for kk, sub in (("3일+", A), ("4일", A[A.k == 4]), ("5일+", A[A.k >= 5])):
          line = f" {kk}({len(sub)}번) 바로: 중앙 {(sub.buy1.median()-1)*100:+.1f}% 평균 {(sub.buy1.mean()-1)*100:+.1f}%"
          for x in (1, 2, 3):
              d = sub[f"w{x}"] / sub.buy1 - 1
              line += f" | -{x}% 기다림: 체결 {sub[f'w{x}_hit'].mean()*100:.0f}%, 바로 대비 평균 {d.mean()*100:+.1f}% 이긴 비율 {(d>0).mean()*100:.0f}%"
          print(line)
      rec = A[A.date >= "2024-12-01"]
      print(f"\n[최근 2년] {len(rec)}번:", rec[["date", "k", "gain", "depth", "lowday", "rec", "broke"]].round(3).to_string(index=False) if len(rec) else "없음")
