%% Exp1_Practice.m
%  实验1 练习 | 黑色背景 | 4 种速度含静态
%  LB | LL | Y | angleDiff=0 | 20 试次
%  只判断物体朝向（杆/帽对应帧）
%  操控: W = 帧号↓ | S = 帧号↑ | 空格 = 确认
% ========================================================================

function Exp1_Practice()
    clearvars -except SUB_ID; clc;

    global SUB_ID;
    if ~isempty(SUB_ID)
        subID = SUB_ID; fprintf('被试编号: %s\n', subID);
    else
        subID = input('请输入被试编号 (如 001): ', 's');
    end
    resDir = fullfile('Result', subID);
    if ~exist(resDir, 'dir'), mkdir(resDir); end
    dataFileName = fullfile(resDir, sprintf('sub%s_Practice.mat', subID));

    PsychDefaultSetup(2);
    Screen('Preference', 'SkipSyncTests', 1);
    Screen('Preference', 'VisualDebugLevel', 0);
    Screen('Preference', 'SuppressAllWarnings', 1);

    screenNumber = max(Screen('Screens'));
    bgColor = [0, 0, 0];

    [window, windowRect] = Screen('OpenWindow', screenNumber, bgColor);
    [screenXpixels, screenYpixels] = Screen('WindowSize', window);
    ifi = Screen('GetFlipInterval', window);
    fprintf('显示器: %.0f Hz | ifi = %.3f ms\n', 1/ifi, ifi*1000);

    Screen('TextFont', window, 'Arial');
    Screen('BlendFunction', window, 'GL_SRC_ALPHA', 'GL_ONE_MINUS_SRC_ALPHA');
    HideCursor(window); ListenChar(2);

    params.rotType = 'LB'; params.lightDir = 'LL'; params.shadowType = 'Y';
    params.angleDiff = 0; params.angleStr = '0';

    params.speedSteps  = [0, 1, 2, 3];
    params.speedLabels = {'静态', '慢', '中', '快'};

    params.nFrames = 10; params.stimDuration = 0.080; params.maskDuration = 0.200;
    params.fixDur = 0.500; params.itiDur = 0.500;
    params.targetSize = 400; params.totalFrames = 60;
    params.imgDigits = 4; params.imgExt = 'png';

    params.browseInitialFrame = 30;
    params.browseCooldown = 0.03;
    params.stageGap = 0.5;

    params.nTotalTrials = 20;   % 4 速度 × 5 次
    params.frameInterval = params.stimDuration / (params.nFrames - 1);
    fprintf('刺激总时长: %.0f ms | 帧间隔: %.1f ms\n', ...
        params.stimDuration*1000, params.frameInterval*1000);

    % ---- 生成 Trial 表 ----
    speedList = repmat(params.speedSteps, 1, 5);
    speedList = speedList(randperm(params.nTotalTrials));

    maxStart = params.totalFrames - (params.nFrames - 1) .* speedList(:);
    maxStart(speedList == 0) = params.totalFrames;
    startFrames = zeros(params.nTotalTrials, 1);
    for t = 1:params.nTotalTrials
        startFrames(t) = randi(maxStart(t));
    end
    endFrames = startFrames + (params.nFrames - 1) .* speedList(:);
    endFrames(speedList == 0) = startFrames(speedList == 0);

    dstRect = CenterRectOnPointd([0, 0, params.targetSize, params.targetSize], ...
                                  screenXpixels/2, screenYpixels/2);

    % ---- 指导语 ----
    hasInsImg = isfile('ins1.jpg');
    if hasInsImg, insTex = Screen('MakeTexture', window, imread('ins1.jpg')); end
    Screen('FillRect', window, bgColor);
    if hasInsImg
        Screen('DrawTexture', window, insTex);
    else
        Screen('TextSize', window, 28);
        DrawFormattedText(window, ...
            '判断杆/帽朝向对应帧\n\nW = prev frame    S = next frame    SPACE = confirm\n\nPress SPACE to start.', ...
            'center', 'center', [255, 255, 255]);
    end
    Screen('Flip', window); KbWait([], 2); WaitSecs(0.5);

    % ---- 加载纹理 ----
    stimFolder = fullfile('Pic', params.rotType, params.lightDir, params.shadowType, params.angleStr);
    allStimTexs = zeros(1, params.totalFrames);
    for f = 1:params.totalFrames
        imgPath = fullfile(stimFolder, [sprintf('%0*d', params.imgDigits, f), '.', params.imgExt]);
        if ~isfile(imgPath), error('刺激图片缺失: %s', imgPath); end
        allStimTexs(f) = Screen('MakeTexture', window, imread(imgPath));
    end

    maskPath = fullfile('Pic', 'masks', params.rotType, params.lightDir, ...
                        params.shadowType, params.angleStr, 'mask.png');
    if ~isfile(maskPath), error('掩蔽图片缺失: %s', maskPath); end
    maskTex = Screen('MakeTexture', window, imread(maskPath));

    objFolder = fullfile('Pic', params.rotType, params.lightDir, ...
                         params.shadowType, '0', 'Object');
    objTexs = cell(1, params.totalFrames);
    for f = 1:params.totalFrames
        imgPath = fullfile(objFolder, [sprintf('%0*d', params.imgDigits, f), '.', params.imgExt]);
        if ~isfile(imgPath), error('Object缺失: %s', imgPath); end
        objTexs{f} = Screen('MakeTexture', window, imread(imgPath));
    end

    % ---- 主循环 ----
    respObjFrameArr = NaN(1, params.nTotalTrials);
    rtObjArr = NaN(1, params.nTotalTrials);
    speedStepArr = NaN(1, params.nTotalTrials);
    startFrameArr = NaN(1, params.nTotalTrials); endFrameArr = NaN(1, params.nTotalTrials);

    for t = 1:params.nTotalTrials
        speedStep = speedList(t); startF = startFrames(t); endF = endFrames(t);

        if speedStep == 0
            frameSeq = startF * ones(1, params.nFrames);
        else
            frameSeq = startF : speedStep : endF;
        end
        stimTexs = allStimTexs(frameSeq);

        Screen('FillRect', window, bgColor);
        Screen('TextSize', window, 24);
        DrawFormattedText(window, '+', 'center', 'center', [255, 255, 255]);
        vbl = Screen('Flip', window);

        for fIdx = 1:params.nFrames
            Screen('FillRect', window, bgColor);
            Screen('DrawTexture', window, stimTexs(fIdx), [], dstRect);
            if fIdx == 1, vbl = Screen('Flip', window, vbl + params.fixDur);
            else, vbl = Screen('Flip', window, vbl + params.frameInterval - 0.5 * ifi); end
        end

        maskEndTime = vbl + params.maskDuration;
        while 1
            Screen('FillRect', window, bgColor);
            Screen('DrawTexture', window, maskTex, [], dstRect);
            vbl = Screen('Flip', window, vbl + 0.5 * ifi);
            if vbl >= maskEndTime - 0.5 * ifi, break; end
        end

        KbReleaseWait; while KbCheck; end

        % ======== 阶段: Object 浏览（只判断物体朝向）========
        [respObjFrame, rtObj] = browseImages(window, objTexs, dstRect, ...
            bgColor, params.browseInitialFrame, params.browseCooldown);
        Screen('FillRect', window, bgColor); Screen('Flip', window);
        waitSpaceRelease(params.stageGap);

        respObjFrameArr(t) = respObjFrame;
        rtObjArr(t) = rtObj;
        speedStepArr(t) = speedStep; startFrameArr(t) = startF; endFrameArr(t) = endF;

        fprintf('Trial %2d/20 | spd=%d(%s) | start=%d end=%d | obj=%d\n', ...
            t, speedStep, params.speedLabels{speedStep+1}, startF, endF, respObjFrame);

        Screen('FillRect', window, bgColor); Screen('Flip', window);
        WaitSecs(params.itiDur);

        [~, ~, keyCode] = KbCheck;
        if keyCode(KbName('ESCAPE')), fprintf('中断于 Trial %d\n', t); break; end
    end

    % ---- 反馈（仅物体朝向误差）----
    nCompleted = sum(~isnan(respObjFrameArr));
    objErr = abs(respObjFrameArr(1:nCompleted) - endFrameArr(1:nCompleted));
    meanErr = mean(objErr);

    fprintf('\n===== Practice: %.1f frames mean error (n=%d) =====\n', meanErr, nCompleted);

    Screen('FillRect', window, bgColor);
    Screen('TextSize', window, 72);
    DrawFormattedText(window, sprintf('%.1f', meanErr), 'center', 'center', [255, 255, 255]);
    Screen('Flip', window); KbWait([], 2); WaitSecs(0.5);

    for t = 1:nCompleted
        results(t).trialNum = t; results(t).speedStep = speedStepArr(t);
        results(t).startFrame = startFrameArr(t); results(t).endFrame = endFrameArr(t);
        results(t).respObjFrame = respObjFrameArr(t); results(t).rtObj = rtObjArr(t);
    end
    save(dataFileName, 'results', 'params');
    fprintf('Practice data saved: %s\n', dataFileName);

    for f = 1:params.totalFrames
        Screen('Close', objTexs{f});
    end
    Screen('Close', allStimTexs);
    if hasInsImg, Screen('Close', insTex); end
    ListenChar(0); ShowCursor(window); Screen('CloseAll');
    disp('Practice finished.');
end

function [selectedFrame, rt] = browseImages(window, allTexs, dstRect, bgColor, initialFrame, cooldown)
    currentFrame = initialFrame; tStart = GetSecs; confirmed = false;
    prevSpace = 0; lastKeyTime = GetSecs;
    while ~confirmed
        [~, ~, keyCode] = KbCheck; now = GetSecs;
        if keyCode(KbName('W')) && (now - lastKeyTime > cooldown)
            currentFrame = max(1, currentFrame - 1); lastKeyTime = now; end
        if keyCode(KbName('S')) && (now - lastKeyTime > cooldown)
            currentFrame = min(60, currentFrame + 1); lastKeyTime = now; end
        spaceNow = keyCode(KbName('space'));
        if spaceNow && ~prevSpace, confirmed = true; rt = GetSecs - tStart; end
        prevSpace = spaceNow;
        if keyCode(KbName('ESCAPE')), rt = GetSecs - tStart; selectedFrame = currentFrame; return; end
        Screen('FillRect', window, bgColor);
        Screen('DrawTexture', window, allTexs{currentFrame}, [], dstRect);
        Screen('Flip', window);
    end
    selectedFrame = currentFrame;
end

function waitSpaceRelease(delaySec)
    while 1
        [~, ~, keyCode] = KbCheck;
        if ~keyCode(KbName('space')), break; end
    end
    if delaySec > 0, WaitSecs(delaySec); end
end