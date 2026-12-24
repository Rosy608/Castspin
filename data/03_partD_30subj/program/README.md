# Exp2 —— 实验二：运动外推 vs 影子线索

线索冲突（cue-conflict）设计。物体全程转动、中途变短、然后消失；
被试外推它消失那一刻的朝向。影子可被整体偏移 Δ，用 PSE–Δ 回归的斜率
测出**影子权重 w**，并追踪它随实验进程的变化。

版本：`Exp2-1104`　包名 `Exp2_1104.zip`　解压后文件夹名 `Exp2`

> **随机化方案（必读）**
> ① 每会话 `rng('shuffle')` 并记录 seed；② 起点帧使用**确定性配平**，
> 36 个格点 × 每格 36 次 = 每个格子遍历全部格点各一次，条件×朝向 χ² = 0（严格正交）。
> ③ **两个觉察任务也配平**：起点帧改成 20 格点（`1:18:360`），每档 20 次恰好遍历
> 全部格点一次 → Δ×朝向 χ² 从 164.8 / 172.2 降到 **0**，**试次一点没增加**（仍 80+80）。
> ④ 开跑前自检系统运行时长（PTB 在 Windows 连续运行 >~48 天后拒绝一切计时函数）。


---

## 一、怎么跑

```matlab
cd Exp2
run_exp2('001')          % 正式：15 练习 + 432 正式 + 80 静态觉察 + 80 动态觉察，约 43 分钟
```

就这一句。练习、正式、休息、保存、分析都会自动走完。

> ⚠ **实验机每批次开跑前请重启。** Psychtoolbox 在 Windows 连续运行超过约 48 天后会
> **拒绝执行任何计时函数**（`Maximum allowable uptime ... exceeded`），触发点在
> `shx_setup → ListenChar → Screen('Computer')`，会刷出几百行英文报错、**一条数据都采不到**。
> `Exp2-1104` 起程序在开跑前会自检并直接给出中文提示（`core/shx_preflight.m`，阈值 45 天），
> 但根治办法是每次被试前重启机器。

其它用法：

```matlab
run_exp2('000', 'practice', 15)   % 只做练习
run_exp2('T01', 'smoke', true)    % 冒烟（自动应答，不写正式数据）
run_exp2('001', 'detectOnly', true)       % ★ 只跑两个觉察任务，跳过主任务
run_exp2('001', 'detectOnly', true, 'tasks', 'dynamic')      % 只跑动态版觉察
run_exp2('001', 'detectOnly', true, 'detectPerLevel', 10)   % 每档只 10 次（共 40）
run_exp2('001', 'restSecs', 60)           % 休息改 1 分钟（默认 30 秒）
run_exp2('001', 'trialsPerBlock', 60)     % 改成 5×60 = 300 次（每格 25）
run_exp2('001', 'doPractice', false)      % 跳过练习
run_exp2('001', 'deltaPct', 6)            % 影子偏移改为扫角的 6%
run_exp2('001', 'morphFrac', 0.45)        % 短杆段拉长
```

## 二、单个试次

```
注视 0.5 s
  ↓
运动 500 ms：长杆匀速扫 100°
            条件 B/D/F 在 60% 处换成短杆（不中断运动）
            条件 C/D/E/F 全程画影子，且始终比物体偏 Δ
  ↓
物体与影子同时消失
  ↓
掩蔽 200 ms（后向掩蔽，与实验一一致）
  ↓
空屏至 1200 ms
  ↓
半透明长杆探针（初值 = 最后可见朝向 ±15° 随机）
  ↓
f 逆时针 / j 顺时针 旋转，空格确认
```

评估量 `adjErrDeg` = 判断值 − 最后可见帧朝向，**顺时针为正**。

## 三、条件（2 物体形状 × 3 影子情况，Δ 展开后共 12 个格子）

| # | 条件 | 物体 | 影子 | Δ | 每格试次 |
|---|---|---|---|---|---|
| A | `A_long_NoShd` | 长杆全程 | 无 | — | 35 |
| B | `B_short_NoShd` | 长→短 | 无 | — | 35 |
| C | `C_long_Shd0` | 长杆全程 | 有 | 0 | 35 |
| D | `D_short_Shd0` | 长→短 | 有 | 0 | 35 |
| E | `E_long_ShdD` | 长杆全程 | 有 | **−20 / −10 / +10 / +20°** | 每档 35 |
| F | `F_short_ShdD` | 长→短 | 有 | **−20 / −10 / +10 / +20°** | 每档 35 |

**核心检验：w_短 > w_长**（每个形状各自用 Δ=0 / −20 / −10 / +10 / +20 共五点回归）

> **为何拉到 ±20°**：回归斜率的标准误 `SE = SD / sqrt(Σ n·Δ²)`，把 Δ 展宽是**免费的灵敏度**。
> 按试跑被试 01 的 SD ≈ 14° 估算，Δ 由 ±10 扩到 ±20 可把斜率 SE 压低约 40%，
> 单被试检出 w = 0.3 的功效从 53% 升到 94%（同等试次数下）。同时能直接检验
> 「偏得太大反而被识破后忽略」这种非单调关系。

## 四、流程安排

| 阶段 | 内容 |
|---|---|
| 指导语 | `stimuli/Pic/ins_partD.jpg`（图片，不依赖字体） |
| 练习 | **15 次，只出长杆条件**（A + C，不含变短、不含 Δ 偏移） |
| 练习结果 | 屏幕显示平均偏移、标准差；命令行同样打印；单独存 `partD_practice_*.mat` |
| 正式 | **432 次 = 6 block × 72**（每 block 内 12 格子全混、顺序随机；每格 6 次） |
| 休息 | **每 block 后 30 秒**，共 5 次。倒计时期间按键无效，时间到后才等按键继续 |
| 失配觉察·静态 | **80 次 = 4 档 Δ（0/5/10/20°）× 20**。物体+影子静止 500 ms，回答**是 / 否**：`f` = 是，`j` = 否 |
| 失配觉察·动态 | **80 次**，Δ 档位同上。物体+影子沿主任务轨迹**转动 500 ms** → 消失 → 掩蔽 → 回答**是 / 否** |
| 结束 | 屏幕显示"全部结束"，按任意键退出 |
| 分析 | 自动依次跑 `anx_partD`、`anx_partD_timecourse`、`anx_partD_detect`、`anx_partD_detect_dyn`、`anx_partD_detect_compare` |

预计 **约 43 分钟**（练习 1 + 正式 33 + 静态觉察 4 + 动态觉察 4 + 休息 2.5）。

> **朝向配平不变式**（改配置时必须守住，否则 `experiment_config` 直接报错）：
> `nBlocks × (trialsPerBlock / 格子数) == numel(startFrameList)`
> 当前 6 × (72/12) = 36 = `numel(1:10:360)` ✓
> 破坏它 `experiment_config` 会直接报错；运行中用 `shx_test_balance` 可随时验证。

> **不按条件分 block** —— 否则被试会学会"这个 block 影子总偏 10°"再主动纠正。

> **察觉任务为何放在最后** —— 先问影子是否匹配，会让被试带着"影子可能是偏的"这个念头
> 进入主任务，人为压低 w。它的用处是把「影子没用」和「看出不对所以主动忽略」分开。

> **每档 20 次够不够** —— 这个任务是**粗判断**：Δ=10°、20° 上被试是否多数回答「否」。
> n=20 时比例的 95% CI 半宽约 ±20 pp、d′ 的 SE 约 0.48；真实 d′ 只有 1.0 时个体检出功效
> 约 68%（每档 40 次可到 91%）。但「d′<1 / 1–2 / >2」的三档判读在任何试次数下都会跨档，
> 所以并未损失一个原本可靠的个体分类。团体层面不受影响：20 人 × 20 次 = 每档 400 试次，
> SE(d′) 仅 0.11。要更稳的个体判读，把 `detect.nPerLevel` 改回 40（多花约 4 分钟）。

### 单独跑觉察任务（补做用）

两个独立入口，不用记参数：

```matlab
run_detect_only('001')                        % 静态 + 动态都跑（约 8 分钟）
run_detect_only('001', 'tasks', 'static')     % 只跑静态
run_detect_dyn_only('001')                    % ★ 只跑动态（老被试补测用，约 4 分钟）
run_detect_dyn_only('T01', 'smoke', true)     % 自动自检，8 次
```

典型用途：
- **某人漏做了觉察部分 → 叫回来补做**（`run_detect_only`，两个都补）
- **之前只做过静态版 → 补动态版**（`run_detect_dyn_only`），之后就能做静态/动态对比

等价写法（这两个入口都只是薄封装）：

```matlab
run_exp2('001', 'detectOnly', true)
run_exp2('001', 'detectOnly', true, 'tasks', 'dynamic')
```

> **不会覆盖旧数据**：数据存成 `data/partD_detect[_dyn]/partD_detect[_dyn]_<被试>.mat`；
> 若已有同名文件（重跑或再次补做），`shx_save` 会自动改存成带时间戳的名字，
> 并在屏幕上打印新文件名。分析脚本用 `shx_finddata` 自动取最新那份。

### 为什么要两个觉察任务

静态版 = 聚焦注意 + 静止画面 + 明确提问，仍然比主任务容易（主任务是分心 + 影子只出现
500 ms 且随后被掩蔽）。

**两者的总呈现时长都是 500 ms**（都取 `cfg.partD.motionMs`），所以静态与动态之间只差
「有没有运动」一项，不会掺进曝光时长的差别。

所以：

| 推理 | 是否成立 |
|---|---|
| 静态都过不了阈限 → 主任务里更不可能察觉 | ✅ 静态是更容易的检验 |
| 静态能察觉 → 主任务里也察觉了 | ❌ 不能外推到动态 |

动态版把刺激对齐到主任务（只差「有没有运动」），才能补上后半句。
两者 Δ 档位、试次数、按键、问句语义完全一致，构成 **2（静态/动态）× 4（Δ）** 被试内设计。

> 动态版固定用**长杆、不变短**：影子只有一套素材且按长杆渲染，短杆条件下物体与影子的
> 形状本来就不匹配（与 Δ 无关），若动态版也用短杆则「对得上」这个正确答案不成立。

## 五、输出

```
data/partD/partD_<被试>.mat              试次数据 R + meta
data/partD/partD_practice_<被试>.mat      练习数据
data/partD/partD_weights_<被试>.csv       逐条件 PSE / w / CI
data/partD_timecourse/*.csv               滑窗与分 block 的 w
figures/partD_weights_<被试>.png
figures/partD_timecourse_<被试>.png
```

`R` 每行一个试次，关键字段：

| 字段 | 含义 |
|---|---|
| `cond` `morph` `hasShd` `deltaDeg` `light` | 条件 |
| `adjStartFrame` | 探针**随机化后**的起点（用于核验随机化是否生效） |
| `adjTrueFrame` | 真值帧 |
| `adjErrDeg` `adjFinalCw` | 判断误差（顺时针为正）/ 连续角度 |
| `shdOffDeg` | 影子实际偏移（应等于 `deltaDeg`，逐试次自检） |
| `maskMs` | 掩蔽时长 |

## 六、分析

```matlab
cfg = experiment_config();
anx_partD(cfg, '001')                        % 权重 w + PSE
anx_partD_timecourse(cfg, '001')             % 权重随时间的变化
anx_partD_timecourse(cfg, '001', 'winTrials', 40, 'thresh', 0.4)
```

`anx_partD_timecourse` 回答两个问题：

1. **被试在第几次试次开始明显加大影子权重？**
   - 每试次"跟随比例" = `adjErrDeg / deltaDeg`（0 = 不理影子，1 = 完全跟着走）
   - 累计均值的首次持续越阈位置
   - 滑动窗口的 w 与 bootstrap CI
2. **物体信息充足（长杆）时是否也照样往影子靠？**
   - 单独看长杆的 w 轨迹；若从低位爬升到阈值以上，即为证据

## 七、参数（`experiment_config.m` 的 `cfg.partD`）

| 字段 | 默认 | 含义 |
|---|---|---|
| `sweepDeg` | 100 | 整段运动扫过的角度 |
| `motionMs` | 500 | 运动时长（= 200 °/s） |
| `morphFrac` | 0.60 | 前 60% 长杆，之后换短杆 |
| `delayMs` | 1200 | 消失到探针的总延迟（含掩蔽） |
| `deltaPct` | 10 | 偏移单位 = 扫角 × 10% = 10°；再乘 `deltaLevels` |
| `deltaLevels` | [−2 −1 1 2] | 展开为 −20 / −10 / +10 / +20° |
| `detect.nPerLevel` | 20 | 静态觉察每档试次（4 档 × 20 = 80） |
| `detect.viewMs` | 500 | 静态画面呈现时长（= `motionMs`，两者统一） |
| `detectDyn.nPerLevel` | 20 | 动态觉察每档试次（同上） |
| `detectDyn.blankMs` | 0 | 动态版掩蔽后到提问的空屏；0 = 立刻提问 |
| `nBlocks` | 5 | 区组数 |
| `trialsPerBlock` | 84 | 每区组试次（12 格 × 7） |
| `restSecs` | 30 | 每次休息秒数 |
| `doPractice` / `practiceTotal` | true / 15 | 正式前自动练习 |
| `adjStartSpanDeg` | 30 | 探针初值在真值 ±15° 内随机（**勿设 0**，否则锚定） |
| `probeFade` | 0.30 | 探针透明度 |
| `adjRateDegPerSec` | 30 | 按住时基准转速（60Hz 下 0.5°/刷新） |
| `adjMaxSec` | 25 | 单次调整时限 |
| `cfg.stim.maskDur` | 0.20 | 掩蔽时长（秒） |

## 八、素材

```
stimuli/
├── object/          360 帧  长杆（完整物体）
├── object_nocap/    360 帧  短杆（只留茎+转角，影子仍是完整形）
├── shadow/LL|RL/    各 360 帧
└── Pic/
    ├── mask.png     掩蔽
    └── ins_partD.jpg 指导语
```

- 360 帧覆盖整圈，1 帧 = 1 度；`object` 与 `object_nocap` 逐帧同角度、同相位
- 帧号即角度基准，改动会引起物体与影子错位（详见 `DESIGN_partD.md`）
- 短杆素材来源见 `stimuli/object_nocap/README_shortcap.txt`

## 九、目录

```
Exp2/
├── run_exp2.m                主入口（完整实验）
├── run_detect_only.m         单独跑两个觉察任务（补做，约 8 分钟）
├── run_detect_dyn_only.m     只跑动态版觉察（老被试补测，约 4 分钟）
├── experiment_config.m       全部参数
├── DESIGN_partD.md           设计文档
├── core/                     通用 PTB 工具
│   ├── shx_finddata.m        找数据文件（同名多份时取最新）
│   └── ...                   其余工具
├── partD/
│   ├── partD_run.m           试次表 + 单试次流程 + 落盘
│   ├── partD_adjust.m        判断阶段（连续角度累积，防 1° 量化卡死）
│   ├── partD_detect.m        失配觉察·静态（可单独运行）
│   ├── partD_detect_dyn.m    失配觉察·动态（随主任务轨迹转动）
│   ├── partD_rest.m          休息（倒计时期间按键无效）
│   └── partD_loadshort.m     短杆层预载
├── analysis/
│   ├── anx_partD.m           PSE + 影子权重 w
│   ├── anx_partD_timecourse.m 权重随进程变化
│   ├── anx_partD_detect.m    觉察逐档比例 / d′ / 阈限（静态/动态共用）
│   ├── anx_partD_detect_dyn.m   动态版包装
│   └── anx_partD_detect_compare.m 静态 vs 动态 2x4 对比
├── stimuli/
├── tools/
│   ├── shx_check.m           checkcode 全包检查
│   └── make_ins_partD.py     重新生成指导语图片
├── data/  figures/           运行时生成
├── pilot_data/               预实验（被试 01）的数据与分析产物，见其中 README.txt
└── start_matlab.bat
```

## 十、已知环境问题

1. **刷新率**：程序按 `ifi` 自适应。60 Hz 与 165 Hz 都能跑；与 165 Hz 差超过 5 Hz 时 `shx_setup` 会警告。
2. **PTB 文字渲染**：某些机器会打印 `Failed to load external drawtext plugin`，实测会回退到内置渲染器，中文正常显示。指导语仍走图片优先，不依赖此路径。
3. **`MATLAB -batch`**：多实例并存时可能在**退出阶段**崩溃，不影响运行结果。
