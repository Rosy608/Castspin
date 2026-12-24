import os
# -*- coding: utf-8 -*-
import pandas as pd
import numpy as np
from scipy import stats, integrate

df = pd.read_csv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "data", "exp1_long_1011.csv"))
df["errFrames"] = df["respObjFrame"] - df["endFrame"]
main = df[df["sub"]>=1]

OUT=[]
def p(*a): OUT.append(" ".join(str(x) for x in a))

# ---------- 1) 正确版 JZS 贝叶斯因子（Cauchy 先验，scale=r）----------
def jzs_bf10(t, n, r=0.707):
    nu = n - 1
    r2 = r * r
    def integrand(g):
        # 关键修复：g 要乘 r^2（之前漏了，导致 r 参数无效）
        return (1 + n*g*r2)**(-0.5) * (1 + t**2/((1+n*g*r2)*nu))**(-(nu+1)/2) \
               * (2*np.pi)**(-0.5) * g**(-1.5) * np.exp(-1/(2*g))
    num, _ = integrate.quad(integrand, 0, np.inf, limit=300)
    denom = (1 + t**2/nu)**(-(nu+1)/2)
    return num / denom

g = main.groupby(["sub","angleDiff"], as_index=False).agg(bias=("errFrames","mean"))

# 60-0 配对
base = g[g.angleDiff==0].set_index("sub")["bias"]
x60 = g[g.angleDiff==60].set_index("sub")["bias"]
common = base.index.intersection(x60.index)
d60 = (x60.loc[common]-base.loc[common]).values
t60, _ = stats.ttest_rel(x60.loc[common], base.loc[common])

# 线性斜率（每被试）
slopes = g.groupby("sub").apply(lambda d: np.polyfit(d.angleDiff, d.bias,1)[0], include_groups=False).values
tsl, _ = stats.ttest_1samp(slopes, 0)

p("="*78)
p("① 贝叶斯因子（JZS，Cauchy 先验 scale=r）—— BF10 >1 支持有效应，<1 支持无效应")
p(f"  60°−0° 配对: t({len(d60)-1})={t60:.3f}, N={len(d60)}")
p(f"  线性斜率:   t({len(slopes)-1})={tsl:.3f}, N={len(slopes)}")
p("")
p("  BF10 随先验尺度 r 的变化：")
for r in [0.5, 0.707, 1.0]:
    bf60 = jzs_bf10(t60, len(d60), r)
    bfsl = jzs_bf10(tsl, len(slopes), r)
    p(f"    r={r}: 60-0  BF10={bf60:.3f} (BF01={1/bf60:.2f})   斜率 BF10={bfsl:.3f} (BF01={1/bfsl:.2f})")
p("  解读：BF01（=1/BF10）是'无效应 vs 有效应'的证据比；>3 中等支持无效应，>10 强支持。")

# ---------- 2) 层级贝叶斯后验（组斜率 μ）----------
# 每被试斜率 y_i 及其标准误 se_i
rows=[]
for s in sorted(main["sub"].unique()):
    d = main[main["sub"]==s]
    r = stats.linregress(d["angleDiff"], d["errFrames"])
    rows.append((s, r.slope, r.stderr))
rows = pd.DataFrame(rows, columns=["sub","slope","se"])
y = rows["slope"].values
se = rows["se"].values
N = len(y)

# 网格：μ（组斜率）和 τ（被试间SD）
mu_grid = np.linspace(-0.06, 0.06, 1201)
tau_grid = np.linspace(0.0005, 0.12, 1000)

# 先验：μ ~ Cauchy(0, 0.03)（以帧/度为单位的合理效应尺度）；τ ~ half-Cauchy(0, 0.05)
def cauchy(x, loc, scale):
    return 1/(np.pi*scale*(1+((x-loc)/scale)**2))

logprior_mu = np.log(cauchy(mu_grid, 0, 0.03))
logprior_tau = np.log(cauchy(tau_grid, 0, 0.05))

# 似然（对每个 μ,τ）：y_i ~ N(μ, sqrt(τ^2 + se_i^2))
loglike = np.zeros((len(mu_grid), len(tau_grid)))
for i in range(N):
    var = tau_grid[None,:]**2 + se[i]**2
    loglike += -0.5*np.log(2*np.pi*var) - 0.5*(y[i]-mu_grid[:,None])**2/var

logpost = loglike + logprior_mu[:,None] + logprior_tau[None,:]
logpost -= logpost.max()
post = np.exp(logpost)
post /= post.sum()

# 边缘后验 μ
post_mu = post.sum(axis=1)
post_mu /= post_mu.sum()

# 后验统计
cdf = np.cumsum(post_mu)
def hdi(mass=0.95):
    # 最小宽度区间
    best=(0,0,1e9)
    for i in range(len(mu_grid)):
        target = cdf[i]+mass
        if target > 1.0:
            break
        j = np.searchsorted(cdf, target)
        width = mu_grid[j]-mu_grid[i]
        if width<best[2]: best=(i,j,width)
    return mu_grid[best[0]], mu_grid[best[1]]
lo, hi = hdi(0.95)
mean_mu = np.sum(mu_grid*post_mu)
med_mu = mu_grid[np.searchsorted(cdf, 0.5)]
P_neg = post_mu[mu_grid<0].sum()
P_pos = post_mu[mu_grid>0].sum()
P_rope = post_mu[(mu_grid>-0.01)&(mu_grid<0.01)].sum()

p("")
p("="*78)
p("② 层级贝叶斯后验（组斜率 μ，单位：帧/度）")
p(f"  后验均值 = {mean_mu:.4f}   中位数 = {med_mu:.4f}")
p(f"  95% 最高密度区间 HDI = [{lo:.4f}, {hi:.4f}]")
p(f"  P(μ < 0) = {P_neg:.3f}    P(μ > 0) = {P_pos:.3f}")
p(f"  P(|μ| < 0.01 帧/度，即落在'可忽略区' ROPE) = {P_rope:.3f}")
p(f"  逐被试斜率（μ 的先验中心是 0，尺度 0.03）: {np.round(y,4)}")

text="\n".join(OUT)
with open("../results/_bayes_1011.txt","w",encoding="utf-8") as f:
    f.write(text)
print(text)
