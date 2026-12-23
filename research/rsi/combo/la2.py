import sys; exec(open(sys.argv[1] + "/combo/lacore.py").read())
def one(a): l, tf, kw = a; x = pd.concat([q for q in (setups(rs(J, m), m, "D", **kw) for m in tf) if len(q)]).sort_values("t").reset_index(drop=True); t = la(fills(x), "zone rsi"); return f"{l:10s} {s(t)} 추매 {(t.n == 2).sum()} {dm(t)}"
L = [("큰캔들 1.2", TF, dict(big=1.2)), ("큰캔들 1.8", TF, dict(big=1.8)), ("큰캔들 2.0", TF, dict(big=2.)), ("왼몸통 .2", TF, dict(body=.2)), ("왼몸통 .5", TF, dict(body=.5))] + [(f"{m}분만", (m,), {}) for m in TF]
with Pool(2) as p: print("\n".join(p.map(one, L, chunksize=1)))
