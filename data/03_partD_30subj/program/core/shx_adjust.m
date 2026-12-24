function A = shx_adjust(S, cfg, L, refLayer, refFrame, adjKind)
%SHX_ADJUST 无极调整环节：让被试把目标层连续旋转到他认为正确的位置。
%
%   参数
%     refLayer : 参考层的【图层名称】，如 'obj' 或 'shdLL'（保持在 refFrame）
%     refFrame : 参考帧号（参考层停留在这一帧）
%     adjKind  : 'obj' | 'shd'  要调整的是哪一层
%
%   返回 A
%     .adjStartFrame .adjFinalFrame .adjErrDeg .adjTimeSec .nSteps .confirmed
%
%   ★ 调整量 adjErrDeg 的定义
%     adjErrDeg = cw(最终帧) - cw(参考帧)，单位 = 度，【顺时针为正】。
%     也就是说：被试觉得目标应该在参考位置的顺时针方向 +5 度，结果就是 +5。
%     这个量【直接就是】被试的估计偏差，不需要再拟合心理曲线。
%
%   ★ 连续旋转：按住调整键时每个刷新周期前进 rate*ifi 度；点按至少走 1 度。
%     全程用 Flip 控制，不用 WaitSecs 做动画。

    Kccw = KbName(cfg.resp.adjCCWKeyName);
    Kcw  = KbName(cfg.resp.adjCWKeyName);
    Kok  = KbName(cfg.resp.confirmKeyName);
    Kesc = KbName(cfg.resp.allowQuit);

    % ---- 起始角：落在参考角 ±(adjStartSpanDeg/2) 之内 ----
    span = 0;
    if isfield(cfg.partA, 'adjStartSpanDeg'), span = cfg.partA.adjStartSpanDeg; end
    if cfg.partA.adjStartRandom && span > 0
        half  = span / 2;
        refCw = shx_ang('frame2cw', refFrame, cfg);
        adjStart = shx_ang('cw2frame', refCw + (rand*2 - 1) * half, cfg);
    else
        adjStart = refFrame;      % 从参考角开始（或 span = 0）
    end
    adjFrame = adjStart;

    % ---- 参考层 + 可调层 ----
    if isempty(refLayer), refL = []; else, refL = shx_getlayer(L, refLayer, refFrame, cfg); end

    % ---- 旋转速度：按住时间越长越快（便于先粗调再细调）----
    baseRate = cfg.partA.adjRateDegPerSec;
    accel    = cfg.partA.adjAccelPerSec;
    rateMax  = cfg.partA.adjRateMax;
    holdSec  = 0;
    stepDeg  = baseRate * S.ifi;

    % ★ 自动应答（仅无人值守冒烟测试用）：不走交互循环，直接给一个模拟调整结果
    if isfield(cfg.mode, 'autoRespond') && cfg.mode.autoRespond
        targetCw = shx_ang('frame2cw', refFrame, cfg) + (rand * 2 - 1) * 10;
        adjFrame = shx_ang('cw2frame', targetCw, cfg);
        adjL = shx_getlayer(L, adjKind, adjFrame, cfg);
        if isempty(refL), img = shx_compose(cfg, [], adjL, 1, 1, S.bgGray);
        elseif strcmp(adjKind, 'obj'), img = shx_compose(cfg, refL, adjL, 1, 1, S.bgGray);
        else, img = shx_compose(cfg, adjL, refL, 1, 1, S.bgGray); end
        tex = Screen('MakeTexture', S.win, img);
        Screen('FillRect', S.win, S.bgGray);
        Screen('DrawTexture', S.win, tex, [], S.dstRect);
        Screen('Flip', S.win);
        Screen('Close', tex);
        WaitSecs(cfg.mode.autoRespondMs / 1000);
        A = struct('adjStartFrame', adjStart, 'adjFinalFrame', adjFrame, ...
                   'adjErrDeg', shx_ang('sdiff', targetCw, shx_ang('frame2cw', refFrame, cfg)), ...
                   'adjTimeSec', cfg.mode.autoRespondMs/1000, 'nSteps', 5, 'confirmed', true);
        return;
    end

    KbReleaseWait;
    t0 = GetSecs;
    nSteps = 0;
    confirmed = false;
    vbl = Screen('Flip', S.win);

    while ~confirmed
        [kd, ~, kc] = KbCheck;
        holding = false;
        if kd
            if kc(Kesc)
                error('ShadowExp:Aborted', '被试按下了 %s，实验中断。', cfg.resp.allowQuit);
            end
            if kc(Kok)
                confirmed = true;
            else
                dCw = 0;
                if kc(Kcw),  dCw = dCw + stepDeg; holding = true; end   % 顺时针 -> cw 增加
                if kc(Kccw), dCw = dCw - stepDeg; holding = true; end   % 逆时针 -> cw 减少
                if dCw ~= 0
                    curCw = shx_ang('frame2cw', adjFrame, cfg);
                    nf = shx_ang('cw2frame', curCw + dCw, cfg);
                    if nf ~= adjFrame, nSteps = nSteps + 1; end
                    adjFrame = nf;
                end
            end
        end

        % ---- 按住越久转得越快（先粗调后细调）；松手立刻回到基准速度 ----
        if holding
            holdSec = holdSec + S.ifi;
        else
            holdSec = 0;
        end
        stepDeg = min(baseRate + accel * holdSec, rateMax) * S.ifi;

        % ---- 重画（★ 试次中不呈现任何文字，按键说明只在指导语里给）----
        adjL = shx_getlayer(L, adjKind, adjFrame, cfg);
        if strcmp(adjKind, 'obj')
            img = shx_compose(cfg, refL, adjL, 1, 1, S.bgGray);   % 参考=影子，可调=物体
        else
            img = shx_compose(cfg, adjL, refL, 1, 1, S.bgGray);   % 参考=物体，可调=影子
        end
        tex = Screen('MakeTexture', S.win, img);
        Screen('FillRect', S.win, S.bgGray);
        Screen('DrawTexture', S.win, tex, [], S.dstRect);
        vbl = Screen('Flip', S.win, vbl + 0.5*S.ifi);
        Screen('Close', tex);

        if cfg.partA.adjMaxSec > 0 && (GetSecs - t0) > cfg.partA.adjMaxSec
            fprintf('  [adjust] 达到调整时限 %.0f s，自动确认。\n', cfg.partA.adjMaxSec);
            break;
        end
    end

    adjErr = shx_ang('sdiff', shx_ang('frame2cw', adjFrame, cfg), ...
                             shx_ang('frame2cw', refFrame, cfg));

    A = struct('adjStartFrame', adjStart, 'adjFinalFrame', adjFrame, ...
               'adjErrDeg', adjErr, 'adjTimeSec', GetSecs - t0, ...
               'nSteps', nSteps, 'confirmed', confirmed);

    % ---- 收尾：短暂显示确认 ----
    Screen('FillRect', S.win, S.bgGray);
    Screen('Flip', S.win);
end
