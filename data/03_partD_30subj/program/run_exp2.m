function run_exp2(subID, varargin)
%RUN_EXP2 实验二：运动外推 vs 影子线索（线索冲突设计）
%
%   设计
%     物体全程一直在转：长杆匀速扫过 sweepDeg、用时 motionMs；转到 morphFrac 处
%     （条件 B/D/F）换成短杆但**运动不中断**；转满后物体与影子同时消失，空屏
%     delayMs 后出现半透明幽灵长杆探针，被试旋到"物体消失那一刻的朝向"。
%     带影子的条件（C/D/E/F）影子全程跟着转，并始终比物体偏 Δ。
%
%     2 物体形状 x 3 影子情况，Δ 展开后共 12 格子：
%       A 长杆·无影       B 短杆·无影           -> 信息量基线
%       C 长杆·影子Δ=0    D 短杆·影子Δ=0        -> 影子存在但不冲突（回归锚点）
%       E 长杆·影子有偏   F 短杆·影子有偏        -> 每格 Δ = -20/-10/+10/+20 度
%     核心检验：w_短 > w_长（每形状用 Δ=0 加四个非零档回归）
%
%   用法
%     run_exp2('001')                      % 正式：15 练习 + 420 正式 + 160 觉察，约 50 min
%     run_exp2('000', 'practice', 15)      % 只跑练习 15 试次（走真实按键）
%     run_exp2('T01', 'smoke', true)       % 冒烟（自动应答，单 block，不写正式数据）
%     run_exp2('001', 'deltaPct', 6)       % 临时改影子偏移 = 扫角的 6%
%     run_exp2('001', 'morphFrac', 0.45)   % 临时改"变短"的时间点
%     run_exp2('D', '001')                 % 旧写法也兼容
%
%   命名-值参数
%     'practice'   [] | true | n   练习模式（true=16 试次；n=练习总试次数）
%     'smoke'      true            冒烟：自动应答、单 block、不写正式数据
%     'nPerCond'   n               练习总试次数（自动进入练习模式）
%     'morphFrac'  0..1            长杆占整段运动的比例
%     'delayMs'    ms              消失到探针的空屏延迟
%     'deltaPct'   %               影子偏移 = 扫角 x 该百分比
%     'verbose'    true            详细输出
%
%   数据
%     data/partD/partD_<被试>_<时间戳>.mat   试次数据 R + meta
%     跑完自动调 anx_partD 出 w_长 / w_短 / 差值及 CI
%
%   ★ 所有路径由 experiment_config 从自身位置推导，整个文件夹可整体拷走。
%   ★ A / B / C 三个旧部分已废弃，代码与素材已归档到包外，
%     _legacy_ABC_20261020/ 里保留备份。本入口只跑现在的实验二。

    %% ---- 允许无参调用（交互式输入被试编号）----
    %   ★ 必须先判 nargin：不传 subID 时它是不存在的变量，
    %     下面兼容层一引用就会报「输入参数的数目不足」。
    if nargin < 1, subID = []; end

    %% ---- 兼容旧写法 run_exp2('D','001') / run_exp2('4','001') ----
    if (ischar(subID) || isstring(subID)) && ~isempty(varargin) ...
            && any(strcmpi(char(subID), {'D', '4'}))
        subID = varargin{1};
        varargin = varargin(2:end);
    end

    %% ---- 路径 ----
    rootDir = fileparts(mfilename('fullpath'));
    addpath(rootDir);
    cfg = experiment_config();

    %% ---- 随机种子：必须每次启动重新播种 ----
    %   ★ MATLAB 每次启动都把生成器重置到同一状态（seed 0）。旧版（Exp2-1026）
    %     没有播种，于是每名被试拿到的是【同一条】试次序列：
    %     17 人里只有 8 条不同序列、其中 10 人完全相同（条件、Δ、起点帧、光照
    %     逐试次一致）。后果是朝向与条件系统性混淆，且无法靠跨被试平均抵消。
    try
        rng('shuffle');
        cfg.randSeed = rng().Seed;          % twister 有 .Seed 字段
    catch
        rng('shuffle');
        cfg.randSeed = NaN;
    end
    % 起点帧的被试级相位：让不同被试的「条件-朝向」配对方式不同
    cfg.partD.orientPhase = randi(numel(cfg.partD.startFrameList));
    fprintf('[随机] 本会话 seed = %.0f；朝向相位 = %d / %d\n', ...
        cfg.randSeed, cfg.partD.orientPhase, numel(cfg.partD.startFrameList));
    for d = {cfg.coreDir, cfg.partDDir, cfg.anaDir, cfg.toolDir}
        if exist(d{1}, 'dir'), addpath(d{1}); end
    end

    %% ---- 参数 ----
    p = inputParser;
    p.addParameter('practice',  [],    @(x) isempty(x) || islogical(x) || isnumeric(x));
    p.addParameter('smoke',     false, @(x) islogical(x) || isnumeric(x));
    p.addParameter('nPerCond',  [],    @(x) isempty(x) || (isscalar(x) && x > 0));
    p.addParameter('morphFrac', [],    @(x) isempty(x) || (isscalar(x) && x > 0 && x < 1));
    p.addParameter('delayMs',   [],    @(x) isempty(x) || (isscalar(x) && x >= 0));
    p.addParameter('deltaPct',  [],    @(x) isempty(x) || (isscalar(x) && x > 0));
    p.addParameter('verbose',   false, @(x) islogical(x) || isnumeric(x));
    p.addParameter('nBlocks',        [], @(x) isempty(x) || (isscalar(x) && x > 0));
    p.addParameter('trialsPerBlock', [], @(x) isempty(x) || (isscalar(x) && x > 0));
    p.addParameter('restSecs',       [], @(x) isempty(x) || (isscalar(x) && x >= 0));
    p.addParameter('doPractice',     [], @(x) isempty(x) || islogical(x) || isnumeric(x));
    % ---- 只跑失配察觉任务（自测用，跳过主任务）----
    p.addParameter('detectOnly',     [], @(x) isempty(x) || islogical(x) || isnumeric(x));
    p.addParameter('detectPerLevel', [], @(x) isempty(x) || (isscalar(x) && x > 0));
    %   tasks: 只跑哪些觉察任务。'both'(默认) | 'static' | 'dynamic' | 它们的 cell
    p.addParameter('tasks', [], @(x) isempty(x) || ischar(x) || iscell(x));
    p.parse(varargin{:});
    o = p.Results;

    if o.verbose, cfg.mode.verboseConsole = true; end

    %% ---- 被试编号 ----
    if nargin < 1 || isempty(subID)
        subID = input('请输入被试编号（不含姓名等身份信息，如 001）：', 's');
    end
    subID = strtrim(regexprep(char(subID), '[^\w\-]', ''));
    if isempty(subID)
        error('ShadowExp:BadSubID', '被试编号不能为空。');
    end
    cfg.subID = subID;

    %% ---- 模式 ----
    %   ★ practice 的数值按【练习总试次】解释（不是每格几个）。
    %     例：'practice', 15 -> 总共 15 个，余数随机分给若干格子。
    isSmoke = logical(o.smoke);
    if isempty(o.practice)
        isPractice = false; pracTotal = [];
    else
        isPractice = true;
        if islogical(o.practice), pracTotal = 16; else, pracTotal = round(o.practice); end
    end
    if ~isempty(o.nPerCond)
        pracTotal = round(o.nPerCond);
        if ~isPractice && ~isSmoke, isPractice = true; end
    end

    %% ---- 单项覆盖 ----
    if ~isempty(o.morphFrac), cfg.partD.morphFrac = o.morphFrac; end
    if ~isempty(o.delayMs),   cfg.partD.delayMs   = o.delayMs;   end
    if ~isempty(o.deltaPct),  cfg.partD.deltaPct  = o.deltaPct;  end
    if ~isempty(o.nBlocks),        cfg.partD.nBlocks        = o.nBlocks;        end
    if ~isempty(o.trialsPerBlock), cfg.partD.trialsPerBlock = o.trialsPerBlock; end
    if ~isempty(o.restSecs),       cfg.partD.restSecs       = o.restSecs;       end
    if ~isempty(o.doPractice),     cfg.partD.doPractice     = logical(o.doPractice); end

    %% ---- 觉察任务选择 ----
    %   静态版（静止画面）与动态版（按主任务轨迹转动）可以分别或一起跑。
    if ~isempty(o.tasks)
        tk = o.tasks;
        if ischar(tk)
            if strcmpi(tk, 'both'), tk = {'static','dynamic'}; else, tk = {tk}; end
        end
        cfg.mode.detectTasks = tk;
    else
        cfg.mode.detectTasks = {'static','dynamic'};
    end

    %% ---- 只跑察觉任务 ----
    %   ★ 只做失配察觉任务，完全跳过主任务（指导语/练习/正式都不跑）。
    %     用途：单独测试这个小任务本身，或补跑某个被试的觉察数据。
    %     它仍然需要开 PTB 窗口和加载素材，所以走 partD_run 的同一套 setup。
    isDetectOnly = ~isempty(o.detectOnly) && logical(o.detectOnly);
    if isDetectOnly
        cfg.mode.detectOnly = true;
        cfg.partD.doPractice = false;
        isPractice = false;  pracTotal = [];
        if ~isfield(cfg.partD, 'detect'), cfg.partD.detect = struct(); end
        cfg.partD.detect.on = true;
        if ~isempty(o.detectPerLevel)
            cfg.partD.detect.nPerLevel = round(o.detectPerLevel);
            if isfield(cfg.partD, 'detectDyn')
                cfg.partD.detectDyn.nPerLevel = round(o.detectPerLevel);
            end
        end
    end

    %% ---- 开关 ----
    cfg.mode.isPractice = isPractice;
    if isSmoke
        cfg.mode.autoRespond    = true;
        cfg.mode.saveCSV        = false;
        cfg.mode.verboseConsole = true;
        cfg.n.enableRest        = false;
        if isempty(pracTotal), pracTotal = 8; end   % 冒烟默认每格 1 个；显式给过就不覆盖
    end
    if isPractice
        cfg.mode.saveCSV      = true;
        cfg.n.enableRest      = false;
    end

    if ~isempty(pracTotal)
        cfg.partD.nBlocks        = 1;
        cfg.partD.trialsPerBlock = pracTotal;     % 练习/冒烟：总数，余数随机分配
    end

    % ★ 冒烟/练习时给的总数可能小于格子数（现在 12 格：A/B/C/D + E/F 各 4 档 Δ）。
    %   小于格子数会让 buildTrials 直接报错，这里兜到"每格恰好 1 个"，自检照跑不误。
    nCellAll = 0;
    for c = 1:numel(cfg.partD.condTable)
        if strcmpi(cfg.partD.condTable(c).deltaMode, 'shift')
            nCellAll = nCellAll + numel(cfg.partD.deltaLevels);
        else
            nCellAll = nCellAll + 1;
        end
    end
    if isSmoke && cfg.partD.trialsPerBlock < nCellAll
        cfg.partD.trialsPerBlock = nCellAll;
    end

    %% ---- 素材检查 ----
    if ~exist(cfg.objDir, 'dir') || ~exist(cfg.shdDir, 'dir')
        fprintf('\n');
        fprintf('========================================================\n');
        fprintf('  找不到素材目录！期望: %s\n', cfg.stimDir);
        fprintf('  stimuli\\object\\0001..0360.png\n');
        fprintf('  stimuli\\object_nocap\\0001..0360.png\n');
        fprintf('  stimuli\\shadow\\LL\\0001..0360.png\n');
        fprintf('  stimuli\\shadow\\RL\\0001..0360.png\n');
        fprintf('========================================================\n\n');
        error('ShadowExp:NoStimuli', '缺少素材：%s', cfg.stimDir);
    end
    if ~exist(cfg.partD.objShortDir, 'dir')
        error('ShadowExp:NoShortObj', ['找不到短杆素材目录：%s\n' ...
            '  短杆用 stimuli/object_nocap（360 帧，与 object 同相位）。'], ...
            cfg.partD.objShortDir);
    end

    %% ---- 环境预检（在碰任何 PTB 函数之前）----
    %   ★ Windows 连续运行 >~48 天时 PTB 会拒绝一切计时函数，且在 shx_setup 里
    %     炸成几百行英文报错、一条数据都采不到。这里提前用中文拦住。
    shx_preflight(cfg);

    %% ---- 配置摘要 ----
    fprintf('\n');
    fprintf('================================================================\n');
    fprintf('  实验二 · 运动外推 vs 影子线索    %s\n', cfg.version);
    if isDetectOnly
        modeStr = tern(isSmoke, '冒烟 · 仅觉察任务', '仅觉察任务（跳过主任务）');
    else
        modeStr = tern(isSmoke, '冒烟', tern(isPractice, '练习', '正式'));
    end
    fprintf('  被试: %s   模式: %s\n', cfg.subID, modeStr);

    % ★ partD_detect 在冒烟模式下把每档压到 2 次（见其 isSmoke 分支），
    %   横幅数字要跟着改，否则显示 160 实际只跑 8，测试时容易看懵。
    nPerShow = cfg.partD.detect.nPerLevel;
    if isSmoke, nPerShow = min(nPerShow, 2); end
    nDetShow = numel(cfg.partD.detect.deltas) * nPerShow;

    % 动态版觉察：冒烟下同样每档压到 2 次
    nPerDyn = 0; nDetDyn = 0;
    if isfield(cfg.partD,'detectDyn') && cfg.partD.detectDyn.on
        nPerDyn = cfg.partD.detectDyn.nPerLevel;
        if isSmoke, nPerDyn = min(nPerDyn, 2); end
        nDetDyn = numel(cfg.partD.detectDyn.deltas) * nPerDyn;
    end

    % 只跑其中一种时，横幅与估时只算那一种
    tasksSel  = cfg.mode.detectTasks;
    doStatic  = any(strcmpi(tasksSel, 'static'));
    doDynamic = any(strcmpi(tasksSel, 'dynamic'));
    if ~doStatic,  nDetShow = 0; end
    if ~doDynamic, nDetDyn  = 0; end

    if isDetectOnly
        % 只跑察觉任务时，主任务那一堆参数与本次运行无关，不打印以免误导
        if doStatic
            fprintf('  静态觉察：Δ = %s°，每档 %d 次（共 %d）｜静止看 %d ms\n', ...
                mat2str(cfg.partD.detect.deltas), nPerShow, nDetShow, ...
                round(cfg.partD.detect.viewMs));
        end
        if doDynamic
            fprintf('  动态觉察：Δ = %s°，每档 %d 次（共 %d）｜按主任务轨迹转动 %d ms\n', ...
                mat2str(cfg.partD.detectDyn.deltas), nPerDyn, nDetDyn, ...
                cfg.partD.motionMs);
        end
        fprintf('  回答「是/否」：f = 是   j = 否   %s = 中断\n', cfg.resp.allowQuit);
        fprintf('  ★ 本模式跳过指导语/练习/正式主任务，只测这个觉察任务\n');
        fprintf('================================================================\n\n');
        partD_run(cfg);
        if ~isSmoke
            if doStatic
                try, anx_partD_detect(cfg, cfg.subID); catch e
                    fprintf('[觉察分析失败] %s\n', e.message); end
            end
            if doDynamic
                try, anx_partD_detect_dyn(cfg, cfg.subID); catch e
                    fprintf('[动态觉察分析失败] %s\n', e.message); end
            end
            try, anx_partD_detect_compare(cfg, cfg.subID); catch e
                fprintf('[觉察对比失败] %s\n', e.message); end
        end
        return
    end
    fprintf('  扫角 %g 度 / %g ms   前 %d%% 长杆   空屏 %g ms\n', ...
        cfg.partD.sweepDeg, cfg.partD.motionMs, round(cfg.partD.morphFrac*100), ...
        cfg.partD.delayMs);
    % 影子偏移档位：deltaLevels 是"单位倍数"，实际度数要乘 sweepDeg*deltaPct/100
    dUnitPrint = cfg.partD.sweepDeg * cfg.partD.deltaPct / 100;
    fprintf('  影子偏移档位 %s 度（单位 %g° × 倍数 %s）\n', ...
        mat2str(sort(cfg.partD.deltaLevels * dUnitPrint)), dUnitPrint, ...
        mat2str(cfg.partD.deltaLevels));
    fprintf('  判断阶段：物体与影子均消失，只留半透明长杆探针\n');
    if doStatic
        fprintf('  之后加做【静态】觉察任务：Δ = %s°，每档 %d 次（共 %d）\n', ...
            mat2str(cfg.partD.detect.deltas), nPerShow, nDetShow);
    end
    if doDynamic
        fprintf('  之后加做【动态】觉察任务：Δ = %s°，每档 %d 次（共 %d，随主任务转动）\n', ...
            mat2str(cfg.partD.detectDyn.deltas), nPerDyn, nDetDyn);
    end
    fprintf('  反应键: %s = 逆时针   %s = 顺时针   %s = 确认   %s = 中断\n', ...
        cfg.resp.adjCCWKeyName, cfg.resp.adjCWKeyName, ...
        cfg.resp.confirmKeyName, cfg.resp.allowQuit);
    fprintf('  短杆素材: %s\n', cfg.partD.objShortDir);

    nCell = 0;
    for c = 1:numel(cfg.partD.condTable)
        ct = cfg.partD.condTable(c);
        if strcmpi(ct.deltaMode, 'shift')
            nl = numel(cfg.partD.deltaLevels);
        else
            nl = 1;
        end
        nCell = nCell + nl;
    end
    perCellBlk = cfg.partD.trialsPerBlock / nCell;
    for c = 1:numel(cfg.partD.condTable)
        ct = cfg.partD.condTable(c);
        if strcmpi(ct.deltaMode, 'shift'), nl = numel(cfg.partD.deltaLevels);
        else, nl = 1; end
        fprintf('    %-14s 每 block %g 个（%d 档 Δ）\n', ct.name, perCellBlk*nl, nl);
    end
    tot = cfg.partD.nBlocks * cfg.partD.trialsPerBlock;
    if abs(perCellBlk - round(perCellBlk)) < 1e-9
        perTxt = sprintf('每格 %d 个', round(perCellBlk));
    else
        perTxt = sprintf('每格 %d~%d 个，余数随机分配', ...
            floor(perCellBlk), ceil(perCellBlk));
    end
    fprintf('  区组: %d block x %d 试次 = 合计 %d 试次（%d 格，%s）\n', ...
        cfg.partD.nBlocks, cfg.partD.trialsPerBlock, tot, nCell, perTxt);
    nR = max(0, cfg.partD.nBlocks - 1);
    % 静态每试次约 2.8 s；动态约 3.3 s（500ms 运动 + 掩蔽 + 反应）
    nDet = nDetShow + nDetDyn;          % 与实际要跑的察觉试次一致（冒烟会缩）
    detSec = nDetShow*2.8 + nDetDyn*3.3;
    estMin = (tot + cfg.partD.practiceTotal)*4.6/60 + detSec/60 + nR*cfg.partD.restSecs/60;
    fprintf('  预计时长: 约 %.0f 分钟（主任务 %.0f + 察觉 %.0f + 休息 %d x %d 秒）\n', ...
        estMin, (tot+cfg.partD.practiceTotal)*4.6/60, detSec/60, nR, round(cfg.partD.restSecs));
    fprintf('================================================================\n\n');

    %% ---- 跑 ----
    partD_run(cfg);

    %% ---- 分析 ----
    if ~isSmoke && ~isPractice
        try
            anx_partD(cfg, cfg.subID);
        catch e
            fprintf('[分析失败] %s\n', e.message);
        end
        try
            anx_partD_timecourse(cfg, cfg.subID);
        catch e
            fprintf('[时间进程分析失败] %s\n', e.message);
        end
        try
            anx_partD_detect(cfg, cfg.subID);
        catch e
            fprintf('[觉察分析失败] %s\n', e.message);
        end
        try
            anx_partD_detect_dyn(cfg, cfg.subID);
        catch e
            fprintf('[动态觉察分析失败] %s\n', e.message);
        end
        try
            anx_partD_detect_compare(cfg, cfg.subID);
        catch e
            fprintf('[觉察对比失败] %s\n', e.message);
        end
    end
end

% ----------------------------------------------------------------------
function s = tern(c, a, b)
    if c, s = a; else, s = b; end
end
