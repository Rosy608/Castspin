function dynamic_practice()
    % 动态阴影不一致感知阈限测量 - 练习程序（精简版）
    % 材料：仅使用 shadow=Y, angle=0（XX_XX_Y_0）
    clearvars; clc;
    
    % --- 1. PTB 初始化与屏幕设置 ---
    PsychDefaultSetup(2);
    Screen('Preference', 'SkipSyncTests', 1); 
    screenNumber = max(Screen('Screens'));
    
    bg_grey = [128, 128, 128];   
    fix_white = [255, 255, 255]; 
    green_correct = [0, 200, 0];   
    red_incorrect = [200, 0, 0];   
    
    [window, windowRect] = Screen('OpenWindow', screenNumber, bg_grey);
    [screenXpixels, screenYpixels] = Screen('WindowSize', window);
    ifi = Screen('GetFlipInterval', window); 
    
    Screen('TextFont', window, 'Arial');
    Screen('BlendFunction', window, 'GL_SRC_ALPHA', 'GL_ONE_MINUS_SRC_ALPHA');
    HideCursor;
    
    % --- 2. 实验参数与因子设计（仅 Y / 0）---
    rotTypes = {'RB', 'RF', 'LB', 'LF'};
    lightTypes = {'RL', 'LL'}; 
    shadowTypes = {'Y'};
    angles = {'0'};
    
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
    
    nPracticeTrials = 15;
    nBase = length(baseConditions);
    shuffledIdx = randi(nBase, [1, nPracticeTrials]);
    practiceTrials = baseConditions(shuffledIdx);
    
    correctCount = 0;
    
    % 预计算 200ms 对应的帧数
    maskFrames = round(0.2 / ifi);
    
    % --- 3. 预加载公共界面图片 ---
    insTex = Screen('MakeTexture', window, imread('ins1.jpg'));
    
    targetSize = 400;
    dstRect = CenterRectOnPointd([0 0 targetSize targetSize], screenXpixels/2, screenYpixels/2);
    
    % --- 4. 练习流程控制 ---
    Screen('FillRect', window, bg_grey);
    Screen('DrawTexture', window, insTex);
    Screen('Flip', window);
    KbWait([], 2); WaitSecs(0.5);
    
    for t = 1:nPracticeTrials
        currTrial = practiceTrials(t);
        
        stimFolderPath = fullfile(currTrial.rot, currTrial.light, currTrial.shadow, currTrial.angle);
        frameIndices = round(linspace(1, 60, 20)); 
        
        stimTexs = zeros(1, 20);
        for f = 1:20
            imgNum = sprintf('%04d', frameIndices(f));
            imgPath = fullfile(stimFolderPath, [imgNum, '.png']);
            stimTexs(f) = Screen('MakeTexture', window, imread(imgPath));
        end
        
        maskPath = fullfile('masks', stimFolderPath, 'mask.png');
        maskTex = Screen('MakeTexture', window, imread(maskPath));
        
        % Step 1: 注视点 (500ms)
        Screen('FillRect', window, bg_grey); 
        Screen('TextSize', window, 24);
        DrawFormattedText(window, '+', 'center', 'center', fix_white);
        vbl = Screen('Flip', window);
        
        % Step 2: 动态刺激呈现 (200ms, 20帧)
        framesToPlay = 20; 
        for f = 1:framesToPlay
            Screen('FillRect', window, bg_grey);
            Screen('DrawTexture', window, stimTexs(f), [], dstRect);
            if f == 1
                vbl = Screen('Flip', window, vbl + 0.5); 
            else
                vbl = Screen('Flip', window, vbl + ifi); 
            end
        end
        
        % Step 3: 掩蔽刺激 (200ms)
        Screen('FillRect', window, bg_grey);
        Screen('DrawTexture', window, maskTex, [], dstRect);
        vbl = Screen('Flip', window, vbl + maskFrames * ifi); 
        
        Screen('Close', stimTexs);
        Screen('Close', maskTex);
        
        % Step 4: 提示语与反应收集
        Screen('FillRect', window, bg_grey);
        Screen('TextSize', window, 30);
        DrawFormattedText(window, double('光源来自左侧还是右侧？\n\n[F]键 : 左侧      [J]键 : 右侧'), 'center', 'center', fix_white);
        vbl = Screen('Flip', window, vbl + maskFrames * ifi); 
        
        pressed = 0; resp = '';
        while ~pressed
            [keyIsDown, ~, keyCode] = KbCheck;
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
        
        correct = 0;
        if (strcmp(currTrial.light, 'LL') && strcmp(resp, 'L')) || ...
           (strcmp(currTrial.light, 'RL') && strcmp(resp, 'R'))
            correct = 1;
            correctCount = correctCount + 1;
        end
        
        % 即时反馈 (500ms)
        Screen('FillRect', window, bg_grey);
        Screen('TextSize', window, 40);
        if correct
            DrawFormattedText(window, double('正确'), 'center', 'center', green_correct);
        else
            DrawFormattedText(window, double('错误'), 'center', 'center', red_incorrect);
        end
        Screen('Flip', window);
        WaitSecs(0.5);
        
        % Step 5: 空屏间隔 (500ms)
        Screen('FillRect', window, bg_grey);
        vbl = Screen('Flip', window);
        WaitSecs(0.5);
    end
    
    % --- 5. 练习结束提示与正确率反馈 ---
    accPercent = (correctCount / nPracticeTrials) * 100;
    feedbackStr = sprintf('练习结束！\n\n您的正确率为: %d / %d (%.1f%%)\n\n请呼叫主试开始正式实验。', ...
                          correctCount, nPracticeTrials, accPercent);
    
    Screen('FillRect', window, bg_grey);
    Screen('TextSize', window, 30);
    DrawFormattedText(window, double(feedbackStr), 'center', 'center', fix_white);
    Screen('Flip', window);
    KbWait([], 2);
    
    Screen('CloseAll');
    ShowCursor;
end