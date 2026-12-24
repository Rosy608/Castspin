function A = partD_adjust(S, cfg, probeMap, shdLayer, trueStopFrame, isSmoke)
%PARTD_ADJUST 判断阶段：被试把半透明"幽灵杆"旋到他记得的最终朝向。
%
%   ★★ 角度用【连续值】累积，只在显示时取整成帧号。
%      为什么：shx_ang('cw2frame') 内部会 round 成整数帧（1 帧 = 1 度）。
%      如果每次按键后都从"取整后的帧号"重新算角度，那么每刷新 0.2~0.5 度的
%      增量会被反复舍掉，帧号永远不前进 —— 表现就是"按 f/j 完全没反应"。
%      正确做法：adjCw 一直保持连续，只有查表取图时才 round。
%
%   ★ 另加一条：按键的"按下瞬间"至少走 1 度，保证单击一定有可见反馈。
%
%   返回 A
%     .adjStartFrame  起始帧（记录用）
%     .adjFinalFrame  被试确认时显示的帧
%     .adjFinalCw     被试确认时的连续顺时针角度（度）—— 误差用它算，最精确
%     .adjErrDeg      估计偏差 = adjFinalCw - 真值 cw，顺时针为正
%     .adjTimeSec .nSteps .confirmed

    Kc = KbName(cfg.resp.adjCWKeyName);     % 顺时针
    Ka = KbName(cfg.resp.adjCCWKeyName);    % 逆时针
    Ko = KbName(cfg.resp.confirmKeyName);
    Ke = KbName(cfg.resp.allowQuit);

    nF = cfg.lib.nFrames;

    % ---- 起始角：真值 ± adjStartSpanDeg/2 内随机（防锚定）----
    trueCw = shx_ang('frame2cw', trueStopFrame, cfg);
    half   = cfg.partD.adjStartSpanDeg / 2;
    adjCw  = trueCw + (rand*2 - 1) * half;      % ★ 连续角度
    nfDisp     = dispFrame(adjCw, cfg);         % 当前显示帧（= 随机化后的起点）
    % ★ adjStartFrame 必须记【随机化后的起点】，不能记真值帧，
    %   否则事后无法从数据里判断随机化到底有没有生效。
    startFrame = nfDisp;
    adjFrame0  = nfDisp;

    % 防御下限：60Hz 下每刷新不足 0.5 度会非常迟钝（旧配置 12 度/秒就是这种）。
    % 给了下限后，即使 experiment_config 里忘了改，这个文件单独替换也能正常用。
    baseRate = max(cfg.partD.adjRateDegPerSec, 24);
    accel    = max(cfg.partD.adjAccelPerSec,   60);
    rateMax  = max(cfg.partD.adjRateMax,       120);
    holdSec  = 0;
    stepDeg  = baseRate * S.ifi;

    % ---- 无人值守冒烟：不进入交互循环 ----
    if nargin >= 6 && isSmoke
        mockCw = trueCw + (rand*2 - 1) * 8;
        A = struct('adjStartFrame', adjFrame0, 'adjFinalFrame', dispFrame(mockCw, cfg), ...
                   'trueFrame', dispFrame(trueCw, cfg), ...
                   'adjFinalCw', mockCw, ...
                   'adjErrDeg', shx_ang('sdiff', mockCw, trueCw), ...
                   'adjTimeSec', 1.0, 'nSteps', 4, 'confirmed', true);
        Screen('FillRect', S.win, S.bgGray);
        Screen('Flip', S.win);
        return;
    end

    KbReleaseWait;
    t0 = GetSecs;
    nSteps = 0;
    confirmed = false;
    wasDown = false;
    vbl = Screen('Flip', S.win);

    while ~confirmed
        [kd, ~, kc] = KbCheck;
        holding = false;

        if kd
            if kc(Ke)
                error('ShadowExp:Aborted', '被试按下了 %s，实验中断。', cfg.resp.allowQuit);
            end
            if kc(Ko)
                confirmed = true;
            else
                dCw = 0;
                if kc(Kc), dCw = dCw + stepDeg; holding = true; end
                if kc(Ka), dCw = dCw - stepDeg; holding = true; end

                % 按下瞬间至少走 1 度，避免点按"看不出反应"
                if holding && ~wasDown
                    dCw = sign(dCw) * max(abs(dCw), 1.0);
                end

                if dCw ~= 0
                    adjCw = adjCw + dCw;
                    nfNew = dispFrame(adjCw, cfg);
                    if nfNew ~= nfDisp
                        nSteps = nSteps + 1;
                        nfDisp = nfNew;
                    end
                end
            end
        end
        wasDown = kd && holding;

        if holding, holdSec = holdSec + S.ifi; else, holdSec = 0; end
        stepDeg = min(baseRate + accel * holdSec, rateMax) * S.ifi;

        % ---- 重画：影子（可选，固定）+ 幽灵探针（可调）----
        probeL = probeMap(nfDisp);
        if isempty(shdLayer)
            img = shx_compose(cfg, [], probeL, 1, cfg.partD.probeFade, S.bgGray);
        else
            img = shx_compose(cfg, shdLayer, probeL, 1, cfg.partD.probeFade, S.bgGray);
        end

        tex = Screen('MakeTexture', S.win, img);
        Screen('FillRect', S.win, S.bgGray);
        Screen('DrawTexture', S.win, tex, [], S.dstRect);
        vbl = Screen('Flip', S.win, vbl + 0.5*S.ifi);
        Screen('Close', tex);

        if cfg.partD.adjMaxSec > 0 && (GetSecs - t0) > cfg.partD.adjMaxSec
            shx_say(cfg, '  [partD] 达到调整时限 %.0f s，自动确认。', cfg.partD.adjMaxSec);
            break;
        end
    end

    % 误差用【连续角度】算，不受 1 度量化影响
    adjErr = shx_ang('sdiff', adjCw, trueCw);

    A = struct('adjStartFrame', startFrame, 'adjFinalFrame', nfDisp, ...
               'trueFrame', dispFrame(trueCw, cfg), ...
               'adjFinalCw', adjCw, ...
               'adjErrDeg', adjErr, 'adjTimeSec', GetSecs - t0, ...
               'nSteps', nSteps, 'confirmed', confirmed);

    Screen('FillRect', S.win, S.bgGray);
    Screen('Flip', S.win);
end

% ----------------------------------------------------------------------
function f = dispFrame(cw, cfg)
% 连续顺时针角度 -> 1..nFrames 的整数显示帧（与 shx_ang 的约定一致）
    f = mod(round(-cw / cfg.lib.degPerFrameSign), cfg.lib.nFrames) + 1;
end
