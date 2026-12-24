# -*- coding: utf-8 -*-
"""
Experiment 2 Complete Analysis: One-step reproduction of all summary tables,
robustness/sensitivity checks, text report, and diagnostic figures.

Usage (from the analysis/ directory):
    python run_analysis.py

Outputs:
    ../results/*.csv       All summary and sensitivity tables (English headers)
    ../results/fig_main.png
    ../results/fig_abs.png
    ../results/report.txt  Full statistical report (relative paths only)

Dependencies: numpy, pandas, scipy, matplotlib
"""
import os
import sys

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats as sps

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import core as U

plt.rcParams['font.sans-serif'] = ['DejaVu Sans', 'Arial']
plt.rcParams['axes.unicode_minus'] = False

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
DATA = os.path.join(ROOT, 'data')
RES = os.path.join(ROOT, 'results')
os.makedirs(RES, exist_ok=True)

REPORT = []


def say(*a):
    s = ' '.join(str(x) for x in a)
    print(s)
    REPORT.append(s)


def rule(t):
    say('')
    say('=' * 96)
    say(t)
    say('=' * 96)


def ci95(v):
    v = np.asarray(v, float)
    return sps.t.interval(0.95, len(v) - 1, loc=v.mean(), scale=sps.sem(v))


def cousineau_morey_se(wide_df):
    """Within-subjects Cousineau-Morey SE across columns of a (subjects x conditions) DataFrame."""
    df = wide_df.dropna()
    k = df.shape[1]
    grand = df.values.mean()
    sub_means = df.mean(axis=1)
    normed = df.sub(sub_means, axis=0) + grand
    correction = np.sqrt(k / max(k - 1, 1))
    return normed.std(axis=0, ddof=1) * correction / np.sqrt(len(df))


# ==================================================================== Load data
D = U.load_main(DATA, 'S')
X = {k: U.load_det(DATA, k, 'S') for k in ('partD_detect', 'partD_detect_dyn')}
for k, v in X.items():
    v['cohort'] = v.batch.astype(str) if 'cohort' not in v.columns else v.cohort.astype(str)
assert D is not None and len(D) > 0, 'No partD CSV files found under data/partD/'

if 'cohort' not in D.columns:
    D['cohort'] = D.batch
D['cohort'] = D.cohort.astype(str)
D['ae'] = D.err.abs()          # absolute error (deg)
D['ad'] = D.delta.abs()        # absolute shadow offset |delta| (deg)

SUB_COHORT = D.drop_duplicates('sub').set_index('sub').cohort

# ==================================================================== 1. Composition
rule('1. Sample and Trial Composition')
comp = (D.groupby('cohort').agg(N=('sub', 'nunique'), trials=('err', 'size'))
        .reset_index())
comp['trials_per_subject'] = comp.trials / comp.N
say(comp.to_string(index=False))
say('Total: %d participants / %d trials (main reproduction task)' % (D['sub'].nunique(), len(D)))
for k, name in [('partD_detect', 'Static detection'), ('partD_detect_dyn', 'Dynamic detection')]:
    v = X[k]
    say('%s: %d participants / %d trials' % (name, v['sub'].nunique(), len(v)))
comp.to_csv(os.path.join(RES, 'composition.csv'), index=False, encoding='utf-8-sig')

# ==================================================================== 2. Balance & Independence
rule('2. Randomization and Orientation-Condition Balance')
rows = []
for s, g in D.groupby('sub'):
    tab = pd.crosstab(g.cond, g.stopAng)
    c = sps.chi2_contingency(tab.values)
    rows.append(dict(sub=s, cohort=g.cohort.iloc[0], trials=len(g),
                     n_angles=g.stopAng.nunique(),
                     trials_per_cell=len(g) / g.groupby(['cond', 'delta']).ngroups,
                     chi2=c.statistic, p=c.pvalue, mean_angle=g.stopAng.mean()))
B = pd.DataFrame(rows)
say(B.head(8).to_string(index=False, float_format=lambda v: '%.3f' % v))
say('... total %d participants; participants with chi2 < 1e-6: %d / %d'
    % (len(B), (B.chi2 < 1e-6).sum(), len(B)))
say('Note: Cohorts with chi2 = 0 have strictly orthogonal condition x stop-orientation grids; '
    'orientation covariates adjust for non-orthogonal cohorts.')
B.to_csv(os.path.join(RES, 'balance.csv'), index=False, encoding='utf-8-sig')

sig = D.sort_values('trial').groupby('sub').apply(
    lambda x: tuple(zip(x.cond, x.delta.astype(int), x.stopAng.astype(int))),
    include_groups=False)
seq = pd.DataFrame({'sub': sig.index, 'sig': sig.values})
seq['cohort'] = seq['sub'].map(SUB_COHORT)
dup = seq.groupby('cohort').agg(N=('sub', 'nunique'), unique_sequences=('sig', 'nunique')).reset_index()
say('')
say('Trial-sequence uniqueness:')
say(dup.to_string(index=False))
dup.to_csv(os.path.join(RES, 'sequence_duplication.csv'), index=False, encoding='utf-8-sig')

# ==================================================================== 3. Shadow Weight w
rule('3. Shadow Weight w (Primary Analysis: Conflicting-Shadow Trials, delta != 0)')
say('Model (Eq. 7): err = beta0 + w * delta + sum_k gamma_k * f_k(theta_stop); '
    'fitted per participant x shape across conflicting-shadow trials (delta in {-20, -10, +10, +20}).')
say('w_diff = w(short) - w(long). Exact JZS Bayes factors (Rouder et al., 2009; r = 0.707).')

wl = U.w_by_subject(D, False, True, min_trials=20, nonzero_only=True)
ws = U.w_by_subject(D, True, True, min_trials=20, nonzero_only=True)
wd = (ws - wl).dropna()
W = pd.DataFrame({
    'sub': wd.index,
    'cohort': wd.index.map(SUB_COHORT),
    'w_long': wl.reindex(wd.index).values,
    'w_short': ws.reindex(wd.index).values,
    'w_diff': wd.values,
})


def wstat(df_sub, label):
    v = df_sub['w_diff'].values.astype(float)
    subs = df_sub['sub'].values
    t, p = sps.ttest_1samp(v, 0)
    lo, hi = ci95(v)
    pos = int((v > 0).sum())
    loo_ps = [sps.ttest_1samp(np.delete(v, i), 0).pvalue for i in range(len(v))] if len(v) > 2 else [np.nan]
    worst_idx = int(np.argmax(loo_ps)) if len(v) > 2 else -1
    return dict(
        group=label,
        N=len(v),
        w_long=float(df_sub['w_long'].mean()),
        w_short=float(df_sub['w_short'].mean()),
        w_diff=float(v.mean()),
        ci_lo=float(lo),
        ci_hi=float(hi),
        t=float(t),
        p=float(p),
        BF10=U.jzs_bf(t, len(v)),
        n_pos=f'{pos}/{len(v)}',
        sign_p=float(sps.binomtest(pos, len(v), 0.5).pvalue),
        loo_worst_p=float(loo_ps[worst_idx]) if worst_idx >= 0 else np.nan,
        loo_worst_sub=str(subs[worst_idx]) if worst_idx >= 0 else '',
    )


wrows = []
for coh, g in W.groupby('cohort'):
    wrows.append(wstat(g, coh))
wrows.append(wstat(W[W.cohort != 'COH1'], 'COH2-4'))
wrows.append(wstat(W, 'All'))
WT = pd.DataFrame(wrows)
say('')
say(WT.to_string(index=False, float_format=lambda v: '%.4f' % v))
WT.to_csv(os.path.join(RES, 'w.csv'), index=False, encoding='utf-8-sig')
W.to_csv(os.path.join(RES, 'w_per_subject.csv'), index=False, encoding='utf-8-sig')

# Detailed robustness & sensitivity checks
say('')
say('--- Robustness and Sensitivity Checks for w_diff ---')
rob_rows = []


def add_rob(name, ser):
    v = pd.Series(ser).dropna().values.astype(float)
    t, p = sps.ttest_1samp(v, 0)
    lo, hi = ci95(v)
    bf = U.jzs_bf(t, len(v))
    pos = int((v > 0).sum())
    rob_rows.append(dict(check=name, N=len(v), w_diff=float(v.mean()),
                         ci_lo=float(lo), ci_hi=float(hi), t=float(t), p=float(p),
                         BF10=bf, n_pos=f'{pos}/{len(v)}'))
    say('  %-40s N=%2d  w_diff=%+.4f  95%%CI=[%+.4f, %+.4f]  t=%.3f  p=%.4f  BF10=%.2f  pos=%d/%d'
        % (name, len(v), v.mean(), lo, hi, t, p, bf, pos, len(v)))


add_rob('Primary (delta != 0, ori-adjusted)', wd)
wd_all = (U.w_by_subject(D, True, True, min_trials=60, nonzero_only=False)
          - U.w_by_subject(D, False, True, min_trials=60, nonzero_only=False)).dropna()
add_rob('Including delta=0 (all trials, ori-adj)', wd_all)

wd_unadj = (U.w_by_subject(D, True, False, min_trials=20, nonzero_only=True)
            - U.w_by_subject(D, False, False, min_trials=20, nonzero_only=True)).dropna()
add_rob('Uncorrected (delta != 0, no ori basis)', wd_unadj)

stp = pd.to_numeric(D.adjSteps, errors='coerce')
n_zero = int((stp == 0).sum())
say('  Unadjusted trials (adjSteps == 0): %d / %d (%.1f%%)' % (n_zero, len(D), 100.0 * n_zero / len(D)))
D_adj = D[stp > 0]
wd_adj = (U.w_by_subject(D_adj, True, True, min_trials=20, nonzero_only=True)
          - U.w_by_subject(D_adj, False, True, min_trials=20, nonzero_only=True)).dropna()
add_rob('Adjusted trials only (adjSteps > 0)', wd_adj)

wd_lights = {}
for lgt in ('LL', 'RL'):
    D_l = D[D.light == lgt]
    wd_l = (U.w_by_subject(D_l, True, True, min_trials=10, nonzero_only=True)
            - U.w_by_subject(D_l, False, True, min_trials=10, nonzero_only=True)).dropna()
    wd_lights[lgt] = wd_l
    add_rob(f'Illuminant {lgt} only', wd_l)
d_lr = (wd_lights['LL'] - wd_lights['RL']).dropna()
t_lr, p_lr = sps.ttest_1samp(d_lr.values, 0)
say('  Paired illuminant contrast (LL - RL): diff=%+.4f, t(%d)=%.2f, p=%.4f, BF01=%.2f'
    % (d_lr.mean(), len(d_lr) - 1, t_lr, p_lr, 1.0 / U.jzs_bf(t_lr, len(d_lr))))

wd_mags = {}
for mag in (10, 20):
    D_m = D[D.ad == mag]
    wd_m = (U.w_by_subject(D_m, True, True, min_trials=10, nonzero_only=True)
            - U.w_by_subject(D_m, False, True, min_trials=10, nonzero_only=True)).dropna()
    wd_mags[mag] = wd_m
    add_rob(f'Offset magnitude |delta| = {mag} deg only', wd_m)
d_mag = (wd_mags[10] - wd_mags[20]).dropna()
t_mag, p_mag = sps.ttest_1samp(d_mag.values, 0)
say('  Paired offset contrast (|delta|=10 - |delta|=20): diff=%+.4f, t(%d)=%.2f, p=%.4f, BF01=%.2f'
    % (d_mag.mean(), len(d_mag) - 1, t_mag, p_mag, 1.0 / U.jzs_bf(t_mag, len(d_mag))))

# Nonparametric / outlier diagnostics on primary wd
v_prim = W['w_diff'].values
subs_prim = W['sub'].values
wilc = sps.wilcoxon(v_prim)
t10 = sps.trim_mean(v_prim, 0.10)
t20 = sps.trim_mean(v_prim, 0.20)
med = float(np.median(v_prim))
hl_pairs = [(v_prim[i] + v_prim[j]) / 2.0 for i in range(len(v_prim)) for j in range(i, len(v_prim))]
hl_est = float(np.median(hl_pairs))
rng_boot = np.random.default_rng(0)
boot_means = [rng_boot.choice(v_prim, size=len(v_prim), replace=True).mean() for _ in range(20000)]
boot_lo, boot_hi = [float(x) for x in np.percentile(boot_means, [2.5, 97.5])]
max_idx = int(np.argmax(v_prim))
max_sub, max_val = subs_prim[max_idx], float(v_prim[max_idx])
max_share = 100.0 * max_val / float(np.sum(v_prim))
# LOO excluding max individual & excluding worst-case LOO individual
loo_ts, loo_ps = [], []
for i in range(len(v_prim)):
    ti, pi = sps.ttest_1samp(np.delete(v_prim, i), 0)
    loo_ts.append(ti); loo_ps.append(pi)
worst_idx = int(np.argmax(loo_ps))
worst_sub = subs_prim[worst_idx]
say('  Nonparametric / outlier diagnostics (primary N=30):')
say('    Wilcoxon signed-rank: W = %.1f, p = %.4f' % (wilc.statistic, wilc.pvalue))
say('    Median = %+.4f; Hodges-Lehmann = %+.4f; 10%% trimmed = %+.4f; 20%% trimmed = %+.4f'
    % (med, hl_est, t10, t20))
say('    Bootstrap 95%% CI (20,000 resamples, seed=0): [%+.4f, %+.4f]' % (boot_lo, boot_hi))
say('    Largest individual w_diff: %s = %+.4f (%.1f%% of sum); omitting %s -> t(%d)=%.3f, p=%.4f, BF10=%.2f'
    % (max_sub, max_val, max_share, max_sub, len(v_prim) - 2, loo_ts[max_idx], loo_ps[max_idx],
       U.jzs_bf(loo_ts[max_idx], len(v_prim) - 1)))
say('    Worst-case LOO participant: %s (w_diff=%+.4f); omitting %s -> t(%d)=%.3f, p=%.4f, BF10=%.2f'
    % (worst_sub, v_prim[worst_idx], worst_sub, len(v_prim) - 2, loo_ts[worst_idx], loo_ps[worst_idx],
       U.jzs_bf(loo_ts[worst_idx], len(v_prim) - 1)))
pd.DataFrame(rob_rows).to_csv(os.path.join(RES, 'w_robustness.csv'), index=False, encoding='utf-8-sig')

# ==================================================================== 4. Residual SD Ratios
rule('4. Cross-Condition Precision: Residual SD Ratios (Exact OLS sqrt(RSS / (n - k)))')
say('Per participant x condition: err ~ 1 [+ delta] + ori(theta_stop); residual SD = sqrt(RSS / (n - k)).')
say('Paired across participants on the log scale: ratio = exp(mean(log(SD_a / SD_b))).')
KEY = [('C/A', 'C', 'A', 'Consistent vs No-shadow (Long)'),
       ('E/A', 'E', 'A', 'Conflicting vs No-shadow (Long)'),
       ('E/C', 'E', 'C', 'Conflicting vs Consistent (Long)'),
       ('D/B', 'D', 'B', 'Consistent vs No-shadow (Short)'),
       ('F/B', 'F', 'B', 'Conflicting vs No-shadow (Short)'),
       ('F/D', 'F', 'D', 'Conflicting vs Consistent (Short)'),
       ('B/A', 'B', 'A', 'Short vs Long (No-shadow)'),
       ('F/E', 'F', 'E', 'Short vs Long (Conflicting)')]
rows = []
for lab, cn, cd, desc in KEY:
    r, p, n, lo, hi, bf = U.sd_ratio(D, cn, cd, True)
    rows.append(dict(contrast=lab, description=desc, ratio=r, ci_lo=lo, ci_hi=hi, p=p,
                     BF10=bf, BF01=(1.0 / bf if bf and bf > 0 else np.nan), N=n))
SD = pd.DataFrame(rows)
say('')
say(SD.to_string(index=False, float_format=lambda v: '%.4f' % v))
SD.to_csv(os.path.join(RES, 'sd_ratio.csv'), index=False, encoding='utf-8-sig')

# ==================================================================== 5. Mean |err| Ratios
rule('5. Cross-Condition Precision: Mean Absolute Error |err| (Independent Estimator)')
say('Per participant x condition mean |adjErrDeg|, paired on the log scale.')


def mean_ae(dat, cond):
    return dat[dat.cond == cond].groupby('sub').ae.mean()


def ratio_ae(dat, cn, cd):
    a, b = mean_ae(dat, cn), mean_ae(dat, cd)
    q = np.log(a / b).dropna()
    t, p = sps.ttest_1samp(q, 0)
    lo, hi = sps.t.interval(0.95, len(q) - 1, loc=q.mean(), scale=sps.sem(q))
    return (float(np.exp(q.mean())), float(p), float(np.exp(lo)), float(np.exp(hi)),
            U.jzs_bf(t, len(q)), len(q))


rows = []
for lab, cn, cd, desc in KEY:
    r, p, lo, hi, bf, n = ratio_ae(D, cn, cd)
    rows.append(dict(contrast=lab, description=desc, ratio=r, ci_lo=lo, ci_hi=hi, p=p,
                     BF10=bf, BF01=(1.0 / bf if bf > 0 else np.nan), N=n))
AB = pd.DataFrame(rows)
say('')
say(AB.to_string(index=False, float_format=lambda v: '%.4f' % v))
AB.to_csv(os.path.join(RES, 'abs_ratio.csv'), index=False, encoding='utf-8-sig')

say('')
say('Mean and median |err| by condition:')
cond_mean = D.groupby('cond').ae.agg(['mean', 'median', 'size'])
cond_mean.columns = ['mean_abs_err', 'median_abs_err', 'trials']
say(cond_mean.to_string(float_format=lambda v: '%.2f' % v))
cond_mean.to_csv(os.path.join(RES, 'abs_by_condition.csv'), encoding='utf-8-sig')

say('')
say('Mean |err| as a function of shadow offset |delta| (delta=0 from C/D) with Cousineau-Morey within-subject SE:')
rows = []
for shape, c0, cD in [('Long', 'C', 'E'), ('Short', 'D', 'F')]:
    wide = {}
    for ad in (0, 10, 20):
        part = D[D.cond == c0] if ad == 0 else D[(D.cond == cD) & (D.ad == ad)]
        wide[ad] = part.groupby('sub').ae.mean()
    wide_df = pd.DataFrame(wide)
    ses = cousineau_morey_se(wide_df)
    for ad in (0, 10, 20):
        part = D[D.cond == c0] if ad == 0 else D[(D.cond == cD) & (D.ad == ad)]
        rows.append(dict(shape=shape, abs_delta=ad,
                         mean_abs_err=float(part.ae.mean()),
                         subj_mean_abs_err=float(wide_df[ad].mean()),
                         median_abs_err=float(part.ae.median()),
                         se_within=float(ses[ad])))
DL = pd.DataFrame(rows)
say(DL.to_string(index=False, float_format=lambda v: '%.3f' % v))
DL.to_csv(os.path.join(RES, 'abs_by_delta.csv'), index=False, encoding='utf-8-sig')


def slope_abs(dat, c0, cD):
    out = {}
    for s, g in dat.groupby('sub'):
        parts = [g[g.cond == c0].assign(ad=0.0)]
        for ad in (10, 20):
            parts.append(g[(g.cond == cD) & (g.ad == ad)])
        gg = pd.concat(parts)
        if len(gg) >= 20:
            out[s] = np.polyfit(gg.ad.values.astype(float), gg.ae.values.astype(float), 1)[0]
    return pd.Series(out)


say('')
say('Per-participant |err| ~ |delta| slopes:')
rows = []
sl, ss = slope_abs(D, 'C', 'E'), slope_abs(D, 'D', 'F')
for lab, v in [('Long', sl), ('Short', ss), ('Short - Long', (ss - sl).dropna())]:
    t, p = sps.ttest_1samp(v.values, 0)
    lo, hi = ci95(v.values)
    rows.append(dict(metric=lab, N=len(v), slope=float(v.mean()), ci_lo=float(lo), ci_hi=float(hi),
                     p=float(p), BF01=(1.0 / U.jzs_bf(t, len(v)))))
SL = pd.DataFrame(rows)
say(SL.to_string(index=False, float_format=lambda v: '%.4f' % v))
SL.to_csv(os.path.join(RES, 'abs_slope.csv'), index=False, encoding='utf-8-sig')

say('')
say('Shape x Shadow-Presence interaction (difference of log ratios):')
rows = []
for lab, c1, d1, c2, d2 in [('Consistent (C/A)/(D/B)', 'C', 'A', 'D', 'B'),
                            ('Conflicting (E/A)/(F/B)', 'E', 'A', 'F', 'B')]:
    d = (np.log(mean_ae(D, c1) / mean_ae(D, d1))
         - np.log(mean_ae(D, c2) / mean_ae(D, d2))).dropna()
    t, p = sps.ttest_1samp(d.values, 0)
    lo, hi = ci95(d.values)
    rows.append(dict(interaction=lab, N=len(d), ratio=float(np.exp(d.mean())),
                     ci_lo=float(np.exp(lo)), ci_hi=float(np.exp(hi)),
                     p=float(p), BF10=U.jzs_bf(t, len(d))))
IT = pd.DataFrame(rows)
say(IT.to_string(index=False, float_format=lambda v: '%.4f' % v))
IT.to_csv(os.path.join(RES, 'abs_interaction.csv'), index=False, encoding='utf-8-sig')

# ==================================================================== 6. Detection Control Tasks
rule('6. Explicit Conflict-Detection Control Tasks (Static / Dynamic)')
rows = []
per = {}
for kind, name in (('partD_detect', 'Static'), ('partD_detect_dyn', 'Dynamic')):
    v = X[kind]
    vals = {}
    for (s, coh), g in v.groupby(['sub', 'cohort']):
        fa_n = (g.delta == 0).sum(); fa = ((g.delta == 0) & (g.no == 1)).sum()
        for lv in (0, 5, 10, 20):
            sg_n = (g.delta == lv).sum(); hit = ((g.delta == lv) & (g.no == 1)).sum()
            if lv == 0:
                vals[(s, 0)] = fa / fa_n if fa_n else np.nan
            else:
                vals[(s, lv)] = U.dprime(hit, sg_n, fa, fa_n)
    per[name] = vals
    for lv in (5, 10, 20):
        ser = pd.Series({k[0]: vv for k, vv in vals.items() if k[1] == lv}).dropna()
        t, p = sps.ttest_1samp(ser.values, 0)
        rows.append(dict(task=name, delta=str(lv), N=len(ser), mean_val=float(ser.mean()),
                         sd_val=float(ser.std(ddof=1)), p=float(p), BF10=U.jzs_bf(t, len(ser))))
    fa_ser = pd.Series({k[0]: vv for k, vv in vals.items() if k[1] == 0}).dropna()
    rows.append(dict(task=name, delta='FA_rate', N=len(fa_ser), mean_val=float(fa_ser.mean()),
                     sd_val=float(fa_ser.std(ddof=1)), p=np.nan, BF10=np.nan))
DT = pd.DataFrame(rows)
say(DT.to_string(index=False, float_format=lambda v: '%.4f' % v))
DT.to_csv(os.path.join(RES, 'detection.csv'), index=False, encoding='utf-8-sig')

say('')
say('Static vs Dynamic (paired across participants):')
for lv in (10, 20):
    a = pd.Series({k[0]: vv for k, vv in per['Static'].items() if k[1] == lv})
    b = pd.Series({k[0]: vv for k, vv in per['Dynamic'].items() if k[1] == lv})
    d = (a - b).dropna()
    t, p = sps.ttest_1samp(d.values, 0)
    say('  |delta|=%2d deg: Static - Dynamic = %+.3f, t(%d) = %+.2f, p = %.4f, BF10 = %.2f'
        % (lv, d.mean(), len(d) - 1, t, p, U.jzs_bf(t, len(d))))

say('')
say('Correlations between explicit detection d\' (|delta|=20 deg) and main-task w_diff:')
w_idx = W.set_index('sub')['w_diff']
for task_name in ('Static', 'Dynamic'):
    d20 = pd.Series({k[0]: vv for k, vv in per[task_name].items() if k[1] == 20})
    both = pd.concat([w_idx, d20.rename('d20')], axis=1).dropna()
    r_val, p_val = sps.pearsonr(both['w_diff'], both['d20'])
    say('  %s d\'(20 deg) vs w_diff (N=%d): r = %+.4f, p = %.4f' % (task_name, len(both), r_val, p_val))

# Sensitivity check: Static detection restricted to 500 ms participants only (n = 26)
v_st = X['partD_detect']
if 'viewMs' in v_st.columns:
    v_500 = v_st[pd.to_numeric(v_st.viewMs, errors='coerce') == 500]
    s500_rows = []
    vals500 = {}
    for s, g in v_500.groupby('sub'):
        fa_n = (g.delta == 0).sum(); fa = ((g.delta == 0) & (g.no == 1)).sum()
        vals500[(s, 0)] = fa / fa_n if fa_n else np.nan
        for lv in (5, 10, 20):
            sg_n = (g.delta == lv).sum(); hit = ((g.delta == lv) & (g.no == 1)).sum()
            vals500[(s, lv)] = U.dprime(hit, sg_n, fa, fa_n)
    say('')
    say('Static detection sensitivity check (500 ms exposure only, excluding S01-S04 800 ms):')
    for lv in (5, 10, 20):
        ser = pd.Series({k[0]: vv for k, vv in vals500.items() if k[1] == lv}).dropna()
        t, p = sps.ttest_1samp(ser.values, 0)
        s500_rows.append(dict(task='Static_500ms', delta=str(lv), N=len(ser),
                              mean_val=float(ser.mean()), sd_val=float(ser.std(ddof=1)),
                              p=float(p), BF10=U.jzs_bf(t, len(ser))))
    fa500 = pd.Series({k[0]: vv for k, vv in vals500.items() if k[1] == 0}).dropna()
    s500_rows.append(dict(task='Static_500ms', delta='FA_rate', N=len(fa500),
                          mean_val=float(fa500.mean()), sd_val=float(fa500.std(ddof=1)),
                          p=np.nan, BF10=np.nan))
    S500 = pd.DataFrame(s500_rows)
    say(S500.to_string(index=False, float_format=lambda v: '%.4f' % v))
    S500.to_csv(os.path.join(RES, 'detection_500ms_n26.csv'), index=False, encoding='utf-8-sig')
    for lv in (10, 20):
        a = pd.Series({k[0]: vv for k, vv in vals500.items() if k[1] == lv})
        b = pd.Series({k[0]: vv for k, vv in per['Dynamic'].items() if k[1] == lv})
        d = (a - b).dropna()
        t, p = sps.ttest_1samp(d.values, 0)
        say('  500ms-only |delta|=%2d deg: Static - Dynamic = %+.3f, t(%d) = %+.2f, p = %.4f'
            % (lv, d.mean(), len(d) - 1, t, p))

# ==================================================================== Diagnostic Figure 1
fig = plt.figure(figsize=(14.4, 5.4))
gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.0], wspace=0.16)

ax = fig.add_subplot(gs[0, 0])
order = list(W.groupby('cohort').groups.keys()) + ['All']
cols = ['#4c72b0', '#55a868', '#c44e52', '#8172b2', '#222222']
for i, k in enumerate(order):
    if k == 'All':
        v = W.w_diff.values
        m = v.mean(); lo, hi = ci95(v)
        ax.errorbar(m, i, xerr=[[m - lo], [hi - m]], fmt='D', color=cols[i],
                    ms=9, capsize=5, lw=2)
    else:
        v = W[W.cohort == k].w_diff.values
        ax.scatter(v, np.full(len(v), i) + np.linspace(-.13, .13, len(v)),
                   s=34, color=cols[i], alpha=.85, edgecolor='white', lw=.6)
        m = v.mean()
        ax.plot([m], [i + .28], marker='|', ms=14, color=cols[i], lw=2)
        if len(v) >= 4:
            lo, hi = ci95(v)
            ax.errorbar(m, i + .28, xerr=[[m - lo], [hi - m]], fmt='none',
                        color=cols[i], capsize=3, lw=1.6)
ax.axvline(0, color='0.35', lw=1, ls=':')
ax.set_xlim(-0.45, 0.55)
ax.set_yticks(range(len(order)))
ax.set_yticklabels(['%s (N=%d)' % (k, len(W.w_diff) if k == 'All' else len(W[W.cohort == k]))
                    for k in order], fontsize=10.5)
ax.set_xlabel('Shadow weight difference w_diff (Short - Long)', fontsize=11)
ax.set_title('A  Per-participant w_diff (dots = observers, bar = mean +/- 95% CI)', fontsize=11.5, pad=8)
ax.grid(axis='x', alpha=.25)

ax2 = fig.add_subplot(gs[0, 1])
y = np.arange(len(SD))[::-1]
for i, r in SD.iterrows():
    sig = r.p < .05
    ax2.errorbar(r.ratio, y[i], xerr=[[r.ratio - r.ci_lo], [r.ci_hi - r.ratio]],
                 fmt='o', ms=7, color='#c00000' if sig else '0.45',
                 capsize=4, lw=1.8 if sig else 1.2)
ax2.axvline(1, color='0.3', lw=1, ls=':')
ax2.yaxis.tick_right(); ax2.set_yticks(y)
ax2.set_yticklabels(['%s  %s' % (r.contrast, r.description) for _, r in SD.iterrows()], fontsize=9.5)
ax2.set_xlabel('Residual SD ratio (>1 = larger variability in numerator)', fontsize=11)
ax2.set_title('B  Cross-condition residual SD ratios (red = 95% CI excludes 1)', fontsize=11.5, pad=8)
ax2.grid(axis='x', alpha=.25)
fig.suptitle('Experiment 2 Main Results (N = %d, %d trials)' % (D['sub'].nunique(), len(D)),
             fontsize=14, y=0.99)
fig.subplots_adjust(top=0.87, right=0.82)
fig.savefig(os.path.join(RES, 'fig_main.png'), dpi=150, facecolor='white', bbox_inches='tight')
plt.close(fig)
say('')
say('Saved results/fig_main.png')

# ==================================================================== Diagnostic Figure 2
fig = plt.figure(figsize=(13.6, 5.2))
gs = fig.add_gridspec(1, 2, width_ratios=[1.0, 1.15], wspace=0.22)
ax = fig.add_subplot(gs[0, 0])
for shape, col, mk in [('Long', '#1f4e79', 'o'), ('Short', '#c00000', 's')]:
    sub = DL[DL['shape'] == shape]
    ax.errorbar(sub['abs_delta'], sub['mean_abs_err'], yerr=sub['se_within'],
                marker=mk, color=col, lw=2, ms=7, capsize=3, label=f'{shape} rod')
    for _, r in sub.iterrows():
        ax.annotate('%.2f' % r['mean_abs_err'], (r['abs_delta'], r['mean_abs_err']),
                    textcoords='offset points', xytext=(0, 10), ha='center', fontsize=9.5, color=col)
ax.set_xticks([0, 10, 20])
ax.set_xlabel('Absolute shadow offset |delta| (deg)', fontsize=11)
ax.set_ylabel('Mean |adjustment error| (deg)', fontsize=11)
ax.set_title('A  Mean |error| across |delta| (+/- 1 within-subject SE)', fontsize=11.5, pad=8)
ax.legend(fontsize=10.5); ax.grid(alpha=.25)

ax2 = fig.add_subplot(gs[0, 1])
y = np.arange(len(AB))[::-1]
for i, r in AB.iterrows():
    sig = r.p < .05
    ax2.errorbar(r.ratio, y[i], xerr=[[r.ratio - r.ci_lo], [r.ci_hi - r.ratio]],
                 fmt='o', ms=7, color='#c00000' if sig else '0.45',
                 capsize=4, lw=1.8 if sig else 1.2)
ax2.axvline(1, color='0.3', lw=1, ls=':')
ax2.yaxis.tick_right(); ax2.set_yticks(y)
ax2.set_yticklabels(['%s  %s' % (r.contrast, r.description) for _, r in AB.iterrows()], fontsize=9.5)
ax2.set_xlabel('Mean |error| ratio (>1 = larger error in numerator)', fontsize=11)
ax2.set_title('B  Cross-condition mean |error| ratios (red = 95% CI excludes 1)', fontsize=11.5, pad=8)
ax2.grid(axis='x', alpha=.25)
fig.suptitle('Absolute Error Analysis (N = %d, %d trials)' % (D['sub'].nunique(), len(D)),
             fontsize=14, y=0.99)
fig.subplots_adjust(top=0.87, right=0.82)
fig.savefig(os.path.join(RES, 'fig_abs.png'), dpi=150, facecolor='white', bbox_inches='tight')
plt.close(fig)
say('Saved results/fig_abs.png')

with open(os.path.join(RES, 'report.txt'), 'w', encoding='utf-8') as f:
    f.write('\n'.join(REPORT) + '\n')
say('')
say('Saved results/report.txt')
