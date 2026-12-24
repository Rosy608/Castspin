function [resp, rt, timedOut] = shx_getresp(S, cfg, K, respMax) %#ok<INUSL>
%SHX_GETRESP 二选一按键响应 + 反应时。
%
%   resp: 1 = 顺时针 (CW)，2 = 逆时针 (CCW)，0 = 漏答
%   rt:   反应时（秒），漏答为 NaN
%   timedOut: 是否超时
%
%   ★ 期间保持屏幕上已有的画面不动（不 Flip 新内容），只读键盘。

    if nargin < 4 || isempty(respMax), respMax = cfg.probe.respMax; end

    % ★ 自动应答（仅无人值守冒烟测试用）：不读键盘，交替返回顺时针/逆时针
    if isfield(cfg.mode, 'autoRespond') && cfg.mode.autoRespond
        persistent AUTOCNT
        if isempty(AUTOCNT), AUTOCNT = 0; end
        AUTOCNT = AUTOCNT + 1;
        resp = 1 + mod(AUTOCNT, 2);
        rt = cfg.mode.autoRespondMs / 1000;
        timedOut = false;
        WaitSecs(rt);
        return;
    end

    KbReleaseWait;
    resp = 0; rt = NaN; timedOut = false;
    t0 = GetSecs;
    while resp == 0
        [kd, tSecs, kc] = KbCheck;
        if kd
            if kc(KbName(cfg.resp.allowQuit))
                error('ShadowExp:Aborted', '被试按下了 %s，实验中断。', cfg.resp.allowQuit);
            end
            if kc(K.cwKey),  resp = 1; rt = tSecs - t0;
            elseif kc(K.ccwKey), resp = 2; rt = tSecs - t0;
            end
        end
        if resp == 0 && respMax > 0 && (GetSecs - t0) > respMax
            timedOut = true;
            break;
        end
        WaitSecs(0.001);
    end
end
