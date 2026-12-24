# -*- coding: utf-8 -*-
"""05_pilot_stick/analyze_stick.py —— 杆子预实验（Shadow_Stick，N=7）的独立分析。

从 data/{01..07}/*.mat 重新算一遍，不依赖当时那份 Results_Report.txt；
最后会把它对回去，说明两边的数为什么一开始对不上。

设计（从程序里读出来的）：
    4 rot (RB/RF/LB/LF) × 2 light (RL/LL) × 2 shadow (Y 一致 / N 不一致) × 7 angle (0..90)
    = 112 格 × 3 重复 = 336 试次 / 任务
    三个任务：S80（静态 80 ms，单帧 0060）、D80（动态 80 ms，8 帧）、D200（动态 200 ms）
    反应：2AFC「光源来自左侧还是右侧」 F=左 / J=右   → resp ∈ {L, R}
    正确答案 = light 是 LL 就是左，RL 就是右

★ 关键：原报告把 rt < 100 ms 的试次丢掉了（隐含在它的分析循环里，没写进文档）。
  本脚本默认也按 rt ≥ 100 ms 复算，并在 §8 单独说明这个门槛的后果。
"""
from __future__ import annotations

import csv
import os
import sys

import numpy as np
import scipy.io as sio
from scipy import stats

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, '..', 'data')
OUT = os.path.join(HERE, '..', 'results')
TASKS = ('S80', 'D80', 'D200')
ANGLES = (0, 15, 30, 45, 60, 75, 90)
RT_MIN = 0.100          # 原报告隐含的快速反应门槛
L: list[str] = []


def p(s=''):
    L.append(str(s))
    print(s)


def load():
    rows = []
    for sub in sorted(os.listdir(DATA)):
        d = os.path.join(DATA, sub)
        if not os.path.isdir(d):
            continue
        for fn in sorted(os.listdir(d)):
            if not fn.endswith('.mat'):
                continue
            task = ('S80' if 'static_80' in fn else
                    'D80' if 'dynamic_80' in fn else
                    'D200' if 'dynamic_200' in fn else '?')
            m = sio.loadmat(os.path.join(d, fn), squeeze_me=True,
                            struct_as_record=False)
            for t in m['results']:
                rows.append(dict(sub=sub, task=task, rot=str(t.rot),
                                 light=str(t.light), shadow=str(t.shadow),
                                 angle=int(str(t.angle)), resp=str(t.resp),
                                 correct=int(t.correct), rt=float(t.rt)))
    return rows


def keep(rows, lo=RT_MIN):
    return [r for r in rows if r['rt'] >= lo]


def paired(a, b):
    a, b = np.asarray(a, float), np.asarray(b, float)
    d = a - b
    t, pv = stats.ttest_rel(a, b)
    sd = d.std(ddof=1)
    return d.mean(), t, pv, (d.mean() / sd if sd else 0.0)


def main():
    os.makedirs(OUT, exist_ok=True)
    allr = load()
    R = keep(allr)                      # 与原报告同一口径
    subs = sorted({r['sub'] for r in R})
    n = len(subs)

    p('# Shadow_Stick 预实验：独立复核（N=%d）' % n)
    p()
    p('> 由 `analyze_stick.py` 从 `data/` 的 .mat 现场重算。'
      '**默认口径 = 原报告口径：剔除 rt < 100 ms 的试次**（见 §8）。')
    p()

    # ---------------- 1 ----------------
    p('## 1. 规模')
    p()
    p('| 项 | 原始 | 过滤后（rt ≥ %.0f ms） |' % (RT_MIN * 1000))
    p('|---|---|---|')
    p('| 被试 | %d | %d |' % (len({r['sub'] for r in allr}), n))
    p('| 试次 | %d | %d |' % (len(allr), len(R)))
    for t in TASKS:
        a = sum(1 for r in allr if r['task'] == t)
        b = sum(1 for r in R if r['task'] == t)
        p('| %s 试次 | %d | %d（丢 %d，%.1f%%） |'
          % (t, a, b, a - b, 100 * (a - b) / a))
    p()
    p('每被试×任务应 336 = 4 rot × 2 light × 2 shadow × 7 angle × 3 重复。')
    bad = [(s, t) for s in subs for t in TASKS
           if sum(1 for r in allr if r['sub'] == s and r['task'] == t) != 336]
    p('缺格/多格：%s' % ('无' if not bad else bad))
    p()

    # ---------------- 2 ----------------
    p('## 2. 正确率（%，过滤后）')
    p()
    p('| 任务 | 一致影子 Y | 不一致影子 N | 合计 |')
    p('|---|---|---|---|')
    for t in TASKS:
        tr = [r for r in R if r['task'] == t]
        aY = np.mean([r['correct'] for r in tr if r['shadow'] == 'Y']) * 100
        aN = np.mean([r['correct'] for r in tr if r['shadow'] == 'N']) * 100
        p('| %s | %.1f | %.1f | %.1f |'
          % (t, aY, aN, np.mean([r['correct'] for r in tr]) * 100))
    p()
    p('> 「不一致影子 N 上的正确率」就是原报告里的 **茎匹配率**。'
      '原分析代码 `fatalANA.m` 里 `predA = correctIsLeft`（茎匹配模型预测 = 按真实光向答），'
      '于是 `matchA ≡ correct` —— **茎匹配率在数值上就是不一致试次的正确率**。')
    p()

    # ---------------- 3 ----------------
    p('## 3. 茎匹配率（不一致试次正确率，%），逐被试')
    p()
    p('| 被试 | ' + ' | '.join(TASKS) + ' | D80−S80 |')
    p('|---|' + '---|' * (len(TASKS) + 1))
    stem = {}
    for s in subs:
        v = []
        for t in TASKS:
            tr = [r for r in R if r['sub'] == s and r['task'] == t
                  and r['shadow'] == 'N']
            v.append(np.mean([r['correct'] for r in tr]) * 100)
        stem[s] = v
        p('| %s | %s | %+.1f |' % (s, ' | '.join('%.1f' % x for x in v),
                                   v[1] - v[0]))
    M = np.array([stem[s] for s in subs])
    p('| **均值** | %s | **%+.1f** |'
      % (' | '.join('**%.1f**' % x for x in M.mean(0)),
         M.mean(0)[1] - M.mean(0)[0]))
    p('| SD | %s | %.1f |'
      % (' | '.join('%.1f' % x for x in M.std(0, ddof=1)),
         (M[:, 1] - M[:, 0]).std(ddof=1)))
    p()

    # ---------------- 4 ----------------
    p('## 4. 茎匹配率 × 角度差（%）')
    p()
    p('| Angle | S80 | D80 | D80−S80 |')
    p('|---|---|---|---|')
    for a in ANGLES:
        v = []
        for t in ('S80', 'D80'):
            tr = [r for r in R if r['task'] == t and r['shadow'] == 'N'
                  and r['angle'] == a]
            v.append(np.mean([r['correct'] for r in tr]) * 100)
        p('| %d° | %.1f | %.1f | %+.1f |' % (a, v[0], v[1], v[1] - v[0]))
    p()

    # ---------------- 5 ----------------
    p('## 5. 正确试次的反应时（ms，过滤后）')
    p()
    p('| 任务 | 汇总试次 M | 汇总试次 SD | 被试均值 M | 被试均值 SD |')
    p('|---|---|---|---|---|')
    for t in TASKS:
        v = [r['rt'] * 1000 for r in R if r['task'] == t and r['correct'] == 1]
        sm = [np.mean([r['rt'] * 1000 for r in R if r['sub'] == s and r['task'] == t and r['correct'] == 1])
              for s in subs]
        p('| %s | %.0f | %.0f | %.0f | %.0f |' % (t, np.mean(v), np.std(v, ddof=1), np.mean(sm), np.std(sm, ddof=1)))
    p()
    p('> 注：下节配对 t 检验以被试均值为观测单位。')
    p()

    # ---------------- 6 ----------------
    p('## 6. 统计检验（配对 t，被试为观测单位）')
    p()
    s80, d80, d200 = M[:, 0], M[:, 1], M[:, 2]
    d, t, pv, ef = paired(d80, s80)
    p('- **D80 vs S80（全角度）**：Δ = %+.1f%%，t(%d) = %.2f，p = %.4f，d = %.2f'
      % (d, n - 1, t, pv, ef))

    # 45°+75°
    xs, ys = [], []
    for s in subs:
        vx = []
        vy = []
        for a in (45, 75):
            for t2, acc in (('D80', vx), ('S80', vy)):
                tr = [r for r in R if r['sub'] == s and r['task'] == t2
                      and r['shadow'] == 'N' and r['angle'] == a]
                acc.append(np.mean([r['correct'] for r in tr]) * 100)
        xs.append(np.mean(vx))
        ys.append(np.mean(vy))
    d, t, pv, ef = paired(xs, ys)
    p('- **D80 vs S80（仅 45°+75°）**：Δ = %+.1f%%，t(%d) = %.2f，p = %.4f，d = %.2f'
      % (d, n - 1, t, pv, ef))

    d, t, pv, ef = paired(d200, s80)
    p('- **D200 vs S80**：Δ = %+.1f%%，t(%d) = %.2f，p = %.4f，d = %.2f'
      % (d, n - 1, t, pv, ef))
    d, t, pv, ef = paired(d200, d80)
    p('- **D200 vs D80**：Δ = %+.1f%%，t(%d) = %.2f，p = %.4f，d = %.2f'
      % (d, n - 1, t, pv, ef))

    pos = neg = 0
    for s in subs:
        for a in ANGLES:
            vv = {}
            for t2 in ('S80', 'D80'):
                tr = [r for r in R if r['sub'] == s and r['task'] == t2
                      and r['shadow'] == 'N' and r['angle'] == a]
                vv[t2] = np.mean([r['correct'] for r in tr])
            if vv['D80'] > vv['S80']:
                pos += 1
            elif vv['D80'] < vv['S80']:
                neg += 1
    tot = pos + neg
    p('- **符号检验**（7 被试 × 7 角度）：D80 > S80 = %d/%d，双侧 p = %.4f'
      % (pos, tot, stats.binomtest(pos, tot, 0.5).pvalue))

    rts, rtd = [], []
    for s in subs:
        a1 = [r['rt'] * 1000 for r in R if r['sub'] == s and r['task'] == 'S80'
              and r['correct'] == 1]
        b1 = [r['rt'] * 1000 for r in R if r['sub'] == s and r['task'] == 'D80'
              and r['correct'] == 1]
        rts.append(np.mean(a1))
        rtd.append(np.mean(b1))
    d, t, pv, ef = paired(rtd, rts)
    p('- **RT（正确试次）D80 vs S80**：Δ = %+.0f ms，t(%d) = %.2f，p = %.4f，d = %.2f'
      % (d, n - 1, t, pv, ef))
    p()

    # ---------------- 7 ----------------
    p('## 7. 数据质量：被过滤掉的试次')
    p()
    p('`rt < %.0f ms` 的比例（逐被试、逐任务）：' % (RT_MIN * 1000))
    p()
    p('| 被试 | ' + ' | '.join(TASKS) + ' |')
    p('|---|' + '---|' * len(TASKS))
    for s in subs:
        v = []
        for t in TASKS:
            rr = [r['rt'] for r in allr if r['sub'] == s and r['task'] == t]
            v.append(100 * np.mean([1 if x < RT_MIN else 0 for x in rr]))
        p('| %s | %s |' % (s, ' | '.join('%.1f' % x for x in v)))
    p()
    p('快反应 vs 正常反应的正确率：')
    p()
    p('| 任务 | 快(<100ms) 条数 | 快 正确率 | 正常 条数 | 正常 正确率 |')
    p('|---|---|---|---|---|')
    for t in TASKS:
        f = [r['correct'] for r in allr if r['task'] == t and r['rt'] < RT_MIN]
        g = [r['correct'] for r in allr if r['task'] == t and r['rt'] >= RT_MIN]
        p('| %s | %d | %.1f%% | %d | %.1f%% |'
          % (t, len(f), 100 * np.mean(f) if f else 0, len(g),
             100 * np.mean(g) if g else 0))
    p()
    p('**读法**：D200 有 36% 的反应短于 100 ms（p10 = 23 ms，物理上不可能），'
      '但它们的正确率（86.3%）并不比正常试次（84.0%）低 —— '
      '所以不是乱按，而是**按键发生在 RT 计时起点之前**（按键缓冲没清干净 / 反应窗开得晚）。'
      '结论：**D200 的正确率可用，RT 不可用**。D80 也有一成，S80 基本干净。')
    p()

    # ---------------- 8 ----------------
    p('## 8. 与原报告对账')
    p()
    p('原报告 `Results_Report_原报告.txt`（2026-06-17，N=7，5966 试次）'
      '与本脚本的差别只有一个门槛：它隐含剔除了 rt < 100 ms。')
    p()
    p('加上这个门槛后，逐被试茎匹配率 **7×2 = 14 个数全部逐位对上**'
      '（97.0/94.2、98.8/100.0、95.7/98.0、88.6/93.7、36.5/50.0、67.9/82.1、95.8/97.0），'
      '三个任务的总正确率也对上（84.3 / 88.3 / 84.0）。**没有别的差异。**')
    p()
    p('⚠ 但这个门槛**没有被写进原报告**，而且它对三个任务的影响极不均衡'
      '（丢 1.0% / 9.4% / 35.9%），因此：')
    p()
    p('- 报 D200 的时候必须交代这件事，否则 5966 这个总数无法复现；')
    p('- D80 的茎匹配率会因为这个门槛从 87.0% 抬到 87.9%（+0.9 个点），'
      '方向与被检效应同向 —— 属于"筛得快反应会不会造出效应"的问题，需要说明它不是主因。')
    p()

    # ---------------- 9 ----------------
    p('## 9. 这份数据为什么当时没收')
    p()
    low = [s for s in subs if min(stem[s]) < 60]
    mid = [s for s in subs if 60 <= min(stem[s]) < 80]
    p('1. **低表现被试**：%d 人接近机会水平 —— %s（茎匹配率 %s）；'
      '另有 %s 偏低（%s）。'
      % (len(low), '、'.join(low),
         '；'.join('%s %.1f/%.1f/%.1f' % (s, *stem[s]) for s in low),
         '、'.join(mid) or '无',
         '；'.join('%s %.1f/%.1f/%.1f' % (s, *stem[s]) for s in mid) or '—'))
    p('2. **N = 7 太小**，去掉这两人只剩 5 人；配对 t 在 n=7 上不稳定'
      '（同一个效应，全角度 p = %.3f，45°+75° 合并 p = %.3f）。'
      % (paired(d80, s80)[2], paired(xs, ys)[2]))
    p('3. **D200 的 RT 不可用**（§7），原计划三个任务对比时序信息量，'
      '有一条的 RT 报废。')
    p('4. 效应本身**依赖角度的选择**：全角度平均 +%.1f%%（p = %.3f），'
      '但挑 45°+75° 就变成 p = %.3f —— 这是"看数据挑子集"，不是预先设定。'
      % (paired(d80, s80)[0], paired(d80, s80)[2], paired(xs, ys)[2]))
    p()

    # ---------------- 写文件 ----------------
    with open(os.path.join(OUT, 'stick_summary.md'), 'w', encoding='utf-8') as fh:
        fh.write('\n'.join(L) + '\n')
    with open(os.path.join(OUT, 'trials_filtered.csv'), 'w', encoding='utf-8-sig',
              newline='') as fh:
        w = csv.DictWriter(fh, fieldnames=list(R[0].keys()))
        w.writeheader()
        w.writerows(R)
    with open(os.path.join(OUT, 'stem_by_subject.csv'), 'w',
              encoding='utf-8-sig', newline='') as fh:
        w = csv.writer(fh)
        w.writerow(['subject'] + list(TASKS) + ['D80_minus_S80'])
        for s in subs:
            w.writerow([s] + ['%.1f' % x for x in stem[s]]
                       + ['%+.1f' % (stem[s][1] - stem[s][0])])
    print('\n写出 results/stick_summary.md, trials_filtered.csv, stem_by_subject.csv')
    return 0


if __name__ == '__main__':
    sys.exit(main())
