# -*- coding: utf-8 -*-
r"""
================================================================================
用法
    # 指定批次（前缀=目录），可给任意多批；后缀即被试编号前缀，用于避免重名
    python unbiased_analysis.py --batch OLD=D:\\...\\data1103\\data \
                                --batch NEW=D:\\...\\data1109\\data

    # 不给参数时用下面的 DEFAULTS
    python core.py --batch S=..\data

它会做
    1. 结构核对：每被试的试次数、格子数、起点帧格点数、步长
    2. **配平核对**：每被试「条件 × 朝向」与「Δ × 朝向」的卡方（严格正交的 cohort 应为 0）
    3. 影子权重 w：原始 + 朝向校正（逐被试逐形状，含被试级 BF / 符号检验 / 留一）
    4. SD 比值：原始 + **无偏残差法**（扣朝向 + 扣 Δ + 自由度校正）
    5. 检测任务：d′（log-linear 校正）、静态 vs 动态配对
    6. 输出 out/*.csv 便于追溯

它【故意不做】什么（重要）
    ✗ 不用「同朝向区间内配对」的 SD 比值。这个估计量在两组试次数不等时
      会凭空造出约 +11% 的比值（E/F 每格 140、A–D 每格 35 时，E/A 与 E/C
      实测偏置 +11.4% / +11.1%；试次数相同的对比不受影响）。
    ✗ 不在物体完全可见的条件下假设「最优线索整合」能定出 w 的理论值——
      影子是同一物体的确定性重投影，与物体线索共线，最优性不约束 w。
"""

import argparse
import glob
import math
import os
import sys
import warnings

import numpy as np
import pandas as pd
from scipy import integrate, stats as sps

warnings.filterwarnings('ignore', category=RuntimeWarning)

# ============================================================ 默认批次
_HERE = os.path.dirname(os.path.abspath(__file__))
DEFAULTS = [('S', os.path.join(os.path.dirname(_HERE), 'data'))]
OUTDIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'out')

LAB = {'A': '长·无影', 'B': '短·无影', 'C': '长·Δ=0', 'D': '短·Δ=0',
       'E': '长·Δ≠0', 'F': '短·Δ≠0'}
PAIRS = [('C', 'A', 'C/A 一致vs无影(长)'), ('E', 'A', 'E/A 冲突vs无影(长)'),
         ('E', 'C', 'E/C 冲突vs一致(长)'), ('D', 'B', 'D/B 一致vs无影(短)'),
         ('F', 'B', 'F/B 冲突vs无影(短)'), ('F', 'D', 'F/D 冲突vs一致(短)'),
         ('B', 'A', 'B/A 短vs长(无影)'), ('F', 'E', 'F/E 短vs长(冲突)')]


# ============================================================ 读数据
def _csvs(root, kind):
    """读某类数据的全部 CSV，排除 anx_* 生成的 *_summary_*.csv（那是汇总产物）"""
    fs = [f for f in sorted(glob.glob(os.path.join(root, kind, kind + '_*.csv')))
          if 'summary' not in os.path.basename(f)]
    return fs


def load_main(root, prefix):
    fs = _csvs(root, 'partD')
    if not fs:
        return None
    d = pd.concat([pd.read_csv(f, encoding='utf-8-sig') for f in fs], ignore_index=True)
    if 'subID' not in d.columns:
        return None
    d = d[d.subID.notna()].copy()
    d['sub'] = prefix + d.subID.apply(lambda v: f'{int(float(v)):02d}')
    d = d[pd.to_numeric(d.isPractice, errors='coerce').fillna(1).astype(int) == 0].copy()
    if d.empty:
        return None
    d['cond'] = d.cond.astype(str).str[0]
    d['stopAng'] = (pd.to_numeric(d.stopFrame).astype(int) - 1) % 360.0
    d['err'] = pd.to_numeric(d.adjErrDeg).astype(float)
    d['delta'] = pd.to_numeric(d.deltaDeg).astype(float)
    d['short'] = pd.to_numeric(d.morph).astype(int) == 1
    d['hasShd'] = pd.to_numeric(d.hasShd).astype(int) == 1
    # CSV 自带 batch 列时（合并数据集里就有）优先用它；否则用命令行前缀
    if 'batch' not in d.columns:
        d['batch'] = prefix
    return d


def load_det(root, kind, prefix):
    fs = _csvs(root, kind)
    if not fs:
        return None
    x = pd.concat([pd.read_csv(f, encoding='utf-8-sig') for f in fs], ignore_index=True)
    if 'subID' not in x.columns:
        return None
    x = x[x.subID.notna()].copy()
    x['sub'] = prefix + x.subID.apply(lambda v: f'{int(float(v)):02d}')
    x = x[pd.to_numeric(x.isPractice, errors='coerce').fillna(1).astype(int) == 0].copy()
    if x.empty:
        return None
    if 'batch' not in x.columns:
        x['batch'] = prefix
    x['no'] = pd.to_numeric(x.saidNo).astype(float)
    x['delta'] = pd.to_numeric(x.deltaDeg).astype(float)
    return x


# ============================================================ 朝向基函数
def off90(a):
    return (a + 45) % 90 - 45


def ori(a):
    th = np.deg2rad(a)
    return np.column_stack([off90(a), np.cos(th), np.sin(th),
                            np.cos(2 * th), np.sin(2 * th)])


# ============================================================ 结构 / 配平
def balance_table(dat):
    rows = []
    for s, g in dat.groupby('sub'):
        lat = np.sort(g.stopAng.unique())
        cells = g.groupby(['cond', 'delta']).ngroups
        per = sorted(g.groupby(['cond', 'delta']).size().unique())
        full = all(np.array_equal(np.sort(x.stopAng.values), lat)
                   for _, x in g.groupby(['cond', 'delta']))
        tab = pd.crosstab(g.cond, g.stopAng)
        chi = sps.chi2_contingency(tab.values)
        rows.append(dict(batch=g.batch.iloc[0], sub=s, n=len(g), cells=cells,
                         per_cell=per[0] if len(per) == 1 else str(per),
                         n_lat=len(lat),
                         step=int(np.unique(np.diff(lat))[0]) if len(lat) > 1 else np.nan,
                         full_coverage=full, chi2=chi.statistic, df=tab.shape[0] * 0 + (tab.shape[0] - 1) * (tab.shape[1] - 1),
                         p=chi.pvalue))
    return pd.DataFrame(rows)


def balance_det(dat, kind):
    ac = 'objFrame' if 'objFrame' in dat.columns else 'stopFrame'
    rows = []
    for s, g in dat.groupby('sub'):
        lat = np.sort(pd.to_numeric(g[ac]).astype(int).unique())
        full = all(np.array_equal(np.sort(pd.to_numeric(x[ac]).astype(int).values), lat)
                   for _, x in g.groupby('delta'))
        tab = pd.crosstab(g.delta, pd.to_numeric(g[ac]).astype(int))
        chi = sps.chi2_contingency(tab.values)
        rows.append(dict(task=kind, batch=g.batch.iloc[0], sub=s, n=len(g),
                         n_delta=g.delta.nunique(),
                         per_level=int(g.groupby('delta').size().iloc[0]),
                         n_lat=len(lat), full_coverage=full,
                         chi2=chi.statistic, p=chi.pvalue))
    return pd.DataFrame(rows)


# ============================================================ w
def w_by_subject(dat, short, corrected, min_trials=20, nonzero_only=True):
    """Per-subject shadow-pull slope w across conflicting-shadow trials (delta != 0)."""
    out = {}
    for s, g in dat.groupby('sub'):
        gg = g[g.short == short]
        if nonzero_only:
            gg = gg[gg.delta != 0]
        if len(gg) < min_trials:
            continue
        y = gg.err.values.astype(float)
        dl = gg.delta.values.astype(float)
        if corrected:
            X = np.column_stack([np.ones(len(gg)), dl, ori(gg.stopAng.values)])
            b, _, _, _ = np.linalg.lstsq(X, y, rcond=None)
            out[s] = float(b[1])
        else:
            out[s] = float(np.polyfit(dl, y, 1)[0])
    return pd.Series(out)


def jzs_bf(t, n, r=0.707):
    """Exact two-sided one-sample JZS Bayes factor BF10 (Rouder et al., 2009)."""
    df = n - 1
    if df < 1 or not np.isfinite(t):
        return np.nan

    def integrand(g):
        ng = 1.0 + n * g * r * r
        return ((ng ** -0.5)
                * ((1.0 + t * t / (ng * df)) ** (-n / 2.0))
                * ((2.0 * np.pi) ** -0.5)
                * (g ** -1.5)
                * np.exp(-1.0 / (2.0 * g)))

    num, _ = integrate.quad(integrand, 0.0, np.inf, limit=300)
    den = (1.0 + t * t / df) ** (-n / 2.0)
    return float(num / den)


def summarize(diff, label):
    q = pd.Series(diff).dropna()
    n = len(q)
    if n < 2:
        return dict(label=label, n=n, mean=float(q.mean()) if n else np.nan,
                    lo=np.nan, hi=np.nan, t=np.nan, p=np.nan, bf=np.nan,
                    npos=int((q > 0).sum()), p_sign=np.nan)
    m = q.mean(); se = q.std(ddof=1) / math.sqrt(n); tc = sps.t.ppf(.975, n - 1)
    t = sps.ttest_1samp(q, 0)
    npos = int((q > 0).sum())
    p_sign = 2 * min(sps.binom.cdf(npos, n, .5), 1 - sps.binom.cdf(npos - 1, n, .5))
    return dict(label=label, n=n, mean=m, lo=m - tc * se, hi=m + tc * se,
                t=float(t.statistic), p=float(t.pvalue), bf=jzs_bf(t.statistic, n),
                npos=npos, p_sign=float(p_sign))


# ============================================================ SD 比值（无偏）
def sd_resid(dat, cond, correct):
    """Per-subject, per-condition OLS residual SD: sqrt(RSS / (n - k))."""
    out = {}
    for s, g in dat[dat.cond == cond].groupby('sub'):
        e = g.err.values.astype(float)
        cols = [np.ones(len(e))]; k = 1
        if correct:
            if g.delta.nunique() > 1:                       # E / F
                cols.append(g.delta.values.astype(float)); k += 1
            o = ori(g.stopAng.values); cols.append(o); k += o.shape[1]
        X = np.column_stack(cols)
        b, _, _, _ = np.linalg.lstsq(X, e, rcond=None)
        r = e - X @ b
        out[s] = math.sqrt(float(np.dot(r, r)) / max(len(e) - k, 1))
    return pd.Series(out)


def sd_ratio(dat, cn, cd, correct):
    """返回 (比值, p, n, CI下限, CI上限, BF10)。
       比值 = exp(mean(log(SD_a/SD_b)))，即在几何尺度上配对；CI 由 log 尺度的 t 区间反变换。"""
    a = sd_resid(dat, cn, correct)
    b = sd_resid(dat, cd, correct)
    q = np.log(a / b).dropna()
    n = len(q)
    if n < 2:
        return np.nan, np.nan, n, np.nan, np.nan, np.nan
    t, p = sps.ttest_1samp(q, 0)
    ci = sps.t.interval(0.95, n - 1, loc=q.mean(), scale=sps.sem(q))
    bf = jzs_bf(t, n)
    return (float(np.exp(q.mean())), float(p), n,
            float(np.exp(ci[0])), float(np.exp(ci[1])), float(bf))


# ============================================================ 检测
def dprime(hit, n_sig, fa, n_noise):
    h = (hit + .5) / (n_sig + 1)
    f = (fa + .5) / (n_noise + 1)
    return float(sps.norm.ppf(h) - sps.norm.ppf(f))


def det_table(dat, levels=(5, 10, 20)):
    z = dat[dat.delta == 0]
    rows = []
    for s, g in dat.groupby('sub'):
        zz = z[z['sub'] == s]
        for dl in levels:
            gg = g[g.delta == dl]
            if len(gg) == 0 or len(zz) == 0:
                continue
            rows.append(dict(sub=s, batch=g.batch.iloc[0], delta=dl,
                             dp=dprime(gg.no.sum(), len(gg), zz.no.sum(), len(zz)),
                             fa=float(zz.no.mean())))
    return pd.DataFrame(rows)


def seq_duplication(mains):
    """检查每名被试的试次序列是否互不相同——刺激独立性的直接证据。
       同一序列组内：条件顺序、Δ、起点帧、光照逐试次完全相同。
       逐被试的 χ² 只能说明该人自身的条件与朝向无关，不能说明被试之间互相独立，
       所以这一项与配平检查是两个不同的自由度，都要看。"""
    rows = []
    for pref, m in mains.items():
        sig = {}
        for s, g in m.groupby('sub'):
            g = g.sort_values('trial') if 'trial' in g.columns else g
            sig[s] = tuple(zip(g.cond, g.delta.astype(int), g.stopAng.astype(int)))
        groups = {}
        for s, k in sig.items():
            groups.setdefault(k, []).append(s)
        best = max(groups.values(), key=len)
        rows.append(dict(batch=pref, n_sub=len(sig), n_seq=len(groups),
                         largest=len(best), members=','.join(sorted(best))))
    return pd.DataFrame(rows)


# ============================================================ 主流程
def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--batch', action='append', default=[],
                    help='前缀=目录，可重复。例如 --batch NEW=D:\\...\\data1109\\data')
    ap.add_argument('--no-csv', action='store_true', help='不写 out/*.csv')
    a = ap.parse_args()

    specs = []
    for b in a.batch:
        if '=' not in b:
            sys.exit(f'--batch 需要形如 PREFIX=DIR，收到: {b}')
        p, d = b.split('=', 1)
        specs.append((p.strip(), d.strip()))
    if not specs:
        specs = DEFAULTS

    os.makedirs(OUTDIR, exist_ok=True)
    mains, dets = {}, {}
    for pref, root in specs:
        m = load_main(root, pref)
        if m is None:
            print(f'[跳过] {pref}: {root} 下没有可用的 partD 数据')
            continue
        mains[pref] = m
        for kind in ('partD_detect', 'partD_detect_dyn'):
            d = load_det(root, kind, pref)
            if d is not None:
                dets.setdefault(kind, []).append(d)
    if not mains:
        sys.exit('没有读到任何主任务数据')

    # 若某个目录里含多个批次（如合并数据集），按 batch 列拆开分别报告
    _exp = {}
    for pref, m in mains.items():
        vals = list(pd.unique(m['batch']))
        if len(vals) > 1:
            for bv in vals:
                g = m[m['batch'] == bv]
                _exp.setdefault(str(bv), g)
        else:
            _exp.setdefault(pref, m)
    mains = _exp

    print('=' * 100)
    print('一、数据构成')
    print('=' * 100)
    for pref, m in mains.items():
        print(f'  {pref:<5} {m["sub"].nunique():>3} 人 / {len(m):>6} 试次   '
              f'每人试次 {sorted(m.groupby("sub").size().unique())}   {specs[0][1] if False else ""}')
    ALL = pd.concat(mains.values(), ignore_index=True)
    print(f'  合并  {ALL["sub"].nunique():>3} 人 / {len(ALL):>6} 试次')

    print('\n' + '-' * 100)
    print('  ★ 序列独立性（每名被试的试次序列是否互不相同）')
    S = seq_duplication(mains)
    print(f"  {'批次':<6}{'被试数':>7}{'不同序列':>9}{'最大重复组':>11}   成员")
    for _, r in S.iterrows():
        tag = 'OK' if r.n_seq == r.n_sub else f'★ 有 {r.n_sub - r.n_seq + 1} 人序列相同'
        print(f'  {r.batch:<6}{int(r.n_sub):>7}{int(r.n_seq):>9}{int(r.largest):>11}   '
              f'{r.members[:60]}  [{tag}]')
    print('  说明：同一序列组内条件/Δ/朝向/光照逐试次相同。n_seq 越接近 n_sub，刺激独立性越强。')

    # ---------------- 配平 ----------------
    print('\n' + '=' * 100)
    print('二、配平核对（条件 × 朝向 的卡方；严格正交的 cohort 应为 0）')
    print('=' * 100)
    B = balance_table(ALL)
    print(f"  {'批次':<5}{'被试':<6}{'试次':>6}{'格子':>6}{'每格':>6}{'格点':>6}{'步长':>5}{'全格点':>8}{'chi2':>12}{'p':>10}")
    for _, r in B.iterrows():
        flag = 'OK' if r.chi2 < 1e-6 else ('显著' if r['p'] < .05 else '')
        print(f'  {r.batch:<5}{r["sub"]:<6}{int(r.n):>6}{int(r.cells):>6}{str(r.per_cell):>6}'
              f'{int(r.n_lat):>6}{r.step:>5}{str(r.full_coverage):>8}{r.chi2:>12.4f}{r["p"]:>10.3g}  {flag}')
    n_bad = int((B.chi2 > 1e-6).sum())
    print(f'  → 严格正交的被试 {len(B) - n_bad}/{len(B)}；非正交 {n_bad} 人（这些人的批次需要朝向校正）')

    for kind, lst in dets.items():
        Dk = pd.concat(lst, ignore_index=True)
        T = balance_det(Dk, kind)
        print(f'\n  --- {kind} ---')
        print(f"  {'批次':<5}{'被试':<6}{'试次':>6}{'档数':>5}{'每档':>5}{'格点':>5}{'全格点':>8}{'chi2':>11}{'p':>10}")
        for _, r in T.iterrows():
            print(f'  {r.batch:<5}{r["sub"]:<6}{int(r.n):>6}{int(r.n_delta):>5}{int(r.per_level):>5}'
                  f'{int(r.n_lat):>5}{str(r.full_coverage):>8}{r.chi2:>11.4f}{r["p"]:>10.3g}')
        print(f'  → 严格正交 {int((T.chi2 < 1e-6).sum())}/{len(T)}')

    # ---------------- w ----------------
    print('\n' + '=' * 100)
    print('三、影子权重 w')
    print('=' * 100)
    wrows = []
    for tag, dat in list(mains.items()) + ([('ALL', ALL)] if len(mains) > 1 else []):
        print(f'\n  --- {tag}（N={dat["sub"].nunique()}）---')
        for lab, corr in (('原始    ', False), ('朝向校正', True)):
            wl = w_by_subject(dat, False, corr)
            ws = w_by_subject(dat, True, corr)
            wd = (ws - wl).dropna()
            s = summarize(wd, lab.strip())
            same = np.allclose(wl.values, w_by_subject(dat, False, not corr).values) and corr
            print(f'    {lab}  w_长={wl.mean():+.4f}  w_短={ws.mean():+.4f}  '
                  f'w_diff={s["mean"]:+.4f}[{s["lo"]:+.4f},{s["hi"]:+.4f}]  '
                  f't={s["t"]:+.2f} p={s["p"]:.4f} BF10={s["bf"]:.2f}  正号 {s["npos"]}/{s["n"]}(p={s["p_sign"]:.3f})'
                  + ('   ← 与原始完全相同（朝向正交，校正不起作用）' if same else ''))
            for ss, vv in wl.items():
                wrows.append(dict(scope=tag, method=lab.strip(), sub=ss, shape='long', w=vv))
            for ss, vv in ws.items():
                wrows.append(dict(scope=tag, method=lab.strip(), sub=ss, shape='short', w=vv))

        # 留一（用「会报告的那个口径」：不平衡批次用校正版，配平批次两者相同）
        wl = w_by_subject(dat, False, True); ws = w_by_subject(dat, True, True)
        wd = (ws - wl).dropna()
        if len(wd) >= 4:
            worst = None
            for drop in wd.index:
                q = wd.drop(drop); t = sps.ttest_1samp(q, 0)
                if t.pvalue > .05:
                    worst = (drop, q.mean(), t.pvalue)
            if worst is None:
                print(f'    留一（校正版）：剔除任一被试后 w_diff 仍显著')
            else:
                print(f'    留一（校正版）：剔除 {worst[0]} 后 p={worst[2]:.4f}（>05）→ 依赖此人，谨慎')

    # ---------------- SD 比值 ----------------
    print('\n' + '=' * 100)
    print('四、SD 比值（原始 / 无偏残差法；不用「区间配对」，它在试次数不等时有 +11% 偏置）')
    print('=' * 100)
    sdrows = []
    for tag, dat in list(mains.items()) + ([('ALL', ALL)] if len(mains) > 1 else []):
        print(f'\n  --- {tag}（N={dat["sub"].nunique()}）---')
        print(f"    {'对比':<22}{'原始':>8}{'p':>8}{'   无偏':>9}{'p':>9}"
              f"{'  95%CI(无偏)':>20}{'BF10':>8}{'BF01':>8}")
        for cn, cd, lab in PAIRS:
            r1, p1, _n1, _l1, _u1, _b1 = sd_ratio(dat, cn, cd, False)
            r3, p3, n3, l3, u3, b3 = sd_ratio(dat, cn, cd, True)
            star = ' *' if p3 < .05 else ''
            print(f'    {lab:<22}{r1:>8.3f}{p1:>8.4f}{r3:>9.3f}{p3:>9.4f}'
                  f'{"  [%.3f,%.3f]" % (l3, u3):>20}{b3:>8.2f}{1/b3:>8.2f}{star}')
            sdrows.append(dict(scope=tag, contrast=f'{cn}/{cd}', label=lab,
                               raw_ratio=r1, raw_p=p1, adj_ratio=r3, adj_p=p3, n=n3,
                               adj_ci_lo=l3, adj_ci_hi=u3, bf10=b3, bf01=1/b3))

    print('\n  说明：比值 = exp(mean(log SDa/SDb))，跨被试配对；CI 为 log 尺度 t 区间反变换；')
    print('        BF10 = JZS 贝叶斯因子（Cauchy r=.707）。BF01 大 = 支持「两条件 SD 相等」。')
    print('        A–D 每条件 35 次、E/F 每条件 140 次，故自由度校正对 E/F 与 A–D 不同；')
    print('        无偏列已校正，但跨「试次数不等」的比较（E/A、F/B 等）仍应优先看 BF 与 CI 宽度。')

    # ---------------- 检测 ----------------
    print('\n' + '=' * 100)
    print('五、检测任务')
    print('=' * 100)
    drows = []
    for kind, lst in dets.items():
        Dk = pd.concat(lst, ignore_index=True)
        print(f'\n  --- {kind} ---')
        for tag, dat in list(mains.items()) + ([('ALL', None)] if len(mains) > 1 else []):
            sub = Dk if dat is None else Dk[Dk.batch == tag]
            if sub.empty:
                continue
            R = det_table(sub)
            R['task'] = kind
            drows.append(R)
            line = f'    {tag:<5} N={sub["sub"].nunique():<3} FA={sub[sub.delta==0].no.mean()*100:4.1f}%  '
            for dl in (5, 10, 20):
                q = R[R.delta == dl].dp
                if len(q) < 2:
                    line += f'd({dl})={q.mean():+.2f}  '
                else:
                    t = sps.ttest_1samp(q, 0)
                    line += f'd({dl})={q.mean():+.2f}(p={t.pvalue:.3f})  '
            print(line)

    # 静动配对
    if 'partD_detect' in dets and 'partD_detect_dyn' in dets:
        st = pd.concat(dets['partD_detect'], ignore_index=True)
        dy = pd.concat(dets['partD_detect_dyn'], ignore_index=True)
        print('\n  --- 静态 vs 动态（逐被试配对）---')
        for dl in (10, 20):
            ta = det_table(st); tb = det_table(dy)
            sa = ta[ta.delta == dl].set_index('sub').dp
            sb = tb[tb.delta == dl].set_index('sub').dp
            q = (sb - sa.reindex(sb.index)).dropna()
            if len(q) >= 3:
                t = sps.ttest_rel(sb.reindex(q.index), sa.reindex(q.index))
                print(f'    Δ={dl}°: 静 {sa.mean():+.3f}  动 {sb.mean():+.3f}  差 {q.mean():+.3f}  '
                      f't({len(q)-1})={t.statistic:+.2f} p={t.pvalue:.4f}')

    # ---------------- 写 CSV ----------------
    if not a.no_csv:
        pd.DataFrame(wrows).to_csv(os.path.join(OUTDIR, 'w_per_subject.csv'),
                                   index=False, encoding='utf-8-sig')
        pd.DataFrame(sdrows).to_csv(os.path.join(OUTDIR, 'sd_ratios.csv'),
                                    index=False, encoding='utf-8-sig')
        B.to_csv(os.path.join(OUTDIR, 'balance_main.csv'), index=False, encoding='utf-8-sig')
        if drows:
            pd.concat(drows, ignore_index=True).to_csv(
                os.path.join(OUTDIR, 'detection.csv'), index=False, encoding='utf-8-sig')
        print(f'\n  CSV 已写入: {OUTDIR}')

    print('\n' + '=' * 100)
    print('六、本工具不采用的估计量（附理由）')
    print('=' * 100)
    print('  ✗ SD 比值的「同朝向区间内配对」：两组试次数不等时会造出约 +11% 的假比值。')
    print('    模拟（真值比 = 1.000）：E/A(140 vs 35) → 1.114，E/C → 1.111；C/A(35 vs 35) 与 F/E(140 vs 140) 无偏。')
    print('  ✗ 在物体完全可见时用「最优线索整合」给 w 定理论值：影子是同一物体的确定性重投影，')
    print('    与物体线索共线，最优性不约束 w，不能拿它证否或证实「是否被整合」。')
    print('  ✗ 对非正交 cohort 使用未校正的 w：必须用校正版。')


if __name__ == '__main__':
    main()

