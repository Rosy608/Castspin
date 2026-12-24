function [S, co] = shx_setup(cfg, expName)
%SHX_SETUP 打开 PTB 窗口并做安全复位。
%
%   返回
%     S  : 含 win / ifi / screenRect / bgGray 等
%     co : onCleanup 对象 —— ★ 调用方必须接住它，否则出错时键盘不会复位：
%            [S, co] = shx_setup(cfg, 'partA');   %#ok<NASGU>

    shx_say(cfg, '\n========== %s ==========\n', expName);

    % ---- 安全复位：清掉上次崩溃残留的键盘独占 / 残留窗口 ----
    ListenChar(0);
    try, Screen('CloseAll'); catch, end
    fprintf('已复位键盘与屏幕\n');

    % ★ 统一键名表。不加这一行，KbName('ESCAPE') / KbName('space') 会报
    %   "Key name not recognized"。必须在任何 KbName 调用之前执行。
    KbName('UnifyKeyNames');

    % ★ 刻意跳过 PTB 同步测试：同步测试失败时 PTB 会中止脚本，
    %   而 ListenChar 已生效 -> 键盘被独占、脚本半途死掉。
    %   代价：不能靠 PTB 自检校准时序，改用启动打印的 ifi + 逐帧时间戳事后核对。
    Screen('Preference', 'SkipSyncTests', cfg.screen.skipSync);
    Screen('Preference', 'VisualDebugLevel', 0);
    Screen('Preference', 'SuppressAllWarnings', 0);

    if cfg.screen.debugWindow
        [S.win, S.screenRect] = Screen('OpenWindow', 0, cfg.screen.bgGray, cfg.screen.debugRect);
        S.screenNumber = 0;
    else
        S.screenNumber = max(Screen('Screens'));
        [S.win, S.screenRect] = Screen('OpenWindow', S.screenNumber, cfg.screen.bgGray);
    end

    % ★ 把颜色范围显式钉死为 0-255 整数。
    %   不要用 WhiteIndex(screenNumber) 推断：对"屏幕号"它可能返回 1，
    %   于是 [194 192 194]*(1/255) 被当成 0-255 的值舍入成 1 -> 满屏黑。
    try
        Screen('ColorRange', S.win, 255, [], 1);
    catch ME
        warning('ShadowExp:ColorRange', '设置颜色范围失败（继续）: %s', ME.message);
    end

    [S.screenX, S.screenY] = Screen('WindowSize', S.win);
    S.ifi   = Screen('GetFlipInterval', S.win);
    S.fps   = 1 / S.ifi;
    S.bgGray = cfg.screen.bgGray;

    fprintf('显示器 %d | %dx%d | %.2f Hz | ifi %.3f ms\n', ...
        S.screenNumber, S.screenX, S.screenY, S.fps, S.ifi*1000);
    fprintf('WhiteIndex(window)=%g （0-255 时应为 255）\n', WhiteIndex(S.win));

    if abs(S.fps - 165) > 5
        warning('ShadowExp:Refresh', ...
            ['刷新率 %.1f Hz（先前实验机器为 165 Hz）。角速度不受影响（帧数由 ifi 推算），' ...
             '但运动平滑度变差。'], S.fps);
    end

    kb = GetKeyboardIndices;
    fprintf('键盘设备: %d 个\n', numel(kb));
    if isempty(kb)
        warning('ShadowExp:NoKeyboard', '未检测到键盘设备，KbCheck 可能收不到按键！');
    end

    Screen('TextFont', S.win, cfg.screen.textFont);
    Screen('TextSize', S.win, cfg.screen.textSize);
    Screen('BlendFunction', S.win, 'GL_SRC_ALPHA', 'GL_ONE_MINUS_SRC_ALPHA');
    HideCursor(S.win);

    % ★ ListenChar(1) 而非 (2)：后者会连命令窗口输出一起吞掉，
    %   出错时看不到任何报错，表现就是"卡住"。
    ListenChar(1);

    % ★ onCleanup：函数以任何方式退出（含抛错、Ctrl+C）都会执行 shx_cleanup，
    %   复位键盘与屏幕。必须由调用方用变量接住，否则立刻被回收。
    co = onCleanup(@() shx_cleanup());
end
