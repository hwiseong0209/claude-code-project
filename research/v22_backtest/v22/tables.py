"""주간·월간 메시지용 과거 분포 표 다시 만들기 (실전 백테스트 2000~ 기준).
사용: python tables.py <exec.pkl> <이름>"""
import sys, json, warnings; warnings.filterwarnings("ignore")
sys.path[:0] = ["/home/user/quant/src", "/home/user/quant/bot"]
import numpy as np, pandas as pd, final_engine as E, nasdaq_bot as NB
ex = pd.read_pickle(sys.argv[1])["eq"]; name = sys.argv[2]
ex = ex[ex.index >= "2000-01-03"]
E.LOADER = NB.live_loader; M = E.market("NDX")
bs = pd.Series(E.bounce_signal(M["P"].to_numpy(), NB.PARAMS["bounce"]), M["idx"]).reindex(ex.index).fillna(False).astype(bool)
per = ex.index.to_period("W-FRI"); we = ex.groupby(per).last(); rw = we.pct_change().dropna()
wb = bs.groupby(per).all().reindex(rw.index).fillna(False).astype(bool); rb = rw[wb]
def q21(x): return [round(float(v), 4) for v in np.quantile(x, np.linspace(0, 1, 21))]
def band(x): return dict(n=int(len(x)), p10=round(float(x.quantile(.1)), 4), p50=round(float(x.median()), 4), p90=round(float(x.quantile(.9)), 4), ploss=round(float((x < 0).mean()), 2))
PCT = dict(week_all=dict(n=len(rw), q=q21(rw)), week_bounce=dict(n=len(rb), q=q21(rb)))
H = []
for mth, lab in ((1, "1개월"), (3, "3개월"), (6, "6개월"), (12, "1년"), (24, "2년"), (36, "3년")):
    h = int(round(mth * 21)); r = (ex.shift(-h) / ex - 1).dropna()
    if mth <= 12: PCT[f"m{mth}"] = dict(n=len(r), q=q21(r))
    b = band(r); H.append((mth, lab, b["p10"], b["p50"], b["p90"], b["ploss"] if mth <= 12 else None))
# 반등 구간별 (전날 종가 -> 마지막 보유일 종가)
on = np.where(bs.to_numpy())[0]; segs = []
if len(on):
    s = p = on[0]
    for i in on[1:]:
        if i != p + 1: segs.append((s, p)); s = i
        p = i
    segs.append((s, p))
rs = pd.Series([ex.iloc[b] / ex.iloc[a - 1] - 1 for a, b in segs if a > 0])
BB = dict(p10=round(float(rs.quantile(.1)), 3), p50=round(float(rs.median()), 3), p90=round(float(rs.quantile(.9)), 3), win=round(float((rs > 0).mean()), 2), n=int(len(rs)))
WB = dict(all=dict(band(rw), name="전체 1주(실행 2000~"), bounce=dict(band(rb), name="반등 구간 1주(실행 2000~"))
f = lambda v: f"{v * 100:+.1f}".replace("-", "−")
lines = [f"📐 {name} 기댓값 (실전 백테스트 2000~ · 하위10% / 중간 / 상위10% · 손실확률)",
         f"• 1주: 전체 {f(WB['all']['p10'])} / {f(WB['all']['p50'])} / {f(WB['all']['p90'])}% ({WB['all']['ploss']*100:.0f}%) · 반등 주 {f(WB['bounce']['p10'])} / {f(WB['bounce']['p50'])} / {f(WB['bounce']['p90'])}% ({WB['bounce']['ploss']*100:.0f}%)"]
for mth, lab, a, b, c, pl in H[:4]: lines.append(f"• {lab} {f(a)} / {f(b)} / {f(c)}% ({pl*100:.0f}%)")
lines.append(f"• 반등 40일 구간({BB['n']}번): {f(BB['p10'])} / {f(BB['p50'])} / {f(BB['p90'])}%, 이긴 비율 {BB['win']*100:.0f}%")
print(json.dumps(dict(PCT=PCT, HORIZON=H, BOUNCE_BAND=BB, WEEK_BAND=WB, EXPECT=lines), ensure_ascii=False))
