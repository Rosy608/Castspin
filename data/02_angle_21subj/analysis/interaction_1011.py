import os
# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from scipy import stats

df = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "exp1_long_1011.csv"))
df["errFrames"] = df["respObjFrame"] - df["endFrame"]
main = df[df["sub"]>=1]

OUT=[]
def p(*a): OUT.append(" ".join(str(x) for x in a))

# bias by angleDiff x speedStep (subject means -> grand)
g = main.groupby(["sub","angleDiff","speedStep"], as_index=False).agg(bias=("errFrames","mean"))
p("="*70)
p("bias(帧) by angleDiff x speedStep  (N=21, 被试均值再平均)")
t = g.groupby(["angleDiff","speedStep"])["bias"].mean().unstack()
p(t.round(2).to_string())

# per-speedStep 的 angleDiff 效应（60-0 和斜率）
p("\n" + "="*70)
p("各 speedStep 下的 angleDiff 效应:")
for s in [0,1,2,3]:
    gs = g[g.speedStep==s]
    base = gs[gs.angleDiff==0].set_index("sub")["bias"]
    x = gs[gs.angleDiff==60].set_index("sub")["bias"]
    common = base.index.intersection(x.index)
    d = (x.loc[common]-base.loc[common]).values
    tstat,pv = stats.ttest_rel(x.loc[common], base.loc[common])
    # slope
    sl = gs.groupby("sub").apply(lambda dd: np.polyfit(dd.angleDiff, dd.bias,1)[0], include_groups=False).values
    tsl,psl = stats.ttest_1samp(sl,0)
    p(f"  speedStep {s}: 60-0 = {d.mean():.2f}帧 (p={pv:.3f}); 斜率={sl.mean():.4f}帧/度 (p={psl:.3f})")

# 各 speedStep 的逐被试斜率
p("\n各 speedStep 逐被试斜率:")
for s in [0,1,2,3]:
    gs = g[g.speedStep==s]
    sl = gs.groupby("sub").apply(lambda dd: np.polyfit(dd.angleDiff, dd.bias,1)[0], include_groups=False).values
    p(f"  speedStep {s}: {np.round(sl,3)}")

# 00 号在交互里的样子
g0 = df[df["sub"]==0].groupby(["angleDiff","speedStep"])["errFrames"].mean().unstack()
p("\n[00号] bias by angleDiff x speedStep:")
p(g0.round(1).to_string())

text="\n".join(OUT)
with open("../results/_interaction_1011.txt","w",encoding="utf-8") as f:
    f.write(text)
print(text)
