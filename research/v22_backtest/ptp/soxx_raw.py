import sim, pandas as pd
def st(e, a, b=None):
    e = e[(e.index >= a) & ((e.index <= b) if b else True)]; y = (e.index[-1] - e.index[0]).days / 365.25
    return f"{((e.iloc[-1] / e.iloc[0]) ** (1 / y) - 1) * 100:.2f}%/{(e / e.cummax() - 1).min() * 100:.1f}%"
def show(tag, df):
    e = df["eq"]; print(tag, "| 2010~", st(e, "2010-02-12"), "| 2010~17", st(e, "2010-02-12", "2017-12-31"), "| 2018~", st(e, "2018-01-01"))
A, _ = sim.run(None); show("봇(배당수정 SOXX RSI)", A)
raw = sim.NB.raw_close("SOXX")["close"]
sim.XA = raw
sim.XUP = raw.diff().clip(lower=0).ewm(alpha=1 / 14, adjust=False).mean()
sim.XDN = (-raw.diff().clip(upper=0)).ewm(alpha=1 / 14, adjust=False).mean()
R, _ = sim.run(None); show("토스식(배당미수정 SOXX RSI)", R)
d = R["eq"] / A["eq"]; ch = d[d.diff().abs() > 1e-9]
print("갈라진 첫 날들:", [x.date().isoformat() for x in ch.index[:6]], "최종 비율", round(float(d.iloc[-1]), 4))
print("SOXL 보유일 수: 봇", int((A.hs > 0).sum()), "토스식", int((R.hs > 0).sum()))
