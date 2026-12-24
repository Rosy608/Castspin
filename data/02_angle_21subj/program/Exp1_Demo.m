%% Exp1_Demo.m
%  实验1 Demo: 物影角度差 × 线速度 → 判断杆/帽（物体朝向）对应的帧
%  适配任意刷新率 | MATLAB 2021b + Psychtoolbox
%  LL (左上光) | Y (一致光影) | 黑色背景
%  6 Block (3 LB + 3 RB, 随机顺序) × 60 Trial = 360 总试次
%  速度: 0(静态) / 1(慢) / 2(中) / 3(快)
%  Block 3 后长休息 2 分钟
%
%  操控: W = 帧号↓ | S = 帧号↑ | 空格 = 确认
%  阶段: Object 图片浏览（只判断物体朝向/帽）
% ========================================================================

function Exp1_Demo()
    clearvars -except SUB_ID;
    clc;

    %% ==================== (1) 被试信息 ================================
    global SUB_ID;
    if ~isempty(SUB_ID)
        subID = SUB_ID;
        fprintf('被试编号（来自总控）: %s\n', subID);
    else
        subID = input('请输入被试编号 (如 001): ', 's');
    end
    resDir = fullfile('Result', subID);
    if ~exist(resDir, 'dir')
        mkdir(resDir);
    end
    dataFileName = fullfile(resDir, sprintf('sub%s_Exp1_results.mat', subID));

    %% ==================== (2) PTB 初始化 ==============================
    PsychDefaultSetup(2);
    Screen('Preference', 'SkipSyncTests', 1);
    Screen('Preference', 'VisualDebugLevel', 0);
    Screen('Preference', 'SuppressAllWarnings', 1);

    screenNumber = max(Screen('Screens'));
    bgColor = [0, 0, 0];   % 黑色背景

    [window, windowRect] = Screen('OpenWindow', screenNumber, bgColor);
    [screenXpixels, screenYpixels] = Screen('WindowSize', window);
    ifi = Screen('GetFlipInterval', window);
    fprintf('显示器: %.0f Hz | ifi = %.3f ms\n', 1/ifi, ifi*1000);

    Screen('TextFont', window, 'Arial');
    Screen('BlendFunction', window, 'GL_SRC_ALPHA', 'GL_ONE_MINUS_SRC_ALPHA');
    HideCursor(window);
    ListenChar(2);

    %% ==================== (3) 实验参数 ================================
    params.lightDir   = 'LL';
    params.shadowType = 'Y';

    % 6 Block: 3 LB + 3 RB 随机打乱
    rotPool = {'LB', 'LB', 'LB', 'RB', 'RB', 'RB'};
    params.blockRotTypes = rotPool(randperm(6));
    fprintf('Block 顺序: %s\n', strjoin(params.blockRotTypes, ' → '));

    params.angleDiffs = [0, 15, 30, 45, 60];
    params.speedSteps  = [0, 1, 2, 3];               % ★ 新增静态 (0)
    params.speedLabels = {'静态', '慢', '中', '快'};

    params.nFrames      = 10;
    params.stimDuration = 0.080;
    params.maskDuration = 0.200;
    params.fixDur       = 0.500;
    params.itiDur       = 0.500;

    params.targetSize   = 400;
    params.totalFrames  = 60;
    params.imgDigits    = 4;
    params.imgExt       = 'png';

    % ---- 图片浏览参数 ----
    params.browseInitialFrame = 30;
    params.browseCooldown     = 0.02;       % 按键冷却 (s) — 快速翻页
    params.stageGap           = 0.5;

    params.repetitions    = 18;
    params.nConditions    = length(params.angleDiffs) * length(params.speedSteps);  % 20
    params.nTotalTrials   = params.nConditions * params.repetitions;                 % 360
    params.nBlocks        = 6;
    params.trialsPerBlock = params.nTotalTrials / params.nBlocks;                   % 60
    params.restSecs       = 30;
    params.longRestSecs   = 120;
    params.longRestAfterBlock = 3;

    params.frameInterval = params.stimDuration / (params.nFrames - 1);
    fprintf('刺激总时长: %.0f ms | 帧间隔: %.1f ms | 条件数: %d | 总试次: %d\n', ...
        params.stimDuration*1000, params.frameInterval*1000, ...
        params.nConditions, params.nTotalTrials);

    %% ==================== (4) 生成 Trial 表 ==========================
    condMatrix = zeros(params.nConditions, 2);
    row = 1;
    for a = 1:length(params.angleDiffs)
        for s = 1:length(params.speedSteps)
            condMatrix(row, :) = [a, params.speedSteps(s)];
            row = row + 1;
        end
    end

    trialTable = repmat(condMatrix, params.repetitions, 1);
    trialTable = trialTable(randperm(size(trialTable, 1)), :);

    % 计算 startFrames / endFrames（步长 0 特殊处理）
    spd = trialTable(:, 2);
    maxStart = params.totalFrames - (params.nFrames - 1) .* spd;
    maxStart(spd == 0) = params.totalFrames;   % 静态：任意帧均可
    startFrames = zeros(size(trialTable, 1), 1);
    for t = 1:size(trialTable, 1)
        startFrames(t) = randi(maxStart(t));
    end
    endFrames = startFrames + (params.nFrames - 1) .* spd;
    endFrames(spd == 0) = startFrames(spd == 0);   % 静态：起始帧 = 结束帧

    %% ==================== (5) 指导语图片 =============================
    hasInsImg  = isfile('ins1.jpg');
    hasRestImg = isfile('rest.jpg');
    hasEndImg  = isfile('end.jpg');
    if hasInsImg,  insTex  = Screen('MakeTexture', window, imread('ins1.jpg')); end
    if hasRestImg, restTex = Screen('MakeTexture', window, imread('rest.jpg')); end
    if hasEndImg,  endTex  = Screen('MakeTexture', window, imread('end.jpg')); end

    dstRect = CenterRectOnPointd([0, 0, params.targetSize, params.targetSize], ...
                                  screenXpixels/2, screenYpixels/2);

    %% ==================== (6) 指导语 =================================
    Screen('FillRect', window, bgColor);
    if hasInsImg
        Screen('DrawTexture', window, insTex);
    else
        Screen('TextSize', window, 28);
        DrawFormattedText(window, ...
            double(sprintf(['实验中你会看到一段很短的动画（80毫秒），\n' ...
             '也有可能是静态图片。\n\n' ...
             '你需要判断一件事：\n' ...
             '  最后一刻杆子上"帽"（物体朝向）对应的图片帧\n\n' ...
             '浏览图片时：\n' ...
             '  W = 往前翻（帧号减小）\n' ...
             '  S = 往后翻（帧号增大）\n' ...
             '  空格键 = 确认当前帧\n\n' ...
             '按空格键开始实验。'])), ...
            'center', 'center', [255, 255, 255]);
    end
    Screen('Flip', window);
    KbWait([], 2);
    WaitSecs(0.5);

    %% ==================== (7) 主循环 =================================
    globalTrialCounter = 0;
    results = struct('trialNum', {}, 'blockNum', {}, ...
                     'rotType', {}, ...
                     'angleDiff', {}, 'speedStep', {}, ...
                     'startFrame', {}, 'endFrame', {}, ...
                     'respObjFrame', {}, 'rtObj', {});

    for b = 1:params.nBlocks
        rotType = params.blockRotTypes{b};

        % ---- 加载当前 Block 的 Object 纹理（仅用于物体朝向判断）----
        fprintf('加载 Block %d (%s) 的 Object 纹理...\n', b, rotType);
        objFolder = fullfile('Pic', rotType, params.lightDir, ...
                             params.shadowType, '0', 'Object');
        objTexs = cell(1, params.totalFrames);
        for f = 1:params.totalFrames
            imgNum = sprintf('%0*d', params.imgDigits, f);
            objTexs{f} = Screen('MakeTexture', window, ...
                            imread(fullfile(objFolder, [imgNum, '.', params.imgExt])));
        end
        fprintf('  加载完成。\n');

        for t = 1:params.trialsPerBlock
            globalTrialCounter = globalTrialCounter + 1;

            angleIdx    = trialTable(globalTrialCounter, 1);
            speedStep   = trialTable(globalTrialCounter, 2);
            startF      = startFrames(globalTrialCounter);
            endF        = endFrames(globalTrialCounter);
            angleDiffDeg = params.angleDiffs(angleIdx);

            % ---- 生成帧序列（步长 0 = 静态）----
            if speedStep == 0
                frameSeq = startF * ones(1, params.nFrames);   % 重复同一帧 10 次
            else
                frameSeq = startF : speedStep : endF;
            end
            angleStr = num2str(angleDiffDeg);

            stimFolderPath = fullfile('Pic', rotType, params.lightDir, ...
                                      params.shadowType, angleStr);

            % ---- 加载刺激纹理 ----
            stimTexs = zeros(1, params.nFrames);
            for fIdx = 1:params.nFrames
                imgNum  = sprintf('%0*d', params.imgDigits, frameSeq(fIdx));
                imgPath = fullfile(stimFolderPath, [imgNum, '.', params.imgExt]);
                if ~isfile(imgPath)
                    error('刺激图片缺失: %s', imgPath);
                end
                stimTexs(fIdx) = Screen('MakeTexture', window, imread(imgPath));
            end

            % ---- 加载掩蔽纹理 ----
            maskFolderPath = fullfile('Pic', 'masks', rotType, ...
                                      params.lightDir, params.shadowType, angleStr);
            maskImgPath = fullfile(maskFolderPath, 'mask.png');
            if ~isfile(maskImgPath)
                error('掩蔽图片缺失: %s', maskImgPath);
            end
            maskTex = Screen('MakeTexture', window, imread(maskImgPath));

            % ======== Fixation (500ms) ========
            Screen('FillRect', window, bgColor);
            Screen('TextSize', window, 24);
            DrawFormattedText(window, '+', 'center', 'center', [255, 255, 255]);
            vbl = Screen('Flip', window);

            % ======== RSVP (固定 80ms) ========
            for fIdx = 1:params.nFrames
                Screen('FillRect', window, bgColor);
                Screen('DrawTexture', window, stimTexs(fIdx), [], dstRect);
                if fIdx == 1
                    vbl = Screen('Flip', window, vbl + params.fixDur);
                else
                    vbl = Screen('Flip', window, vbl + params.frameInterval - 0.5 * ifi);
                end
            end

            % ======== Mask (固定 200ms) ========
            maskEndTime = vbl + params.maskDuration;
            while 1
                Screen('FillRect', window, bgColor);
                Screen('DrawTexture', window, maskTex, [], dstRect);
                vbl = Screen('Flip', window, vbl + 0.5 * ifi);
                if vbl >= maskEndTime - 0.5 * ifi
                    break;
                end
            end

            Screen('Close', stimTexs);
            Screen('Close', maskTex);

            KbReleaseWait;
            while KbCheck; end

            % ======== 阶段: Object 浏览（只判断物体朝向）========
            [respObjFrame, rtObj] = browseImages(window, objTexs, dstRect, ...
                bgColor, params.browseInitialFrame, params.browseCooldown);
            Screen('FillRect', window, bgColor);
            Screen('Flip', window);
            waitSpaceRelease(params.stageGap);

            % ---- 记录 ----
            results(globalTrialCounter).trialNum        = globalTrialCounter;
            results(globalTrialCounter).blockNum        = b;
            results(globalTrialCounter).rotType         = rotType;
            results(globalTrialCounter).angleDiff       = angleDiffDeg;
            results(globalTrialCounter).speedStep       = speedStep;
            results(globalTrialCounter).startFrame      = startF;
            results(globalTrialCounter).endFrame        = endF;
            results(globalTrialCounter).respObjFrame    = respObjFrame;
            results(globalTrialCounter).rtObj           = rtObj;

            % ======== ITI ========
            Screen('FillRect', window, bgColor);
            Screen('Flip', window);
            WaitSecs(params.itiDur);

            if mod(globalTrialCounter, 20) == 0 || globalTrialCounter == 1
                fprintf('Trial %d/%d | Block %d (%s) | ang=%d spd=%d(%s) | start=%d end=%d | obj=%d\n', ...
                    globalTrialCounter, params.nTotalTrials, b, rotType, ...
                    angleDiffDeg, speedStep, params.speedLabels{speedStep+1}, ...
                    startF, endF, respObjFrame);
            end

            [~, ~, keyCode] = KbCheck;
            if keyCode(KbName('ESCAPE'))
                fprintf('用户中断于 Trial %d\n', globalTrialCounter);
                break;
            end
        end

        % ---- 关闭 Object 纹理 ----
        for f = 1:params.totalFrames
            Screen('Close', objTexs{f});
        end

        % ======== Block 休息 ========
        if b < params.nBlocks
            if b == params.longRestAfterBlock
                restSecs  = params.longRestSecs;
                restLabel = '长休息';
            else
                restSecs  = params.restSecs;
                restLabel = '休息';
            end
            fprintf('Block %d (%s) 完成，进入%s %d 秒...\n', b, rotType, restLabel, restSecs);

            restStart = GetSecs;
            remaining = restSecs;
            barH   = 80;
            barTop = screenYpixels * 0.82;

            while remaining > 0
                Screen('FillRect', window, bgColor);
                if hasRestImg
                    Screen('DrawTexture', window, restTex);
                end
                Screen('FillRect', window, [60, 60, 60, 180], ...
                       [0, barTop, screenXpixels, barTop + barH]);
                Screen('TextSize', window, 52);
                DrawFormattedText(window, double(sprintf('%d', remaining)), ...
                    'center', barTop + 10, [255, 255, 255]);
                Screen('TextSize', window, 24);
                DrawFormattedText(window, double('秒后自动继续'), ...
                    'center', barTop + 55, [255, 255, 255]);
                Screen('Flip', window);
                remaining = restSecs - floor(GetSecs - restStart);
                WaitSecs(0.05);
            end

            Screen('FillRect', window, bgColor);
            if hasRestImg
                Screen('DrawTexture', window, restTex);
            end
            Screen('FillRect', window, [60, 60, 60, 180], ...
                   [0, barTop, screenXpixels, barTop + barH]);
            Screen('TextSize', window, 30);
            DrawFormattedText(window, double('休息结束，按空格键继续实验'), ...
                'center', barTop + 25, [255, 255, 255]);
            Screen('Flip', window);
            KbWait([], 2);
            WaitSecs(0.5);
        end
    end

    %% ==================== (8) 结束 ===================================
    Screen('FillRect', window, bgColor);
    if hasEndImg
        Screen('DrawTexture', window, endTex);
    else
        Screen('TextSize', window, 32);
        DrawFormattedText(window, double('实验完成，感谢参与！'), ...
            'center', 'center', [255, 255, 255]);
    end
    Screen('Flip', window);
    WaitSecs(2.0);

    save(dataFileName, 'results', 'params');
    fprintf('数据已保存: %s\n', dataFileName);

    %% ==================== (9) 结果预览 ==============================
    figure('Name', 'Exp1 Demo 结果预览', 'NumberTitle', 'off');
    angles = params.angleDiffs;
    speeds = params.speedSteps;
    colors = lines(length(speeds));

    for r = 1:length(params.blockRotTypes)
        rt = params.blockRotTypes{r};
        maskRT = strcmp({results.rotType}, rt);

        subplot(2,3, r);
        hold on;
        for s = 1:length(speeds)
            meanErr = zeros(1, length(angles));
            for a = 1:length(angles)
                mask = maskRT & [results.angleDiff] == angles(a) & [results.speedStep] == speeds(s);
                if sum(mask) > 0
                    errVals = abs([results(mask).respObjFrame] - [results(mask).endFrame]);
                    meanErr(a) = nanmean(errVals);
                else
                    meanErr(a) = NaN;
                end
            end
            plot(1:length(angles), meanErr, 'o-', ...
                'Color', colors(s,:), 'LineWidth', 1.5, ...
                'DisplayName', params.speedLabels{s});
        end
        set(gca, 'XTick', 1:length(angles), 'XTickLabel', string(angles));
        xlabel('角度差 (deg)'); ylabel('|帧误差|');
        title(sprintf('Object — %s', rt));
        if r == 1, legend('Location', 'best'); end
        grid on;
    end
    sgtitle(sprintf('Demo 结果 — %s (Object 帧号误差)', subID));

    %% ==================== (10) 清理 =================================
    if hasInsImg,  Screen('Close', insTex);  end
    if hasRestImg, Screen('Close', restTex); end
    if hasEndImg,  Screen('Close', endTex);  end
    ListenChar(0);
    ShowCursor(window);
    Screen('CloseAll');
    disp('实验结束。');
end

%% ========================================================================
%  图片浏览（W=帧号↓, S=帧号↑, 空格=确认）
%% ========================================================================
function [selectedFrame, rt] = browseImages(window, allTexs, dstRect, bgColor, initialFrame, cooldown)
    currentFrame = initialFrame;
    tStart   = GetSecs;
    confirmed = false;
    prevSpace = 0;
    lastKeyTime = GetSecs;

    while ~confirmed
        [~, ~, keyCode] = KbCheck;
        now = GetSecs;

        if keyCode(KbName('W')) && (now - lastKeyTime > cooldown)
            currentFrame = max(1, currentFrame - 1);
            lastKeyTime = now;
        end
        if keyCode(KbName('S')) && (now - lastKeyTime > cooldown)
            currentFrame = min(60, currentFrame + 1);
            lastKeyTime = now;
        end

        spaceNow = keyCode(KbName('space'));
        if spaceNow && ~prevSpace
            confirmed = true;
            rt = GetSecs - tStart;
        end
        prevSpace = spaceNow;

        if keyCode(KbName('ESCAPE'))
            rt = GetSecs - tStart;
            selectedFrame = currentFrame;
            return;
        end

        Screen('FillRect', window, bgColor);
        Screen('DrawTexture', window, allTexs{currentFrame}, [], dstRect);
        Screen('Flip', window);
    end

    selectedFrame = currentFrame;
end

%% ========================================================================
%  等待空格释放 + 额外延迟
%% ========================================================================
function waitSpaceRelease(delaySec)
    while 1
        [~, ~, keyCode] = KbCheck;
        if ~keyCode(KbName('space'))
            break;
        end
    end
    if delaySec > 0
        WaitSecs(delaySec);
    end
end