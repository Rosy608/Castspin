# -*- coding: utf-8 -*-
import scipy.io as sio
import numpy as np
import pandas as pd
import os

base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data")

def to_scalar(v):
    if isinstance(v, np.ndarray):
        if v.size == 1:
            x = v.ravel()[0]
            if isinstance(x, np.ndarray):
                return to_scalar(x)
            if isinstance(x, np.generic):
                return x.item()
            return x
        return v
    if isinstance(v, np.generic):
        return v.item()
    return v

OUT=[]
def p(*a): OUT.append(" ".join(str(x) for x in a))

subs = sorted([d for d in os.listdir(base) if os.path.isdir(os.path.join(base, d))], key=lambda x: int(x) if x.isdigit() else 999)

rows = []
for sub in subs:
    exp = os.path.join(base, sub, f"sub{sub}_Exp1_results.mat")
    pra = os.path.join(base, sub, f"sub{sub}_Practice.mat")
    # params from exp
    m = sio.loadmat(exp)
    pr = m["params"]
    res = m["results"]
    names = res.dtype.names
    n = res.shape[1]
    # extract params
    def g(key):
        try:
            v = pr[0,0][key]
        except Exception:
            v = pr[key]
        return to_scalar(v)
    ang = g("angleDiffs"); spd = g("speedSteps")
    ntot = g("nTotalTrials")
    p(f"SUB {sub}: Exp1 trials={n}, nTotalTrials={ntot}, angleDiffs={ang}, speedSteps={spd}")
    # trial-level
    for i in range(n):
        rec = res[0, i]
        r = {"sub": int(sub)}
        for name in names:
            r[name] = to_scalar(rec[name])
        rows.append(r)

df = pd.DataFrame(rows)
for c in ["trialNum","blockNum","angleDiff","speedStep","startFrame","endFrame","respObjFrame","rtObj"]:
    df[c] = pd.to_numeric(df[c], errors="coerce")
df["rotType"] = df["rotType"].astype(str)
df["errFrames"] = df["respObjFrame"] - df["endFrame"]

p("\n总被试数:", len(subs), "  总试次:", len(df))
p("\n各被试试次数:")
p(df.groupby("sub").size().to_string())
p("\n各被试 angleDiff 分布(去重):")
p(df.groupby("sub")["angleDiff"].nunique().to_string())
p("\n00 号被试概况:")
if 0 in df["sub"].values:
    d0 = df[df["sub"]==0]
    p("  试次:", len(d0), " angleDiff水平:", sorted(d0["angleDiff"].unique()), " speedStep:", sorted(d0["speedStep"].unique()))
    p("  rotType:", d0["rotType"].value_counts().to_dict())
    p("  rtObj describe:", d0["rtObj"].describe().round(2).to_dict())
    p("  errFrames describe:", d0["errFrames"].describe().round(2).to_dict())
    p("  respObjFrame 值分布(前几):", d0["respObjFrame"].value_counts().sort_index().head(10).to_dict())
else:
    p("  无 00 号被试")

df.to_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "exp1_long_1011.csv"), index=False, encoding="utf-8-sig")
p("\n保存 exp1_long_1011.csv, 共", len(df), "行")

text="\n".join(OUT)
with open("../results/_qc_1011.txt","w",encoding="utf-8") as f:
    f.write(text)
print(text)
