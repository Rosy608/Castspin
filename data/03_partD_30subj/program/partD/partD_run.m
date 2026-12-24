function T = partD_run(cfg)
%PARTD_RUN 实验二：运动外推 vs 影子线索
%
%   单个试次的时间轴（四条件只有「是否变短 / 影子有无与偏移」不同）
%     注视 fixDur
%       -> 运动 motionMs：长杆匀速扫 sweepDeg；条件 B/D/F 在 morphFrac 处换成短杆
%                        （不中断运动）；带影子的条件全程画影子，且始终偏 Δ
%       -> 消失：物体与影子同时撤掉
%       -> 掩蔽 cfg.stim.maskDur（后向掩蔽，抹掉视觉后像；与实验一一致）
%       -> 空屏，与掩蔽合计 delayMs
%       -> 半透明长杆探针（初值 = 最后可见朝向 ±adjStartSpanDeg/2 随机）
%       -> f / j 旋转，空格确认
%
%   流程
%     cfg.partD.doPractice 且为正式模式时：先做 practiceTotal 个练习试次
%     （只含长杆条件、不含 Δ 偏移），结束时在屏幕上显示平均偏移角度。
%     之后做正式部分；每 block 之间休息 cfg.partD.restSecs 秒，休息期间按键无效，
%     时间到后才等按键继续。
%
%   入参 cfg 需已设好 cfg.subID 与 cfg.mode 相关开关（由 run_exp2 负责）。

    nF = cfg.lib.nFrames;

    %% ---------------- 素材 / 窗口 ----------------
    % ★ 必须接住 shx_setup 的第二个输出 co（onCleanup 对象）。
    %   写成 [S, ~] = ... 会让它立即被回收 -> Screen('CloseAll')
    %   -> 窗口在第一个试次之前就被关掉。
    [S, co] = shx_setup(cfg, 'partD');   %#ok<NASGU>
    S = shx_layout(cfg, S);
    L = shx_lib(cfg, 1:nF);
    M = partD_loadshort(cfg);

    isPractice = cfg.mode.isPractice;
    isSmoke    = isfield(cfg.mode, 'autoRespond') && cfg.mode.autoRespond;

    nObjFrames = max(2, round(cfg.partD.motionMs/1000 / S.ifi));

    %% ---------------- 只跑失配察觉任务（自测/补数据用）----------------
    %   ★ 察觉任务需要窗口 S 与纹理库 L，这两样只有这里建好了，
    %     所以独立入口必须走 partD_run，而不是让 partD_detect 自己开窗口。
    %     跳过指导语、练习、正式主任务，只做觉察任务后返回。
    if isfield(cfg.mode, 'detectOnly') && cfg.mode.detectOnly
        if ~isSmoke
            shx_text(S, {'觉察任务完成', '', '正在保存数据，请稍候…'});
        end
        nRun = runDetectTasks(S, cfg, L, isSmoke);
        shx_say(cfg, '[仅觉察模式] 完成 %d 个觉察任务', nRun);
        if ~isSmoke
            shx_text(S, {'全部结束', '', '谢谢参与', '', '按任意键退出'});
            KbReleaseWait;
            shx_waitkey(cfg);
        end
        T = struct([]);
        return
    end

    %% ---------------- 指导语 ----------------
    if ~isSmoke && ~isPractice
        shx_showins(S, cfg, 'ins_partD', { ...
            '判断物体消失时的朝向', '', ...
            '物体一直在转动，中途可能变短，然后消失', '', ...
            '用 f / j 把半透明的杆转到它消失那一刻的朝向', '', ...
            '空格 确认'});
    end

    %% ---------------- 练习（仅正式模式）----------------
    if cfg.partD.doPractice && ~isPractice
        pCfg = cfg;
        pCfg.partD.nBlocks        = 1;
        pCfg.partD.trialsPerBlock = cfg.partD.practiceTotal;
        pCfg.partD.longOnly       = true;      % 只出长杆条件、不含 Δ 偏移
        pCfg.mode.isPractice      = true;

        shx_text(S, {'先做几次练习', '', ...
                     sprintf('共 %d 次，只出现长杆', cfg.partD.practiceTotal), '', ...
                     '准备好后按任意键开始'});
        KbReleaseWait;
        shx_waitkey(cfg);

        Tl = partD_buildtrials(pCfg);
        shx_say(cfg, '=== 练习 === %d 试次（仅长杆条件）', numel(Tl));
        Rp = runTrialList(S, pCfg, L, M, Tl, nObjFrames, isSmoke);

        % ---- 练习结果：屏幕 + 命令行都显示平均偏移 ----
        e  = [Rp.adjErrDeg];
        mu = mean(e);  sd = std(e);
        shx_text(S, {'练习结束', '', ...
                     sprintf('平均偏移  %+.1f 度', mu), ...
                     sprintf('标准差    %.1f 度', sd), ...
                     sprintf('（共 %d 次）', numel(e)), '', ...
                     '按任意键开始正式部分'});
        KbReleaseWait;
        shx_waitkey(cfg);
        shx_say(cfg, '\n===== 练习结果 =====');
        shx_say(cfg, '  平均偏移 %+.2f 度   SD %.2f 度   N = %d', mu, sd, numel(e));
        shx_say(cfg, '  绝对值平均 %.2f 度（越小越准）', mean(abs(e)));
        shx_say(cfg, '====================\n');

        try
            shx_save(cfg, Rp, 'partD_practice', cfg.subID, ...
                struct('mode', 'practice', 'cfgVersion', cfg.configVersion));
        catch eSave
            shx_say(cfg, '[练习数据保存失败] %s', eSave.message);
        end

        shx_text(S, {'正式部分开始', '', ...
                     sprintf('%d 个 block，共 %d 次', cfg.partD.nBlocks, ...
                             cfg.partD.nBlocks * cfg.partD.trialsPerBlock), ...
                     sprintf('每 block 后休息 %d 秒', round(cfg.partD.restSecs)), '', ...
                     '准备好后按任意键开始'});
        KbReleaseWait;
        shx_waitkey(cfg);
    end

    %% ---------------- 正式部分 ----------------
    Tl = partD_buildtrials(cfg);
    shx_say(cfg, '=== partD ===  %d 试次 | 扫 %g 度 / %d ms | 前 %d%% 长杆 | 掩蔽 %d ms | 空屏 %g ms | 休息 %d s x %d', ...
        numel(Tl), cfg.partD.sweepDeg, cfg.partD.motionMs, round(cfg.partD.morphFrac*100), ...
        round(cfg.stim.maskDur*1000), cfg.partD.delayMs, ...
        round(cfg.partD.restSecs), cfg.partD.nBlocks-1);

    R = runTrialList(S, cfg, L, M, Tl, nObjFrames, isSmoke);

    %% ---------------- 失配觉察任务（主任务之后，避免污染）----------------
    %   静态版 + 动态版依次跑；后者用与主任务相同的运动参数，构成 2x4 对比。
    if ~isPractice
        runDetectTasks(S, cfg, L, isSmoke);
    end

    %% ---------------- 保存 ----------------
    % ★ 先把"正在保存"显示出来，再写盘 —— 否则写 3 MB 的 .mat 期间屏幕停在
    %   上一个试次的纯背景，看着像卡死。
    %   注意：shx_text 内部已经 Flip 过了，后面【不要】再调用 Screen('Flip')：
    %   PTB 在 Flip 后会把后台缓冲清成背景色，多翻一次就把刚画的字盖成灰屏。
    if ~isSmoke
        shx_text(S, {'实验部分完成', '', '正在保存数据，请稍候…'});
    end

    if isPractice,  tag = 'partD_practice';
    elseif isSmoke, tag = 'partD_smoke';
    else,           tag = 'partD';
    end
    extra = struct('mode', ternary(isPractice, 'practice', 'formal'), ...
           'cfgVersion', cfg.configVersion, ...
           'morphFrac', cfg.partD.morphFrac, ...
           'delayMs',   cfg.partD.delayMs, ...
           'deltaPct',  cfg.partD.deltaPct, ...
           'maskDurMs', cfg.stim.maskDur*1000);
    % 记录随机种子与朝向相位，便于复核「这批数据用的是哪条序列」
    if isfield(cfg, 'randSeed'),          extra.randSeed    = cfg.randSeed;          end
    if isfield(cfg.partD, 'orientPhase'), extra.orientPhase = cfg.partD.orientPhase; end
    paths = shx_save(cfg, R, tag, cfg.subID, extra);
    shx_say(cfg, '已保存: %s', paths.mat);

    %% ---------------- 结束 ----------------
    if ~isSmoke
        shx_text(S, {'全部结束', '', '谢谢参与', '', '按任意键退出'});
        KbReleaseWait;
        shx_waitkey(cfg);
    end
    T = R;
end

% ======================================================================
function R = runTrialList(S, cfg, L, M, Tl, nObjFrames, isSmoke)
% 跑一串试次，返回记录数组
    nF = cfg.lib.nFrames;
    R  = repmat(struct(), 0, 1);
    nT = numel(Tl);

    for i = 1:nT
        t = Tl(i);

        % 运动帧序列：物体全程被推进，最后一帧就是"消失前可见的朝向"
        objF = shx_sweep(cfg, t.startFrame, cfg.partD.sweepDeg, nObjFrames);
        t.stopFrame = objF(end);
        t.iMorph    = max(1, round(cfg.partD.morphFrac * nObjFrames));

        % ★ 符号约定：deltaDeg 与 adjErrDeg 同为【顺时针为正】。
        %   帧号与库角度同向增加、库角度与顺时针反向，所以影子帧要【减】Δ。
        t.shdFrame = mod(t.stopFrame - 1 - round(t.deltaDeg), nF) + 1;

        rec = runTrial(S, cfg, L, M, t, objF, isSmoke);
        rec.trial = i;                 % ★ 试次序号：时间进程分析依赖它，别漏
        if isempty(R), R = rec; else, R(end+1) = rec; end %#ok<AGROW>

        if ~isSmoke && (mod(i, 20) == 0 || i == nT)
            shx_say(cfg, '  进度 %d / %d', i, nT);
        end

        % ---- 休息放在【本试次跑完之后】----
        %   否则标记在第 k 个试次上时，休息会发生在第 k 次之前，等于提前一次。
        if t.needRest && cfg.n.enableRest
            shx_say(cfg, '  --- 第 %d 试次完成后休息 %d 秒 ---', i, round(cfg.partD.restSecs));
            partD_rest(S, cfg, cfg.partD.restSecs);   % 冒烟模式下内部直接返回
        end
    end
end

% ======================================================================
function rec = runTrial(S, cfg, L, M, t, objF, isSmoke)
% 一个试次：注视 -> 运动（中途变短，不中断）-> 消失 -> 掩蔽 -> 空屏 -> 判断
    nF     = cfg.lib.nFrames;
    ifi    = S.ifi;
    nObj   = numel(objF);
    stopF  = objF(end);
    iMorph = t.iMorph;

    % ---- 1. 注视点 ----
    vbl = shx_fixation(S, cfg, []);

    % ---- 2. 运动：预建纹理后整段播放 ----
    tex = nan(1, nObj);
    dFr = round(t.deltaDeg);
    for i = 1:nObj
        f = objF(i);
        if t.morph && i > iMorph
            ob = M(f);                              % 短杆
        else
            ob = shx_getlayer(L, 'obj', f, cfg);    % 长杆
        end
        if t.hasShd
            fShd = mod(f - 1 - dFr, nF) + 1;
            sh   = shx_getlayer(L, ['shd' t.light], fShd, cfg);
            img  = shx_compose(cfg, sh, ob, 1, 1, S.bgGray);
        else
            img  = shx_compose(cfg, [], ob, 1, 1, S.bgGray);
        end
        tex(i) = Screen('MakeTexture', S.win, img);
    end
    [~, vblLast, ft] = shx_playtex(S, tex, S.dstRect, vbl);
    Screen('Close', tex);

    % ---- 3. 消失 + 后向掩蔽 ----
    Screen('FillRect', S.win, S.bgGray);
    vbl = Screen('Flip', S.win, vblLast);
    maskMs = cfg.stim.maskDur * 1000;
    if maskMs > 0
        vbl = shx_playmask(S, cfg, vbl);
    end

    % ---- 4. 空屏，与掩蔽合计到 delayMs ----
    restBlank = max(0, (cfg.partD.delayMs - maskMs) / 1000);
    blankEnd  = GetSecs + restBlank;
    while GetSecs < blankEnd
        Screen('FillRect', S.win, S.bgGray);
        vbl = Screen('Flip', S.win, vbl + 0.5*ifi);
    end

    % ---- 5. 判断阶段：只有半透明幽灵探针 ----
    if cfg.partD.probeFromLong, probeMap = L.obj; else, probeMap = M; end
    A = partD_adjust(S, cfg, probeMap, [], stopF, isSmoke);

    % ---- 6. 打包 ----
    rec = struct();
    rec.adjStartFrame = A.adjStartFrame;
    rec.adjTrueFrame  = A.trueFrame;
    rec.adjFinalFrame = A.adjFinalFrame;
    rec.adjFinalCw    = A.adjFinalCw;
    rec.adjErrDeg     = A.adjErrDeg;
    rec.adjTimeSec    = A.adjTimeSec;
    rec.adjSteps      = A.nSteps;
    rec.confirmed     = A.confirmed;
    rec.nObjFrames    = nObj;
    rec.iMorphFrame   = iMorph;
    rec.maskMs        = maskMs;

    rec.subID      = cfg.subID;
    rec.cond       = t.condName;
    rec.morph      = t.morph;
    rec.hasShd     = t.hasShd;
    rec.deltaDeg   = t.deltaDeg;
    rec.light      = t.light;
    rec.startFrame = t.startFrame;
    rec.stopFrame  = t.stopFrame;
    rec.trueStopCw = shx_ang('frame2cw', t.stopFrame, cfg);
    rec.shdFrame   = t.shdFrame;
    rec.shdOffDeg  = shx_ang('sdiff', shx_ang('frame2cw', t.shdFrame, cfg), ...
                                      shx_ang('frame2cw', t.stopFrame, cfg));
    rec.ifi        = ifi;
    rec.isPractice = cfg.mode.isPractice;
    rec.timeStamp  = datestr(now, 'yyyy-mm-dd HH:MM:SS');
    rec.frameTimes = ft;
    rec.objFrames  = objF;
end

% ======================================================================
function nRun = runDetectTasks(S, cfg, L, isSmoke)
%RUN_DETECTTASKS 按 cfg.mode.detectTasks 依次跑觉察任务并各自落盘
%
%   tasks 可取 'static' / 'dynamic' 或它们的 cell（默认两者都跑）。
%   某个任务失败只影响它自己，不中断其他数据。

    tasks = {'static', 'dynamic'};
    if isfield(cfg.mode, 'detectTasks') && ~isempty(cfg.mode.detectTasks)
        tasks = cfg.mode.detectTasks;
        if ischar(tasks), tasks = {tasks}; end
    end

    nRun = 0;
    for i = 1:numel(tasks)
        tk = lower(char(tasks{i}));
        switch tk
            case 'static'
                if ~isfield(cfg.partD, 'detect') || ~cfg.partD.detect.on, continue; end
                dc  = cfg.partD.detect;
                tag = 'partD_detect';
                fcn = @partD_detect;
            case 'dynamic'
                if ~isfield(cfg.partD, 'detectDyn') || ~cfg.partD.detectDyn.on, continue; end
                dc  = cfg.partD.detectDyn;
                tag = 'partD_detect_dyn';
                fcn = @partD_detect_dyn;
            otherwise
                shx_say(cfg, '[觉察任务] 未知任务 "%s"，跳过', tk);
                continue
        end

        try
            R = fcn(S, cfg, L, isSmoke);
            if ~isempty(R)
                shx_save(cfg, R, tag, cfg.subID, ...
                    struct('mode', ternary(cfg.mode.isPractice, 'practice', 'formal'), ...
                           'cfgVersion', cfg.configVersion, ...
                           'task', tk, ...
                           'deltas', dc.deltas, 'nPerLevel', dc.nPerLevel));
                nRun = nRun + 1;
            end
        catch eD
            shx_say(cfg, '[觉察任务 %s 失败，不影响其他数据] %s', tk, eD.message);
        end
    end
end

% ======================================================================
function s = ternary(c, a, b)
    if c, s = a; else, s = b; end
end
