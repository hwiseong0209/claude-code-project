import json, warnings, numpy as np, pandas as pd; warnings.filterwarnings("ignore")
D = "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/v22/sect"
NAS = ["XLK", "SMH", "IGV", "IBB", "FDN", "XLY", "XLC"]; BROAD = NAS + ["XLF", "XLE", "XLV", "XLI", "XLB", "XLU", "XLP"]
NAME = dict(XLK="기술", SMH="반도체", IGV="소프트웨어", IBB="바이오", FDN="인터넷", XLY="소비재", XLC="통신·미디어", XLF="금융", XLE="에너지", XLV="헬스케어", XLI="산업재", XLB="소재", XLU="유틸리티", XLP="필수소비재")
def ld(t):
    r = json.load(open(f"{D}/{t}.json"))["chart"]["result"][0]
    ix = pd.to_datetime(r["timestamp"], unit="s").normalize()
    s = pd.Series(r["indicators"]["adjclose"][0]["adjclose"], ix).dropna(); s = s[~s.index.duplicated(keep="last")]
    return s[s.index <= "2026-12-03"]
px = pd.DataFrame({t: ld(t) for t in BROAD + ["QQQ"]}).ffill()
r252 = px / px.shift(252) - 1
def leader(univ, d):
    x = r252.loc[d, [t for t in univ if not np.isnan(r252.loc[d, t])]]
    return x.idxmax(), x.max()
if __name__ == "__main__":
    print("연도별 주도 섹터 (6월 말 기준 1년 수익률 1위 · 나스닥 계열 / 전체)")
    out = []
    for y in range(2000, 2027):
        d = px.index[px.index.searchsorted(pd.Timestamp(f"{y}-06-30")) - 1]
        a, av = leader(NAS, d); b, bv = leader(BROAD, d); out.append(f"{y}: {NAME[a]}({av*100:+.0f}%)/{NAME[b]}")
    print(" · ".join(out))
