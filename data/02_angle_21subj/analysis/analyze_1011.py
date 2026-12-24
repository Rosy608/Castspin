# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from scipy import stats
from statsmodels.stats.anova import AnovaRM

import os, sys
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
# 数据在本包的 06_angle_21subj/data/ 下；也可命令行给路径
_here = os.path.dirname(os.path.abspath(__file__))
_default = os.path.join(_here, "..", "data", "exp1_long_1011.csv")
df = pd.read_csv(sys.argv[1] if len(sys.argv) > 1 else _default)
df["errFrames"] = df["respObjFrame"] - df["endFrame"]

OUT=[]
def p(*a): OUT.append(" ".join(str(x) for x in a))

def boot_ci(diffs, n_boot=20000, seed=0):
    d = np.asarray(diffs, float)
    r = np.random.default_rng(seed)
    dzs=[]
    for _ in range(n_boot):
        idx = r.integers(0, len(d), len(d))
        s = d[idx]; sd = s.std(ddof=1)
        if sd==0: continue
        dzs.append(s.mean()/sd)
    dzs=np.array(dzs)
    return np.percentile(dzs,[2.5,97.5])

def cohendz(d):
    d=np.asarray(d,float); return d.mean()/d.std(ddof=1)

def analyze(subset, label):
    g = subset.groupby(["sub","angleDiff"], as_index=False).agg(bias=("errFrames","mean"))
    p("="*78)
    p(f"[{label}]  N={subset['sub'].nunique()}")
    # bias by angle
    t = g.groupby("angleDiff")["bias"].agg(["mean","std"])
    p("  bias(帧) by angleDiff:")
    for a in [0,15,30,45,60]:
        row = t.loc[a]; p(f"    {a}deg: {row['mean']:.2f} (±{row['std']:.2f})")
    # 60 vs 0
    base = g[g.angleDiff==0].set_index("sub")["bias"]
    x = g[g.angleDiff==60].set_index("sub")["bias"]
    common = base.index.intersection(x.index)
    d = (x.loc[common]-base.loc[common]).values
    tstat,pv = stats.ttest_rel(x.loc[common], base.loc[common])
    lo,hi = boot_ci(d)
    tc = stats.t.ppf(0.975, len(d) - 1)
    p(f"  60-0: diff={d.mean():.2f} 帧, t({len(d)-1})={tstat:.3f}, p={pv:.3f}, 95%CI=[{d.mean()-tc*d.std(ddof=1)/np.sqrt(len(d)):.2f},{d.mean()+tc*d.std(ddof=1)/np.sqrt(len(d)):.2f}], dz={cohendz(d):.2f} [{lo:.2f},{hi:.2f}]")
    # linear slope
    slopes = g.groupby("sub").apply(lambda dd: np.polyfit(dd.angleDiff, dd.bias,1)[0], include_groups=False).values
    tstat,pv = stats.ttest_1samp(slopes,0)
    lo,hi = boot_ci(slopes)
    tc_s = stats.t.ppf(0.975, len(slopes) - 1)
    p(f"  线性斜率: mean={slopes.mean():.4f} 帧/度, t={tstat:.3f}, p={pv:.3f}, 95%CI=[{slopes.mean()-tc_s*slopes.std(ddof=1)/np.sqrt(len(slopes)):.4f},{slopes.mean()+tc_s*slopes.std(ddof=1)/np.sqrt(len(slopes)):.4f}], dz={cohendz(slopes):.2f}")
    p(f"  逐被试斜率: {np.round(slopes,3)}")
    p(f"  负斜率被试: {(slopes<0).sum()}/{len(slopes)}")
    # ANOVA
    g2 = subset.groupby(["sub","angleDiff","speedStep"], as_index=False).agg(bias=("errFrames","mean"))
    g2["angleDiff"]=g2["angleDiff"].astype(str); g2["speedStep"]=g2["speedStep"].astype(str); g2["sub"]=g2["sub"].astype(str)
    aov = AnovaRM(g2, "bias", "sub", within=["angleDiff","speedStep"]).fit().anova_table
    p("  RM-ANOVA (angleDiff x speedStep):")
    for idx,row in aov.iterrows():
        p(f"    {idx}: F={row['F Value']:.2f}, p={row['Pr > F']:.4f}")
    return g

# 主分析：21 名（01-21，不含 00）
main = df[df["sub"]>=1]
g21 = analyze(main, "主分析 01-21")

# 敏感性：含 00（22 名）
g22 = analyze(df, "敏感性 00-21")

# 00 单独看
p("="*78)
p("[00 号单独]")
g0 = df[df["sub"]==0].groupby("angleDiff")["errFrames"].agg(["mean","std"])
p("  bias by angleDiff:")
for a in [0,15,30,45,60]:
    row = g0.loc[a]; p(f"    {a}deg: {row['mean']:.2f} (±{row['std']:.2f})")
sl = np.polyfit([0,15,30,45,60], [g0.loc[a,'mean'] for a in [0,15,30,45,60]], 1)[0]
p(f"  00号线性斜率: {sl:.4f} 帧/度")

# speedStep effect (main 21)
p("="*78)
p("[speedStep 主效应 21人]")
gs = main.groupby(["sub","speedStep"], as_index=False).agg(bias=("errFrames","mean"))
t = gs.groupby("speedStep")["bias"].agg(["mean","std"])
for s in [0,1,2,3]:
    row = t.loc[s]; p(f"  speedStep {s}: {row['mean']:.2f} (±{row['std']:.2f})")

text="\n".join(OUT)
with open("../results/_analysis_1011.txt","w",encoding="utf-8") as f:
    f.write(text)
print(text)
