import sys, pandas as pd
sys.path.insert(0, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/macro")
import lab
from cands import CANDS, M
rows = []
base, _ = lab.evaluate(lambda nm, m: {}, M)
rows.append(dict(name="v9 기준", **{k: f"{v[0]}/{v[1]:.0f}" for k, v in base.items()}))
res = {"v9 기준": base}
for name, f in CANDS.items():
    o, _ = lab.evaluate(lambda nm, m: f(nm), M)
    res[name] = o
    ok = o["QQQ10"][0] >= base["QQQ10"][0] - 1 and o["QQQ01"][0] >= base["QQQ01"][0] - 1
    rows.append(dict(name=("✅ " if ok else "   ") + name, **{k: f"{v[0]}/{v[1]:.0f}" for k, v in o.items()}))
pd.to_pickle(res, "/tmp/claude-0/-home-user/46f608c6-dc87-50b4-9f26-aa4966bb6a28/scratchpad/macro/stage1.pkl")
pd.set_option("display.width", 300); pd.set_option("display.max_colwidth", 60)
print(pd.DataFrame(rows).set_index("name").to_string())
