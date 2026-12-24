function partD_rest(S, cfg, secs)
%PARTD_REST 区组间休息：固定 secs 秒，期间按键无效；时间到后才等按键继续。
%
%   为什么不用 core/shx_rest
%     shx_rest 在倒计时里一旦检测到"任意键"就提前结束休息。而被试刚按完确认键，
%     手指常常还压在键上（或按键释放事件尚未到达），休息会被瞬间跳过 ——
%     表现就是"一闪就过去了/根本没有休息时间"。
%     这里改成：先等所有键松开 -> 倒计时期间只响应 ESC -> 时间到后才等按键。
%
%   屏幕上：中文倒计时 + 底部进度条。进度条不依赖字体，字体出问题时也能看出进度。

    if nargin < 3 || isempty(secs), secs = cfg.partD.restSecs; end
    if secs <= 0, return; end
    if isfield(cfg.mode, 'autoRespond') && cfg.mode.autoRespond, return; end

    Kquit = KbName(cfg.resp.allowQuit);

    % ★ 关键：等上一试次的按键完全松开
    KbReleaseWait;

    % 中文用雅黑，避免落到不含中文字形的字体上
    try
        Screen('TextFont', S.win, 'Microsoft YaHei');
        Screen('TextSize', S.win, round(S.screenY * 0.035));
    catch
        % 字体设置失败就沿用原来的
    end

    % 进度条几何（循环外算一次即可）
    bw = round(S.screenX * 0.42);
    bh = round(S.screenY * 0.018);
    bx = round((S.screenX - bw) / 2);
    by = round(S.screenY * 0.72);

    t0 = GetSecs;
    while true
        el = GetSecs - t0;
        if el >= secs, break; end
        remS = max(0, secs - el);

        % ★ 每一帧都必须【完整重画】。
        %   之前只在倒计时数字变化时才画文字，但每帧都有 FillRect 清屏 ——
        %   数字不变的那些帧文字被清掉、只剩进度条，于是文字以约 20 Hz 频闪。
        Screen('FillRect', S.win, S.bgGray);

        DrawFormattedText(S.win, sprintf('休息   %d 秒', ceil(remS)), ...
            'center', S.screenY/2 - S.screenY*0.08, [0 0 0]);
        DrawFormattedText(S.win, '休息结束后按任意键继续', ...
            'center', S.screenY/2 + S.screenY*0.02, [60 60 60]);

        Screen('FrameRect', S.win, [120 120 120], [bx by bx+bw by+bh], 3);
        frac = remS / secs;
        if frac > 0
            Screen('FillRect', S.win, [90 90 90], ...
                [bx by bx + round(bw*frac) by+bh]);
        end

        Screen('Flip', S.win);

        [kd, ~, kc] = KbCheck;
        if kd && kc(Kquit)
            error('ShadowExp:Aborted', '被试按下了 %s，实验中断。', cfg.resp.allowQuit);
        end
        WaitSecs(0.05);
    end

    % ---- 时间到：等按键继续 ----
    shx_text(S, {'休息结束', '', '准备好后按任意键继续'});
    KbReleaseWait;
    shx_waitkey(cfg);
end
