function cfg = experiment_config()
%EXPERIMENT_CONFIG 三个部分共用的全部参数。
%
%   ★ 所有可调参数都集中在这里，程序正文里不出现硬编码数字。
%   ★ 路径全部【相对本文件位置】推导 —— 整个 Exp2 文件夹（改名/搬移都不影响）可以整体拷贝/
%     打包/换机器，不需要改任何绝对路径。
%
%   改参数请只改这个文件。

    %% ---------- 包根目录（相对地址，勿改成绝对路径） ----------
    cfg.rootDir  = fileparts(mfilename('fullpath'));      % ...\Exp2      
    cfg.coreDir  = fullfile(cfg.rootDir, 'core');
    cfg.partADir  = fullfile(cfg.rootDir, 'partA');
    cfg.partBDir  = fullfile(cfg.rootDir, 'partB');
    cfg.partCDir  = fullfile(cfg.rootDir, 'partC');
    cfg.partDDir  = fullfile(cfg.rootDir, 'partD');
    cfg.anaDir   = fullfile(cfg.rootDir, 'analysis');
    cfg.toolDir  = fullfile(cfg.rootDir, 'tools');
    cfg.stimDir  = fullfile(cfg.rootDir, 'stimuli');
    cfg.dataDir  = fullfile(cfg.rootDir, 'data');
    cfg.figDir   = fullfile(cfg.rootDir, 'figures');
    cfg.paramDir = fullfile(cfg.dataDir, 'subject_params');

    % ★ 物体层版本开关（只影响物体，影子层不变）：
    %   'full'  = 完整长帽物体（原版，影子与物体同形）
    %   'nocap' = 去帽版本：物体只留"茎 + 转角"，影子仍是完整长形
    %            -> 物体与影子形状不再一致，影子上的"帽"是物体没有的信息
    cfg.lib.objVariant = 'full';
    if strcmpi(cfg.lib.objVariant, 'nocap')
        cfg.objDir = fullfile(cfg.stimDir, 'object_nocap');
    else
        cfg.objDir = fullfile(cfg.stimDir, 'object');
    end
    cfg.shdDir   = fullfile(cfg.stimDir, 'shadow');       % \LL  \RL
    cfg.picDir   = fullfile(cfg.stimDir, 'Pic');
    cfg.maskFile = fullfile(cfg.picDir, 'mask.png');

    %% ---------- 版本 ----------
    cfg.version      = 'Exp2-1104';
    cfg.configVersion = 'cfg-1f';   % 1f: 起点帧确定性配平 + RNG 播种（修 1026 批的朝向-条件混淆）

    %% ---------- 屏幕与显示 ----------
    cfg.screen.bgGray      = [194 192 194];   % 0-255
    cfg.screen.skipSync    = 1;               % ★ 刻意跳过，见 README
    cfg.screen.textSize    = 24;
    cfg.screen.textFont    = 'Arial';
    cfg.screen.debugWindow = 0;               % 1 = 开小窗口（调试用）
    cfg.screen.debugRect   = [0 0 800 600];

    %% ---------- 素材与角度系统 ----------
    % 素材库：360 帧覆盖整圈 -> 1 度/帧。帧号 f (1..360) 对应库角度 f-1。
    cfg.lib.nFrames   = 360;
    cfg.lib.nPx       = 540;

    % ★★ 库角度随帧号增加的方向。必须先跑 dry-run 目视确认！
    %    +1 = 帧号增加对应【逆时针】；-1 = 帧号增加对应【顺时针】。
    %    只影响"顺时针/逆时针"这个标签与物理方向的对应，改这一个数即可翻转。
    cfg.lib.degPerFrameSign = 1;

    % ★ 全程统一使用【顺时针为正】的角度约定（度）。
    %    库角度 libDeg(f) = (f-1) * degPerFrameSign，逆时针为正。
    %    顺时针角度 cwDeg = -libDeg。渲染时再转回帧号。
    cfg.ang.cwPositive = true;

    %% ==================================================================
    %% !! 以下到「D 部分」之前的这些段落（映射规则 / partC / 探针 / partA /
    %%    partB / 试次数 / 拟合）大多是 A·B·C 旧部分用的参数。
    %%    A/B/C 已废弃并归档到包外 _legacy_ABC_20261020/。
    %%    这里保留原值只是为了不破坏 core/ 里那些通用函数（shx_adjust 等仍读
    %%    cfg.partA.*）。当前实验二 = D 部分，只读 cfg.partD.* 与上面那些通用段。
    %% ==================================================================
    %% ---------- 物体—影子映射规则（可修改，勿假定几何） ----------
    %   影子帧 = 物体帧 + shadowOffsetDeg（按库角度方向换算成帧）
    %   'identity'  : 影子与物体同角（offset 必须为 0）
    %   'offset'    : 影子相对物体固定角度偏移
    %   'custom'    : 由自定义函数句柄 mapFcn 决定（见下）
    cfg.map.mode            = 'offset';
    cfg.map.shadowOffsetDeg = 0;      % 影子相对物体的角度偏移（库角度方向）
    cfg.map.mapFcn          = [];     % mode='custom' 时使用：@(objF, cfg) -> shdF

    %% ---------- 光源方向 ----------
    cfg.light.dirs         = {'LL', 'RL'};   % 两个方向
    cfg.light.randomize    = true;           % 逐试次随机
    cfg.light.showCue      = false;          % 是否显示光源方向提示（当前无素材）
    cfg.light.enabledPartA  = true;           % A 部分是否作为因素（否则固定 'LL'）
    cfg.light.fixedDir     = 'LL';           % 不启用时的固定方向

    %% ---------- 刺激几何与呈现 ----------
    cfg.stim.objPx      = 400;    % 刺激区边长（px）
    cfg.stim.fixDur     = 0.5;    % 注视点时长（s）
    cfg.stim.itiDur     = 0.5;    % 试次间隔（s）
    cfg.stim.maskDur    = 0.20;   % 掩蔽时长（s），0 = 不掩蔽
    cfg.stim.maskFrac   = 1.0;    % 掩蔽绘制尺寸 = 刺激区边长 x 此系数
    cfg.stim.showFix    = true;

    %% ---------- 运动参数 ----------
    % ★ A 部分【不再旋转】：刺激静态呈现，然后被试调整目标层。
    cfg.motion.partA.addMotion      = false;   % false = 静态呈现（不转）
    cfg.motion.partA.staticDurMs    = 800;     % 静态呈现多久后进入调整环节
    cfg.motion.partA.speedDegPerSec = 247;     % 仅 addMotion = true 时生效
    cfg.motion.partA.extentDeg      = 120;     % 仅 addMotion = true 时生效
    cfg.motion.partA.holdMs         = 0;
    cfg.motion.partA.startFrameRand = true;    % 物体/影子的朝向随机

    cfg.motion.partB.addMotion      = false;   % B 部分与 A 部分同一套判断规则 -> 同样静态
    cfg.motion.partB.staticDurMs    = 800;

    %% ---------- ★ C 部分：影子作为运动证据的采纳（第二部分 · 主实验）----------
    %   物体以固定角速度转动，转到 objDurMs 时【被截断消失】（未到终点）。
    %   影子：可能同时消失，也可能继续转动 —— 继续转就是在传递"物体还在动"。
    %   被试要报的是【物体最终会停在哪】。
    cfg.motion.partC.objDurMs       = 500;     % 物体可见时长，之后被截断
    cfg.motion.partC.objExtentDeg   = 100;     % 500 ms 内转 100° = 200°/s
    cfg.motion.partC.probeDelayMs   = 1200;    % ★ 物体消失 -> 探针，所有条件恒定
    cfg.motion.partC.keepShadowSpeed= true;    % 影子延续期保持同一角速度

    % ★ 条件表（名字 / 影子延续时长 / 静态偏移 / 延续期影子是否移动）
    %   S0      : 影子与物体同时消失             -> 纯外推基线
    %   S1      : 影子继续 100 ms 后消失          -> 少量运动证据（额外位移 20° @200°/s）
    %   S3      : 影子继续 300 ms 后消失          -> 更多运动证据（额外位移 60°）
    %   S3in    : 延续 300 ms + 偏移【在阈限内】  -> 控制：只要有偏移就会降低采纳吗
    %   S3off   : 延续 300 ms + 偏移【超出阈限】  -> 证据还在，但对应关系已被破坏
    %   Sstatic : 延续 300 ms 但影子【原地不动】  -> 控制：单纯"还看得见 300 ms"有没有用
    cfg.partC.condTable = struct( ...
        'name',         {'S0',   'S1',   'S3',   'S3in',  'S3off', 'Sstatic'}, ...
        'extraMs',      {0,      100,    300,    300,     300,     300}, ...
        'offsetMode',   {'none', 'none', 'none', 'within', 'beyond', 'none'}, ...
        'shadowMotion', {'move', 'move', 'move', 'move',  'move',  'static'});

    cfg.partC.maskDur      = 0.20;    % ★ 掩蔽贴在【最后可见运动结束处】
    % ★★ S3off / S3in 的静态偏移（顺时针为正，围绕被试自己的中心 PSE）
    %    超出阈限（S3off）= PSE ± ( offGainOuter × 该方向 thr + offMarginDeg )
    %    阈限以内（S3in） = PSE ± ( offGainInner × 该方向 thr )
    %   ⚠ 必须【方向匹配】：往顺时针偏就用 thr_cw，往逆时针偏就用 thr_ccw。
    %     偏了 4° 却拿 13° 的边界去论证"超出"，是错的。
    cfg.partC.offSide      = 'cw';    % 'cw' 用 thr_cw（正方向）；'ccw' 用 thr_ccw（负方向）
    cfg.partC.offGainOuter = 1.5;     % S3off：边界之外的倍数
    cfg.partC.offMarginDeg = 4;       % S3off：额外固定 margin（度），保证真的超出
    cfg.partC.offGainInner = 0.5;     % S3in：落在边界以内
    cfg.partC.offFallbackDeg = 10;    % 拿不到第一部分个体参数时的退化阈限
    cfg.partC.offMaxDeg    = 60;      % 静态偏移的绝对值上限（安全阀）
    cfg.partC.respMax      = 3.0;     % 反应时限（s），0 = 不限时
    cfg.partC.minRt        = 0.25;    % 反应时低于此值标记疑似抢答

    % ★ S3off 操纵检查：主试次跑完后，把 S3off 的配置【静态】呈现，
    %   让被试判断"合理 / 不合理"，用来证明该偏移确实超出了他自己的容忍范围。
    cfg.partC.doCheck      = true;
    cfg.partC.nCheck       = 12;      % 检查试次数（S3off 配置 vs 无偏移配置各一半）

    %% ---------- 探针 ----------
    cfg.probe.qLevels   = [-30 -20 -10 -5 0 5 10 20 30];  % A 部分 2afc 备选模式的探针
    % ★ C 部分的探针 = 一根杆的位置，被试做【是/否】判断（"杆最终是不是停在这里"）
    %   单位：沿物体运动方向、相对"物体消失位置"的额外转角（度）
    %   负值表示探针在消失位置的反方向 —— 用来采到钟形曲线的另一侧，峰值才可辨
    cfg.probe.partC.qLevels = [-20 0 20 40 60 80];
    cfg.probe.durSec    = 5.0;      % 探针最长可看时间（反应期间保持）
    cfg.probe.respMax   = 3.0;      % 反应时限（s），0 = 不限时
    cfg.probe.showProbeAsBar = true; % true = 探针画成一根指示杆；false = 画成完整物体

    %% ---------- ★ A 部分的方法：无极调整 ----------
    %   'adjust' : 把目标层（影子或物体）交给被试自己【连续旋转】到位，空格确认。
    %              直接给出被试的估计值，不需要心理测量曲线拟合。
    %   '2afc'   : 原来的探针二选一（保留作为可选对照）。
    cfg.partA.method      = 'adjust';
    cfg.partA.adjRateDegPerSec = 90;   % 按住调整键时的基准连续旋转速度（度/秒）
    cfg.partA.adjAccelPerSec   = 60;   % 按住每多 1 秒，速度再快这么多（度/秒/秒）
    cfg.partA.adjRateMax       = 240;  % 连续旋转的速度上限（度/秒）
    cfg.partA.adjStartRandom   = true; % 可调层的起始角随机（防止被试只记住上次位置）
    % ★ 可调层起始角相对参考层的分布范围（度）。
    %   180 = 落在参考角 ±90° 之内；360 = 整圈完全随机；0 = 就从参考角开始。
    cfg.partA.adjStartSpanDeg  = 180;
    cfg.partA.adjMaxSec        = 30;   % 调整环节的最长时限（s），0 = 不限
    cfg.partA.adjSide          = 'target';  % 'target' = 换掉任务要求推断的那一层
    cfg.partA.refStaysVisible  = true; % 调整时参考层保持在终点位置可见

    %% ---------- ★ B 部分：物—影错位的容忍阈限 ----------
    %   设计逻辑：A 部分测「先验的中心」（PSE，最该在哪）；B 部分测「先验的宽度」
    %   （错位到多大被试才开始觉得不合理）；C 部分用这个宽度去标定影子延续量。
    %
    %   方法：逐试次呈现【物体 + 影子】，两者相对角错位 Δ = deltaDeg（顺时针为正），
    %         被试判断这一对「合理 / 不合理」-> 阶梯法求出两个方向的边界。
    cfg.partB.method     = 'threshold';   % 固定：合理/不合理 + 阶梯法
    cfg.partB.durMs      = 500;           % 刺激呈现时长（ms）
    cfg.partB.respMax    = 6.0;           % 反应时限（s），0 = 不限时
    cfg.partB.maxTrials  = 300;           % 单被试总试次上限（安全阀；正常约 76）
    cfg.partB.saveEvery  = 20;            % 每多少试次落一次盘（防中断丢数据）
    cfg.partB.minRt      = 0.25;          % ★ 反应时低于此值标记为"疑似抢答"（只标记，不剔除）

    % 阶梯参数（1-down / 1-up：收敛到 P(答"不合理") = 50% 的点，即容忍边界）
    cfg.partB.thr.dirs        = [1 -1];   % +1 = 影子相对物体顺时针偏；-1 = 逆时针偏
    cfg.partB.thr.startDeg    = 10;       % 阶梯起点（绝对值，度）
    cfg.partB.thr.stepDeg     = [8 4 2 1 0.5]; % 逐级缩小的步长（度）
    cfg.partB.thr.nStepPerSize= 4;        % 每档步长走几次后换下一档
    cfg.partB.thr.nRevStop    = 20;       % ★ 反转多少次后停止（模拟：12→约45试次，16→60，20→约76，28→约107）
    cfg.partB.thr.nRevAvg     = 12;       % ★ 取最后几次反转的均值作为阈限（边界误差约 ±0.9°）
    cfg.partB.thr.maxDeg      = 120;      % 单次错位上限（度，安全阀）

    %% ---------- 反应键（★ 三个部分必须一致，不随实验悄悄改变） ----------
    cfg.resp.cwKeyName   = 'j';     % 顺时针
    cfg.resp.ccwKeyName  = 'f';     % 逆时针
    cfg.resp.balanceParity = true;  % true = 按被试编号奇偶翻转两键
    cfg.resp.allowQuit   = 'ESCAPE';

    % ---- A 部分的【调整键】（与二选一反应键分开声明，避免混淆）----
    cfg.resp.adjCCWKeyName = 'f';    % 把目标层往逆时针转
    cfg.resp.adjCWKeyName  = 'j';    % 把目标层往顺时针转
    cfg.resp.confirmKeyName = 'space';  % 确认"就是这个位置"

    % ---- B 部分的【合理性判断键】（不随被试奇偶翻转：合理/不合理不是左右方位）----
    cfg.resp.thrPlausibleKeyName   = 'f';   % 合理
    cfg.resp.thrImplausibleKeyName = 'j';   % 不合理

    % ---- C 部分的【是 / 否 判断键】（按被试编号奇偶平衡）----
    cfg.resp.yesKeyName   = 'f';   % 是（就是杆最终停的位置）
    cfg.resp.noKeyName    = 'j';   % 否
    cfg.resp.balanceYesNo = true;  % 一半被试 F=是、另一半 F=否，抵消反应偏向

    %% ---------- 试次数（★ 默认值仅用于调试，不代表达到统计功效） ----------
    cfg.n.repsPerLevel   = 6;      % 每个（条件 x 探针水平）的重复次数
    cfg.n.nBlocks        = 4;      % 区组数
    cfg.n.nPractice      = 16;     % 练习试次数
    cfg.n.practiceFeedback = true; % 练习是否给正确性反馈
    cfg.n.restSecs       = 30;     % 区组间休息（s）
    cfg.n.enableRest     = true;

    cfg.n.partA.tasks     = {'A', 'B'};     % A = 只呈现物体推断影子；B = 只呈现影子推断物体
    % ⚠ 下面三行是【旧设计】的遗留字段（阈限任务之前那版），当前不使用，保留只为不破坏旧脚本。
    cfg.n.partB.tasks     = {'A', 'B'};
    cfg.n.partB.relLevels = [-20 -12 -5 0 5 12 20];
    cfg.n.partB.baseExtents = [60 90 120];
    cfg.n.partB.qLevels   = [-30 -20 -10 -5 0 5 10 20 30];
    cfg.n.partC.conds     = {'S0', 'S1', 'S3', 'S3in', 'S3off', 'Sstatic'};  % 条件名见 cfg.partC.condTable
    cfg.n.partC.reps      = 2;     % C 部分每格重复次数
    cfg.n.partC.nBlocks   = 2;     % C 部分区组数（→ 6×6×2×2×2 = 288 试次 ≈ 21 分钟，另加 12 试次检查）

    %% ---------- 模式开关 ----------
    % ★ 控制台详细输出开关。
    %   false = 只打印最少进度（区组编号、试次数），【不打印实验设计、方法、PSE 数字】
    %           —— 被试就坐在屏幕前，会看到 MATLAB 命令窗口。
    %   true  = 打印完整设计与参数，用于调试。
    %   run_exp2 在 test / dryRun / simulate 时会自动置 true。
    cfg.mode.verboseConsole = false;
    cfg.mode.dryRun      = false;  % 只跑 2 个试次 + 自检，不写正式数据
    cfg.mode.testMode    = false;  % 快速模式：练习 4、每格 1 次、1 区组
    cfg.mode.simulate    = false;  % ★ 生成模拟数据（文件会被标记 sim_，绝不混入真实数据）
    cfg.mode.fitAfter    = true;   % 跑完自动做拟合
    cfg.mode.useIndividualCalib = false;  % C 部分是否启用个体校准参考角
    cfg.mode.saveCSV     = true;
    cfg.mode.saveMAT     = true;
    cfg.mode.resumeAsk   = true;   % 发现已存在数据时询问：继续 / 重跑

    % ★ 自动应答：仅供【无人值守冒烟测试】用，正式实验必须保持 false
    cfg.mode.autoRespond   = false;
    cfg.mode.autoRespondMs = 120;  % 每次"按键"的模拟延迟（ms）

    %% ---------- 拟合 ----------
    cfg.fit.nBoot       = 1000;    % bootstrap 次数
    cfg.fit.minTrials   = 8;       % 每个水平少于这个数就不拟合
    cfg.fit.ropeJND     = 0;       % 保留

    %% ---------- 关键参数范围检查 ----------
    chk = true;
    if cfg.lib.nFrames < 36, fprintf('[配置警告] 库帧数过少: %d\n', cfg.lib.nFrames); chk = false; end
    if any(strcmp(cfg.map.mode, 'identity')) && cfg.map.shadowOffsetDeg ~= 0
        fprintf('[配置警告] mode=identity 时 shadowOffsetDeg 会被忽略\n');
    end
    if cfg.motion.partC.objDurMs <= 0
        error('ShadowExp:BadCfg', 'objDurMs 必须 > 0');
    end
    % C 部分：条件表自检 —— 影子延续必须早于探针（否则探针出现时影子还在动）
    for i = 1:numel(cfg.partC.condTable)
        ex = cfg.partC.condTable(i).extraMs;
        if ex < 0
            error('ShadowExp:BadCfg', '条件 %s 的 extraMs 不能为负', cfg.partC.condTable(i).name);
        end
        if ex > cfg.motion.partC.probeDelayMs
            fprintf(['[配置警告] 条件 %s 的影子延续 (%d ms) 超过 probeDelayMs (%d ms)，' ...
                     '探针会在影子还在动的时候出现。\n'], ...
                     cfg.partC.condTable(i).name, ex, cfg.motion.partC.probeDelayMs);
        end
    end
    % 掩蔽 + 影子延续 必须塞得进 probeDelayMs 里
    if max([cfg.partC.condTable.extraMs]) + cfg.partC.maskDur*1000 > cfg.motion.partC.probeDelayMs
        fprintf(['[配置警告] 最长延续 (%d ms) + 掩蔽 (%.0f ms) 超过 probeDelayMs (%d ms)，' ...
                 '掩蔽会被压缩。\n'], max([cfg.partC.condTable.extraMs]), ...
                 cfg.partC.maskDur*1000, cfg.motion.partC.probeDelayMs);
    end
    % C 部分：是/否 判断的采样范围必须覆盖主观终点的两侧，否则峰值贴边界、E 无法估计
    if numel(cfg.probe.partC.qLevels) < 4
        fprintf('[配置警告] C 部分 qLevels 少于 4 档，钟形曲线无法定峰。\n');
    end
    if ~any(cfg.probe.partC.qLevels < 0)
        fprintf(['[配置警告] C 部分 qLevels 全为非负：钟形曲线的左侧采不到，' ...
                 '峰值可能贴边界。建议包含至少一个负值档。\n']);
    end
    if ~chk, fprintf('[配置] 有警告，请检查。\n'); end

    %% ==================================================================
    %% ---------- D 部分：【新实验】运动外推 vs 影子线索 的线索整合 ----------
    %% ==================================================================
    %% 设计：物体【全程一直转】，长杆转 morphFrac 后变短杆但运动不中断，
    %%       转满 sweepDeg 后物体与影子同时消失，空屏 delayMs 后判断消失时的朝向。
    %%       影子（若有）全程跟着转，并可被整体偏移 Δ，
    %%       用 PSE-Δ 回归的斜率测影子权重 w。
    %%
    %%   2 物体形状 × 3 影子情况 = 6 条件：
    %%     A 长杆·无影   B 短杆·无影                       -> 信息量基线
    %%     C 长杆·无偏   D 短杆·无偏                       -> 影子存在但不冲突
    %%     E 长杆·有偏   F 短杆·有偏（Δ=±10°）             -> 回归得权重
    %%   核心检验： w_短 > w_长
    cfg.partD = struct();

    % ---- 素材 ----
    % 短杆层：现有 stimuli/object_nocap（360 帧，与 object 逐帧同角度、同相位）
    cfg.partD.objShortDir = fullfile(cfg.stimDir, 'object_nocap');

    % ---- 运动 ----
    % ★ 物体全程【一直在转】，没有"停下冻结"这一步。
    %   长杆转 morphFrac 的比例后变成短杆（条件 B/D），但运动不中断、继续转；
    %   转满 sweepDeg 后物体与影子【同时消失】，被试外推消失那一刻的朝向。
    cfg.partD.sweepDeg  = 100;      % 整段运动扫过的角度
    cfg.partD.motionMs  = 500;      % 整段运动时长  -> 200 deg/s
    cfg.partD.morphFrac = 0.60;     % 运动的前 60% 用长杆，之后换成短杆（不停止）
    cfg.partD.delayMs   = 1200;     % 消失后到探针出现的空屏延迟

    % ---- 影子偏移 Δ（核心自变量）----
    %   ★ 这里【不要】包含 0！Δ=0 已经是独立条件 C/D（deltaMode='zero'）。
    %     写 [-1 0 1] 会让格子数变成 10，且 Δ=0 被重复计入。
    %   实际偏移量 = sweepDeg * deltaLevels * deltaPct/100
    cfg.partD.deltaPct     = 10;            % ★ 用户指定：扫角的 10%
    %   ★ 改成四档梯度：±10° 与 ±20°。同样试次下回归杆杆变长，
    %     斜率 SE 约降 40%，还能直接检验「太大反而被识破后忽略」的非单调。
    cfg.partD.deltaLevels  = [-2 -1 1 2];   % 乘 deltaPct -> ±20° / ±10°

    % ---- 判断阶段画面上还剩什么 ----
    %   ★ 物体与影子在运动结束时【同时消失】。判断阶段画面上只有一个
    %     半透明长杆（= 探针），四个条件的反应装置完全相同。
    cfg.partD.probeFromLong = true;    % true = 探针用长杆；false = 用短杆

    % ---- 探针（半透明幽灵杆；被试旋到他认为的最终朝向）----
    cfg.partD.probeFade      = 0.30;   % 探针透明度
    cfg.partD.adjStartSpanDeg = 30;    % 初值在真值 ±15 度内随机（★ 防锚定，勿设 0）
    cfg.partD.adjMaxSec      = 25;     % 调整时限（超时自动确认）
    cfg.partD.adjRateDegPerSec = 30;   % 按住时的基准转速（60Hz 下 0.5°/刷新）
    cfg.partD.adjAccelPerSec   = 90;   % 按住越久越快
    cfg.partD.adjRateMax       = 180;  % 转速上限

    % ---- 条件表：2 物体形状 × 3 影子情况 ----
    %   A 长杆 · 无影子        B 短杆 · 无影子
    %   C 长杆 · 影子无偏       D 短杆 · 影子无偏
    %   E 长杆 · 影子有偏(±Δ)   F 短杆 · 影子有偏(±Δ)
    %   deltaMode: 'none' = 不画影子；'zero' = Δ=0；'shift' = ±deltaLevels*dUnit
    % ---- 失配察觉任务（主任务之后跑，避免污染主任务）----
    %   问题：被试到底能不能看出「影子与物体不匹配」？
    %   用处：把「影子没用」与「看出来不对所以主动忽略」分开。
    %   ★ 放在主任务之后：先问影子是否匹配，会让被试带着「影子可能是偏的」心态
    %     进入主任务，人为压低 w。
    cfg.partD.detect = struct();
    cfg.partD.detect.on        = true;
    cfg.partD.detect.deltas    = [0 5 10 20];   % 直接给度数（不乘 deltaPct）
    %   每档 20 次 -> 共 80 次（约 4 分钟）。
    %   精度取舍（虚报率按 10% 估）：每档 40 次时比例 CI 半宽 ±14.8pp、d′ 的 SE 0.34；
    %   砍到 20 次变成 ±20.1pp / 0.48。真实 d′=1.0 时个体检出功效 91% -> 68%。
    %   但这个任务的用途是【粗判断】：Δ=10°、20° 上被试是否多数说"是"。
    %   团体层面 20 人 × 20 次 = 每档 400 试次，SE(d′) 仅 0.11，不受影响。
    cfg.partD.detect.nPerLevel = 20;
    %   ★ 起点帧格点：20 个（步长 18°）。每档 20 次恰好遍历全部格点一次，
    %     于是 Δ × 朝向 严格正交，且【不增加任何试次】。
    %     旧版直接用主任务的 startFrameList（40 点）、每试次独立抽取 → 每档只盖 20/40，
    %     实测 Δ×朝向 χ²(21)=164.8, p=2.5e-24。而朝向对觉察 d′ 影响极大，会污染 d′ 绝对值。
    cfg.partD.detect.startFrameList = 1:18:cfg.lib.nFrames;   % 20 个格点
    %   静态呈现时长 = 500 ms，与主任务的运动时长 motionMs【刻意统一】。
    %   这样静态版与动态版的总呈现时间相同，两者只差「有没有运动」一项；
    %   同时静态版也不再比主任务多出 300 ms 的额外观看时间。
    cfg.partD.detect.viewMs    = 500;           % 静态画面呈现时长（= motionMs，勿单独改）
    cfg.partD.detect.respMax   = 4.0;           % 反应时限（s）
    %   ★ 按键与主任务一致（都用 f / j），被试不用记第二套键位。
    cfg.partD.detect.keyYes    = 'f';           % 是（这个影子是这个物体投下的）
    cfg.partD.detect.keyNo     = 'j';           % 否

    % ---- 动态版失配觉察任务（与静态版构成 2x4 对比）----
    %   为什么还要一个动态版
    %     静态版是「聚焦注意 + 静止画面 + 明确提问」，主任务却是
    %     「分心 + 影子只出现 500 ms 且随后被掩蔽」。静态版仍然更容易，因此
    %     只能支持「小偏移在主任务里肯定也看不见」，不能支持「大偏移也看见了」。
    %     动态版把刺激条件对齐到主任务，补上后半句。
    %   与静态版的唯一差别 = 有没有运动（Δ 档位/试次数/按键/问句语义完全一致）
    %   ★ 固定用长杆、不变短：影子只有一套素材且按长杆渲染，短杆条件下物体与
    %     影子的形状本来就不匹配（与 Δ 无关），若动态版也用短杆则「对得上」
    %     这个正确答案不成立，指标无法解释。
    cfg.partD.detectDyn = struct();
    cfg.partD.detectDyn.on         = true;
    cfg.partD.detectDyn.deltas     = [0 5 10 20];   % 与静态版一致
    cfg.partD.detectDyn.nPerLevel  = 20;            % 每档 20 -> 共 80 次（约 4 分钟）
    %   ★ 与静态版一致：20 个起点帧格点，每档遍历全部格点一次（严格配平，不增加试次）。
    %     旧版实测量 Δ×朝向 χ²(21)=172.2, p=9.8e-26。
    cfg.partD.detectDyn.startFrameList = 1:18:cfg.lib.nFrames;   % 20 个格点
    cfg.partD.detectDyn.blankMs    = 0;     % 掩蔽后到提问的空屏；0 = 立刻提问
    %   设 0 而不是主任务的 1200 ms：那样会额外引入「记忆延迟」这一差别，
    %   而静态/动态对比要隔离的只是运动本身。想更贴近主任务可调大。
    cfg.partD.detectDyn.respMax    = 4.0;   % 反应时限（s）
    cfg.partD.detectDyn.keyYes     = 'f';   % 是
    cfg.partD.detectDyn.keyNo      = 'j';   % 否

    % ---- 休息 ----
    %   每个 block 之后休息 restSecs 秒。倒计时期间按键无效，
    %   时间到后才等按键继续（避免上一试次残留按键把休息瞬间跳过）。
    %   ★ 30 秒：每 block 84 试次约 6.4 分钟，30 秒足够起身/眨眼；
    %     原来的 120 秒 x 4 次共 8 分钟，占整个会话太贵。
    cfg.partD.restSecs = 30;

    % ---- 练习（仅正式模式，自动跑在正式部分之前）----
    %   练习只出【长杆】条件（A 长杆无影 + C 长杆有影，不含 Δ 偏移），
    %   结束时在屏幕上显示平均偏移角度。
    cfg.partD.doPractice    = true;
    cfg.partD.practiceTotal = 15;

    cfg.partD.condNames  = {'A_long_NoShd','B_short_NoShd','C_long_Shd0', ...
                            'D_short_Shd0','E_long_ShdD','F_short_ShdD'};
    cfg.partD.condTable = struct( ...
        'name',      {'A_long_NoShd','B_short_NoShd','C_long_Shd0','D_short_Shd0','E_long_ShdD','F_short_ShdD'}, ...
        'morph',     {false,           true,            false,         true,            false,          true}, ...
        'hasShd',    {false,           false,           true,          true,            true,           true}, ...
        'deltaMode', {'none',          'none',          'zero',        'zero',          'shift',        'shift'});

    % ---- 区组随机化 ----
    %   ★ 不按条件分 block！每个 block 内 12 个格子
    %     （A/B/C/D + E±20±10/F±20±10，Δ 共四档）全混，
    %     被试无法预判下一个试次，也不会学会"这个 block 影子总偏 10°"去主动纠正。
    cfg.partD.nBlocks        = 6;    % 区块数
    cfg.partD.trialsPerBlock = 72;   % 每区块试次（= 12 格子 × 6）
                                     % 合计 432 试次，每格 36。

    % ---- 起点帧：确定性配平（不再每试次随机抽）----
    %   ★ 为什么改：Exp2-1026 批是每试次独立抽起点帧，而每格只有 35 次，
    %     抽完之后各格子覆盖到的朝向集合并不相同。实测 条件×朝向 列联表
    %     chi2(195)=1157, p=2.6e-136；个别条件之间平均朝向相差 50 度。
    %     朝向对判断误差有实测影响（置换检验 p=.0003），于是这个相关会被
    %     误读成条件效应，且因为 10/17 人共用同一条试次序列而无法被平均掉。
    %   ★ 现在：格点数 36（1:10:360），每格恰好 36 次 = 遍历全部格点一次，
    %     六个条件的朝向边际分布完全相同 → 朝向与条件严格正交，不需要事后校正。
    %   ★ 不变式：nBlocks × (trialsPerBlock / 格子数) == numel(startFrameList)
    %     当前 6 × 6 = 36 ✓。改动任何一项都会被下面的自检拦下。
    cfg.partD.startFrameList = 1:10:cfg.lib.nFrames;   % 36 个格点
    cfg.partD.startFrameMode = 'balanced';  % 仅记录用；分配逻辑在 partD_buildtrials

    % ---- 光源方向（每试次随机平衡）----
    cfg.partD.lights = {'LL', 'RL'};

    % ---- 反应键 ----
    % 沿用 A 部分已有的调整键（shx_adjust / partA 用的是同一组字段）；
    % 只有在字段缺失时才补默认值，避免覆盖用户原来的键位设置。
    if ~isfield(cfg.resp, 'adjCWKeyName'),  cfg.resp.adjCWKeyName  = 'RightArrow'; end
    if ~isfield(cfg.resp, 'adjCCWKeyName'), cfg.resp.adjCCWKeyName = 'LeftArrow';  end
    if ~isfield(cfg.resp, 'confirmKeyName'), cfg.resp.confirmKeyName = 'space';      end
    if ~isfield(cfg.resp, 'allowQuit'),      cfg.resp.allowQuit     = 'ESCAPE';      end

    % 事后觉察（有没有发现影子偏移、怎么处理的）由实验者口头询问，程序不再弹题。

    % ---- 自检 ----
    if cfg.partD.delayMs < 200
        fprintf('[配置警告] partD.delayMs = %d ms 过短，外推的时间窗不足。\n', cfg.partD.delayMs);
    end
    if cfg.partD.morphFrac <= 0 || cfg.partD.morphFrac >= 1
        fprintf('[配置警告] partD.morphFrac 应在 (0,1) 内，当前 %.2f。\n', cfg.partD.morphFrac);
    end
    if cfg.partD.adjStartSpanDeg <= 0
        fprintf(['[配置警告] partD.adjStartSpanDeg = 0：探针初值固定在真值上，' ...
                 '会产生锚定效应，斜率 w 会虚高。\n']);
    end
    if ~exist(cfg.partD.objShortDir, 'dir')
        fprintf('[配置警告] 找不到短杆素材目录: %s\n', cfg.partD.objShortDir);
    end
    % ★ 静态觉察的呈现时长必须等于主任务的运动时长：这样静态/动态对比只差
    %   「有没有运动」一项，不会掺进曝光时长的差别。这两处一旦漂开，2x4 对比
    %   就不可解释了。
    if isfield(cfg.partD, 'detect') && isfield(cfg.partD.detect, 'viewMs') && ...
       cfg.partD.detect.viewMs ~= cfg.partD.motionMs
        fprintf(['[配置警告] 静态觉察 viewMs (%d ms) 与主任务 motionMs (%d ms) 不一致：\n' ...
                 '  静态/动态对比会掺入曝光时长差异，请统一。\n'], ...
                 cfg.partD.detect.viewMs, cfg.partD.motionMs);
    end

    % ★ 朝向配平不变式：必须【硬报错】。配不平会静默污染整批数据，
    %   报个警告然后照跑是 1026 批踩过的坑。
    nCellChk = 0;
    for c = 1:numel(cfg.partD.condTable)
        if strcmpi(cfg.partD.condTable(c).deltaMode, 'shift')
            nCellChk = nCellChk + numel(cfg.partD.deltaLevels);
        else
            nCellChk = nCellChk + 1;
        end
    end
    nLchk = numel(cfg.partD.startFrameList);
    if mod(cfg.partD.trialsPerBlock, nCellChk) ~= 0
        error('ShadowExp:BadBalance', ...
            'trialsPerBlock (%d) 不能被格子数 (%d) 整除，无法逐格均匀分配。', ...
            cfg.partD.trialsPerBlock, nCellChk);
    end
    nPerCellChk = cfg.partD.nBlocks * (cfg.partD.trialsPerBlock / nCellChk);
    if nPerCellChk ~= nLchk
        error('ShadowExp:BadBalance', ...
            ['[朝向无法配平] 每格 %d 次 vs 起点帧格点 %d 个。\n' ...
             '  不变式：nBlocks * (trialsPerBlock / 格子数) == numel(startFrameList)\n' ...
             '  当前：%d * %d / %d = %d\n' ...
             '  改法：让「每格试次数」等于「格点数」。\n' ...
             '  例：格点数 36（1:10:360）→ 12 格 × 6/block × 6 block = 432 试次。'], ...
            nPerCellChk, nLchk, cfg.partD.nBlocks, cfg.partD.trialsPerBlock, ...
            nCellChk, nPerCellChk);
    end

    % ★ 觉察任务同理：每档试次数必须 <= 起点帧格点数（相等时才严格配平）
    for tk = {'detect', 'detectDyn'}
        fld = tk{1};
        if isfield(cfg.partD, fld) && isfield(cfg.partD.(fld), 'startFrameList')
            nLd = numel(cfg.partD.(fld).startFrameList);
            npd = cfg.partD.(fld).nPerLevel;
            if npd > nLd
                error('ShadowExp:BadBalance', ...
                    ['%s: 每档 %d 次超过起点帧格点数 %d，朝向无法配平。\n' ...
                     '  改法：nPerLevel 取 <= %d，或加密 %s.startFrameList。'], ...
                     fld, npd, nLd, nLd, fld);
            elseif npd < nLd
                fprintf(['[配置警告] %s: 每档 %d 次 < 格点 %d 个，未严格配平' ...
                         '（Δ 与朝向仍可能相关）。\n'], fld, npd, nLd);
            end
        end
    end

    %% ---------- 目录准备 ----------
    for d = {cfg.dataDir, cfg.figDir, cfg.paramDir, ...
             fullfile(cfg.dataDir, 'partA'), fullfile(cfg.dataDir, 'partB'), ...
             fullfile(cfg.dataDir, 'partC'), fullfile(cfg.dataDir, 'partD'), ...
             fullfile(cfg.dataDir, 'practice')}
        if ~exist(d{1}, 'dir'), mkdir(d{1}); end
    end
end
