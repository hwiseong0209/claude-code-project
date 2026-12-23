import sys, numpy as np, pandas as pd; SP = sys.argv[1]; exec(open(f"{SP}/ma5/day.py").read().split('if __name__')[0].replace("86400*365*7", "86400*365*15")); sx, sl, X = get("SOXX"), get("SOXL"), get("^IXIC"); now = (sx.iloc[-1], sl.iloc[-1], X.iloc[-1])
c = X.c; m2, m6 = c.rolling(200).mean(), c.rolling(60).mean(); f = lambda m: (c < m) & ((c < m).shift().rolling(10).sum() == 10) & (X.h >= m * .99); hd = (f(m2) | f(m6)).rolling(5).max().astype(bool)
J = sx.join(sl, rsuffix="L", how="inner"); live = J.index[-1]; full = J; J = J[J.index <= "2026-12-21"]; O, H, L, C, oL, hL, lL, cL = (J[k].values.astype(float) for k in ("o", "h", "l", "c", "oL", "hL", "lL", "cL")); I = J.index; HD = hd.reindex(I, method="ffill").values
m5 = pd.Series(C).rolling(5).mean().values; p4 = pd.Series(C).rolling(4).mean().values; dv = C / m5 - 1; chk = (cL[1:] / cL[:-1] - 1) / (C[1:] / C[:-1] - 1); print("속슬/속스 하루 배수 중간값", round(np.nanmedian(chk[np.abs(C[1:] / C[:-1] - 1) > .01]), 2))
def px(b, t): return np.clip(cL[b-1] * (1 + 3 * (t / C[b-1] - 1)), lL[b], hL[b])      # 속스가 t에 닿은 순간의 속슬 값
def run(x, sm, start, filt=False):
    out = []; busy = -1
    for i in np.flatnonzero((dv <= -x) & (I >= start)):
        if i <= busy or i >= len(C) - 1 or (filt and HD[i]): continue
        P, Q = C[i], cL[i]; D = abs(m5[i] / P - 1); S = P * (1 - D * sm) if sm else 0; r = None
        for k in range(1, 6):
            b = i + k
            if b >= len(C): break
            if O[b] <= S: r = oL[b]; w = "손절(갭)"; break
            if L[b] <= S: r = px(b, S); w = "손절"; break
            if O[b] >= p4[b-1]: r = oL[b]; w = "익절(갭)"; break
            if H[b] >= p4[b-1]: r = px(b, p4[b-1]); w = "익절"; break
        if r is None: b = min(b, len(C) - 1); r = cL[b]; w = "5일"
        out.append((I[i], I[b], Q, r, r / Q - 1, b - i, w)); busy = b
    return pd.DataFrame(out, columns=["d", "e", "산", "판", "g", "n", "w"])
def eq(r, w): e = (1 + w * r).cumprod(); return f"{e.iloc[-1]-1:+.0%}/{(e/e.cummax().clip(lower=1)-1).min():.0%}"
for lab, st in (("5년", "2021-12-22"), ("2012~", "2012-01-01")):
    for x, sm, fl in ((.04, 2, False), (.04, 2, True), (.04, 1, True), (.05, 2, True), (.03, 2, True)):
        a = run(x, sm, st, fl)
        for nm, fee in (("바낸0.08%", .0008), ("토스0.2%", .002)):
            r = a.g - fee; print(lab, f"{x:.0%} 손절{sm}배", "나스닥거르기" if fl else "거르기없음", nm, g(r), f"이길때 {r[r>0].mean():+.1%} 질때 {r[r<=0].mean():+.1%} 최악 {r.min():.0%}", "| 비중별 5년누적/낙폭" if lab == "5년" else "|", {f"{w:.0%}": eq(r, w) for w in (.33, .5, 1.)})
            if nm == "바낸0.08%" and lab == "5년" and x == .04 and sm == 2: print("     해별", {y: (len(z), f"{z.mean():+.1%}", f"{(z>0).mean():.0%}") for y, z in r.groupby(a.d.dt.year)}, "끝난 이유", a.w.value_counts().to_dict(), "연속 손절", max(len(q) for q in "".join("1" if v > 0 else "0" for v in r).split("1")))
a = run(.04, 2, "2021-12-22", True); a["g"] = (a.g - .0008) * 100; print(a.tail(8).assign(d=lambda z: z.d.dt.strftime("%m-%d"), e=lambda z: z.e.dt.strftime("%m-%d")).round(2).to_string(index=False))
s, l, n = now; ps, pl = C[-1], cL[-1]; conv = lambda t: pl * (1 + 3 * (t / ps - 1)); a4 = C[-4:].mean(); trig = .96 * .8 * a4 / (1 - .96 * .2); print("지금", live.date(), "속스", round(s.c, 2), "속슬", round(l.c, 2), f"5일선 {(full.c.tail(5).mean()):.2f}", f"벌어짐 {s.c/full.c.tail(5).mean()-1:+.1%}", "| 신호 속스", round(trig, 2), "= 속슬 약", round(conv(trig), 2), "| 나스닥", round(n.c, 1), "60/200", round(m6.iloc[-1], 1), round(m2.iloc[-1], 1), "막힘", bool(hd.iloc[-1]), "막힘 풀리는 날(5거래일)", "12/21 기준 +5")
