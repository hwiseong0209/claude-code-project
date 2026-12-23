import sys, pickle, time
import combo100 as CB
mode = sys.argv[1]
base = CB.BASE[mode]
ref = CB.ev(base, [])[0]
s0 = CB.score(mode, ref, 0, ref)
print(mode, "기준", {k: f"{v[0]}/{v[1]:.0f}" for k, v in ref.items()}, "점수", round(s0, 2), flush=True)
res = {}
t = time.time()
for n in CB.NEW:
    o = CB.ev(base, [n])[0]
    res[n] = (CB.score(mode, o, 1, ref) - s0, o)
pickle.dump(dict(ref=ref, s0=s0, res=res), open(f"{CB.lab.D}/stageA_{mode}.pkl", "wb"))
top = sorted(res.items(), key=lambda kv: -kv[1][0])
print(f"{len(res)}개 시험 ({time.time()-t:.0f}s). 개선된 것 {sum(1 for v in res.values() if v[0] > 0.15)}개")
for n, (d, o) in top[:30]:
    print(f"  {d:+.2f} {n:40s}", {k: f"{v[0]}/{v[1]:.0f}" for k, v in o.items()})
