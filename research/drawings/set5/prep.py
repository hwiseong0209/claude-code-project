import sys, pandas as pd
SP, k = sys.argv[1], sys.argv[2]; sys.path.insert(0, f"{SP}/tp"); import drawer as dr
X = pd.read_pickle(f"{SP}/set4/idx.pkl"); X["IXIC"] = pd.read_pickle(f"{SP}/tl/ixic_now.pkl")["1981-01-01":]
D = X[k]; W = dr.weekly(D); pd.to_pickle((D, W, dr.lines(W)), f"{SP}/sf/{k}.pkl"); print(k, len(W))
