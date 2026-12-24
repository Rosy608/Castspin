function [resp, rt, timedOut] = shx_yn(S, cfg, respMax) %#ok<INUSL>
%SHX_YN B 部分的「合理 / 不合理」判定键。
%
%   resp: 1 = 合理，2 = 不合理，0 = 漏答
%   rt  : 反应时（秒），漏答为 NaN
%
%   ★ 与 shx_getresp 分开写，因为这里不是"顺时针/逆时针"的方位判断，
%     不参与按被试编号奇偶的左右翻转（翻转对方位判断才有意义）。
%   ★ 反应期间屏幕上【不出现任何文字】（与 A 部分一致），
%     按键含义只在指导语里交代。

    if nargin < 3 || isempty(respMax), respMax = cfg.partB.respMax; end

    % ★ 自动应答（仅无人值守冒烟测试用）：随机给"合理 / 不合理"。
    %   必须随机而不是交替 —— 交替会让两条阶梯各自只收到同一种反应、永远不反转，
    %   结果把试次一路跑满上限，测不出收敛行为。
    if isfield(cfg.mode, 'autoRespond') && cfg.mode.autoRespond
        resp = 1 + double(rand > 0.5);
        rt = cfg.mode.autoRespondMs / 1000;
        timedOut = false;
        WaitSecs(rt);
        return;
    end

    Kok   = KbName(cfg.resp.thrPlausibleKeyName);
    Kbad  = KbName(cfg.resp.thrImplausibleKeyName);
    Kquit = KbName(cfg.resp.allowQuit);

    KbReleaseWait;
    resp = 0;  rt = NaN;  timedOut = false;
    t0 = GetSecs;
    while resp == 0
        [kd, tSecs, kc] = KbCheck;
        if kd
            if kc(Kquit)
                error('ShadowExp:Aborted', '被试按下了 %s，实验中断。', cfg.resp.allowQuit);
            end
            if kc(Kok),       resp = 1;  rt = tSecs - t0;
            elseif kc(Kbad),  resp = 2;  rt = tSecs - t0;
            end
        end
        if resp == 0 && respMax > 0 && (GetSecs - t0) > respMax
            timedOut = true;
            break;
        end
        WaitSecs(0.001);
    end
end
