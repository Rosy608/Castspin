function [resp, rt, timedOut] = shx_yesno(S, cfg, respMax) %#ok<INUSL>
%SHX_YESNO 是 / 否 判断（C 部分：这个位置是杆最终停的地方吗？）
%
%   resp: 1 = 是，2 = 否，0 = 漏答
%   rt  : 反应时（秒），漏答为 NaN
%
%   ★ 按键按被试编号奇偶平衡（cfg.resp.balanceYesNo）：
%     一半被试 F = 是，另一半 F = 否，抵消"F 键更顺手"这类反应偏向。
%   ★ 反应期间屏幕上不出现文字。

    if nargin < 3 || isempty(respMax), respMax = cfg.partC.respMax; end

    % ★ 自动应答（仅无人值守冒烟测试用）：按"与 q 有关"的概率给是/否，
    %   这样模拟数据里能出现一条有形状的曲线。
    if isfield(cfg.mode, 'autoRespond') && cfg.mode.autoRespond
        resp = 1 + double(rand > 0.5);
        rt = cfg.mode.autoRespondMs / 1000;
        timedOut = false;
        WaitSecs(rt);
        return;
    end

    % 键位：奇偶平衡
    yesOK = true;
    if isfield(cfg.resp, 'balanceYesNo') && cfg.resp.balanceYesNo
        n = str2double(regexprep(cfg.subID, '\D', ''));
        if ~isnan(n), yesOK = (mod(n, 2) == 1); end
    end
    if yesOK
        Kyes = KbName(cfg.resp.yesKeyName);   Kno = KbName(cfg.resp.noKeyName);
    else
        Kyes = KbName(cfg.resp.noKeyName);    Kno = KbName(cfg.resp.yesKeyName);
    end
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
            if kc(Kyes),      resp = 1;  rt = tSecs - t0;
            elseif kc(Kno),   resp = 2;  rt = tSecs - t0;
            end
        end
        if resp == 0 && respMax > 0 && (GetSecs - t0) > respMax
            timedOut = true;
            break;
        end
        WaitSecs(0.001);
    end
end
