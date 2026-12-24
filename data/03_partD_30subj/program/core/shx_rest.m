function shx_rest(S, cfg, secs)
%SHX_REST 区组间休息：先休息 secs 秒（倒计时），时间到后【必须按键】才继续。
%
%   ★ 不会自动继续 —— 被试自己决定什么时候接着做。
%   ★ 屏幕上【不显示任何实验内容】，只有中性的休息提示与倒计时，
%     避免被试从休息页读到来龙去脉（被试就在屏幕前）。

    if nargin < 3 || isempty(secs), secs = cfg.n.restSecs; end
    if secs <= 0, return; end
    if isfield(cfg.mode, 'autoRespond') && cfg.mode.autoRespond, return; end

    Kquit = KbName(cfg.resp.allowQuit);

    % ---- 阶段一：静默休息 + 倒计时（期间可按任意键提前结束休息）----
    t0 = GetSecs;
    while true
        el = GetSecs - t0;
        if el >= secs, break; end
        shx_text(S, {sprintf('休息   %d', ceil(secs - el)), '', ...
                     '（休息结束后按任意键继续）'});
        [kd, ~, kc] = KbCheck;
        if kd && ~kc(Kquit), break; end
        WaitSecs(0.15);
    end

    % ---- 阶段二：休息时间到，等按键（不自动继续）----
    shx_text(S, {'休息结束', '', '准备好后按任意键继续'});
    shx_waitkey(cfg);
end
