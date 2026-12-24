function Exp_dynamic_80()
    % 动态阴影不一致的感知阈限测量实验
    clearvars; clc;
    
    % --- 1. 输入被试信息 ---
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
    dataFileName = fullfile(resDir, sprintf('sub%s_dynamic_80_results.mat', subID));
    
    % --- 2. PTB 初始化与屏幕设置 ---
    PsychDefaultSetup(2);
    Screen('Preference', 'SkipSyncTests', 1);
    Screen('Preference', 'VisualDebugLevel', 0);
    Screen('Preference', 'SuppressAllWarnings', 1);
    screenNumber = max(Screen('Screens'));
    
    % 严格按照您的要求定义颜色 RGB
    bg_grey = [128, 128, 128];   % 灰色背景
    fix_white = [255, 255, 255]; % 白色注视点与文字
    
    % 打开窗口，显式指定初始背景为灰色
    [window, windowRect] = Screen('OpenWindow', screenNumber, bg_grey);
    [screenXpixels, screenYpixels] = Screen('WindowSize', window);
    % 自动匹配刺激材料背景渐变
    bgGradTex = createVertGradientBg(window, 'RB/RL/Y/0/0030.png');
    ifi = Screen('GetFlipInterval', window); 
    
    % 强制设置通用字体与透明度混合（防止中文字体缺失和阴影不透明）
    Screen('TextFont', window, 'Arial');
    Screen('BlendFunction', window, 'GL_SRC_ALPHA', 'GL_ONE_MINUS_SRC_ALPHA');
    
    HideCursor;
    
    % --- 3. 实验参数与因子设计 ---
    rotTypes = {'RB', 'RF', 'LB', 'LF'};
    lightTypes = {'RL', 'LL'}; 
    shadowTypes = {'Y', 'N'};
    angles = {'0', '15', '30', '45', '60', '75', '90'};
    
    baseConditions = [];
    for r = 1:length(rotTypes)
        for l = 1:length(lightTypes)
            for s = 1:length(shadowTypes)
                for a = 1:length(angles)
                    baseConditions = [baseConditions; struct('rot', rotTypes{r}, 'light', lightTypes{l}, 'shadow', shadowTypes{s}, 'angle', angles{a})];
                end
            end
        end
    end
    
    nRepeats = 3;
    allTrials = repmat(baseConditions, nRepeats, 1);
    nTotalTrials = length(allTrials);
    nBlocks = 3;
    trialsPerBlock = nTotalTrials / nBlocks;
    
    % 随机打乱
    shuffledIdx = randperm(nTotalTrials);
    allTrials = allTrials(shuffledIdx);
    
    results = struct('trialNum', {}, 'blockNum', {}, 'rot', {}, 'light', {}, 'shadow', {}, 'angle', {}, 'resp', {}, 'rt', {}, 'correct', {});
    
    % --- 4. 预加载公共界面图片 ---
    insTex = Screen('MakeTexture', window, imread('ins1.jpg'));
    restTex = Screen('MakeTexture', window, imread('rest.jpg'));
    endTex = Screen('MakeTexture', window, imread('end.jpg'));
    
    targetSize = 400;
    dstRect = CenterRectOnPointd([0 0 targetSize targetSize], screenXpixels/2, screenYpixels/2);
    
    % --- 5. 实验流程控制 ---
    
    % 5.1 呈现指导语（确保背景为灰色）
    Screen('DrawTexture', window, bgGradTex);
    Screen('DrawTexture', window, insTex);
    Screen('Flip', window);
    KbWait([], 2); WaitSecs(0.5);
    
    globalTrialCounter = 0;
    
    for b = 1:nBlocks
        for t = 1:trialsPerBlock
            globalTrialCounter = globalTrialCounter + 1;
            currTrial = allTrials(globalTrialCounter);
            
            % 构建当前刺激路径
            stimFolderPath = fullfile(currTrial.rot, currTrial.light, currTrial.shadow, currTrial.angle);
            frameIndices = round(linspace(1, 60, 8)); 
            
            stimTexs = zeros(1, 8);
            for f = 1:8
                imgNum = sprintf('%04d', frameIndices(f));
                imgPath = fullfile(stimFolderPath, [imgNum, '.png']);
                stimTexs(f) = Screen('MakeTexture', window, imread(imgPath));
            end
            
            maskPath = fullfile('masks', stimFolderPath, 'mask.png');
            maskTex = Screen('MakeTexture', window, imread(maskPath));
            
            % --- 单试次时序开始 ---
            
            % Step 1: 注视点 (500ms) -> 每次Flip前都必须FillRect刷成灰色！
            Screen('DrawTexture', window, bgGradTex); 
            Screen('TextSize', window, 24);
            DrawFormattedText(window, '+', 'center', 'center', fix_white);
            vbl = Screen('Flip', window);
            
            % Step 2: 动态刺激呈现 (80ms)
            framesToPlay = 8; 
            for f = 1:framesToPlay
                Screen('DrawTexture', window, bgGradTex); % 保持背景为灰色
                Screen('DrawTexture', window, stimTexs(f), [], dstRect);
                if f == 1
                    vbl = Screen('Flip', window, vbl + 0.5); 
                else
                    vbl = Screen('Flip', window, vbl + 0.5 * ifi); 
                end
            end
            
            % Step 3: 掩蔽刺激呈现 (200ms)                              % === MODIFIED: 注释更新 ===
            Screen('DrawTexture', window, bgGradTex);
            Screen('DrawTexture', window, maskTex, [], dstRect);
            vbl = Screen('Flip', window, vbl + 0.5 * ifi); 
            
            Screen('Close', stimTexs);
            Screen('Close', maskTex);
            
            % Step 4: 提示语 —— 掩蔽200ms后出现                        % === MODIFIED: 注释更新 ===
            Screen('DrawTexture', window, bgGradTex);
            Screen('TextSize', window, 30);
            DrawFormattedText(window, double('光源来自左侧还是右侧？\n\n[F]键 : 左侧      [J]键 : 右侧'), 'center', 'center', fix_white);
            vbl = Screen('Flip', window, vbl + 0.2);                   % === MODIFIED: 原为 vbl + 8 * ifi ===
            
            % === MODIFIED: 清除刺激/掩蔽期间积累的按键缓冲 ===
            KbReleaseWait;
            while KbCheck; end
            % ===============================================
            
            respStartTime = GetSecs;
            pressed = 0; resp = '';
            
            while ~pressed
                [keyIsDown, secs, keyCode] = KbCheck;
                if keyIsDown
                    if keyCode(KbName('f'))
                        resp = 'L'; pressed = 1;
                    elseif keyCode(KbName('j'))
                        resp = 'R'; pressed = 1;
                    elseif keyCode(KbName('ESCAPE'))
                        error('用户中止实验');
                    end
                end
            end
            rt = secs - respStartTime;
            
            correct = 0;
            if (strcmp(currTrial.light, 'LL') && strcmp(resp, 'L')) || ...
               (strcmp(currTrial.light, 'RL') && strcmp(resp, 'R'))
                correct = 1;
            end
            
            results(globalTrialCounter).trialNum = globalTrialCounter;
            results(globalTrialCounter).blockNum = b;
            results(globalTrialCounter).rot = currTrial.rot;
            results(globalTrialCounter).light = currTrial.light;
            results(globalTrialCounter).shadow = currTrial.shadow;
            results(globalTrialCounter).angle = currTrial.angle;
            results(globalTrialCounter).resp = resp;
            results(globalTrialCounter).rt = rt;
            results(globalTrialCounter).correct = correct;
            
            % Step 5: 空屏间隔 (500ms)
            Screen('DrawTexture', window, bgGradTex);
            vbl = Screen('Flip', window);
            WaitSecs(0.5);
        end
        
        % Block 休息（60 秒倒计时）
        if b < nBlocks
            restSecs  = 60;
            restStart = GetSecs;
            remaining = restSecs;

            while remaining > 0
                % 休息界面 + 倒计时覆盖
                Screen('DrawTexture', window, bgGradTex);
                Screen('DrawTexture', window, restTex);

                % 半透明黑条保证文字可读
                barH   = 80;
                barTop = screenYpixels * 0.82;
                Screen('FillRect', window, [0 0 0 160], ...
                       [0, barTop, screenXpixels, barTop + barH]);

                % 大号倒计时数字
                Screen('TextSize', window, 52);
                DrawFormattedText(window, ...
                    double(sprintf('%d', remaining)), ...
                    'center', barTop + 10, fix_white);

                % 小字说明
                Screen('TextSize', window, 24);
                DrawFormattedText(window, ...
                    double('秒后自动继续'), ...
                    'center', barTop + 55, fix_white);

                Screen('Flip', window);

                elapsed   = GetSecs - restStart;
                remaining = restSecs - floor(elapsed);
                WaitSecs(0.05);
            end

            % 倒计时归零 → 等待按键
            Screen('DrawTexture', window, bgGradTex);
            Screen('DrawTexture', window, restTex);
            Screen('FillRect', window, [0 0 0 160], ...
                   [0, barTop, screenXpixels, barTop + barH]);
            Screen('TextSize', window, 30);
            DrawFormattedText(window, ...
                double('休息结束，按空格键继续实验'), ...
                'center', barTop + 25, fix_white);
            Screen('Flip', window);
            KbWait([], 2);
            WaitSecs(0.5);
        end
    end
    
    % --- 6. 实验结束 ---
    Screen('DrawTexture', window, bgGradTex);
    Screen('DrawTexture', window, endTex);
    Screen('Flip', window);
    WaitSecs(2.0);
    
    save(dataFileName, 'results');
    Screen('Close', bgGradTex);
    Screen('CloseAll');
    ShowCursor;
    disp('动态实验完成，数据已成功保存。');
end