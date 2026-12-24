function upDays = shx_preflight(cfg, maxDays)
%SHX_PREFLIGHT 开跑前的环境自检：Windows 连续运行时长。
%
%   为什么必须有这一步
%     Psychtoolbox 在 Windows 连续运行超过约 48 天后，会【拒绝执行任何计时函数】：
%       "Maximum allowable uptime for Windows exceeded. Please reboot your system."
%     触发点是 Screen('Computer')，它被 ListenChar 间接调用（IsWinVista），
%     而 ListenChar 在 shx_setup 的第 12 行。于是报错在 setup 阶段炸开、
%     重复几百次（2026-11-04 实测 499 组 PTB-ERROR），最后
%       "PTB-CRITICAL: Recursion stack underflow in module ! Brace for impact!"
%     一条数据都采不到，而且刷屏让人看不出真正原因。
%
%   ★ 这里不是"绕过"这条保护——它是对的。本范式依赖毫秒级时序
%     （500 ms 运动 / 200 ms 掩蔽 / 1200 ms 空屏 / 165 Hz 刷新），
%     运行时长过长时 Windows 计时不可靠，会静默污染数据。
%     所以这一步只是把"几百行英文 PTB 报错"换成"一行中文、可执行"的提示。
%
%   用法
%     shx_preflight(cfg);         % 默认阈值 45 天
%     shx_preflight(cfg, 44);     % 自定义阈值
%
%   出参
%     upDays  系统已连续运行天数；无法读取时为 NaN

    if nargin < 2 || isempty(maxDays), maxDays = 45; end

    upDays = NaN;
    try
        % .NET 的 TickCount64：自开机以来的毫秒数，long 型，不会回绕
        upDays = double(System.Environment.TickCount64) / 1000 / 86400;
    catch
        try
            % 退路：int32 版每 49.7 天回绕一次，取模还原
            upDays = mod(double(System.Environment.TickCount), 2^31) / 1000 / 86400;
        catch
            upDays = NaN;
        end
    end

    hasCfg = (nargin >= 1) && isstruct(cfg);

    if ~isfinite(upDays)
        if hasCfg
            shx_say(cfg, '[环境检查] 无法读取系统运行时长（非 Windows 或 .NET 不可用），跳过');
        end
        return
    end

    if upDays > maxDays
        error('ShadowExp:Uptime', ...
            ['\n========================================================\n' ...
             '  [环境检查未通过] 本机已连续运行 %.1f 天（阈值 %d 天）\n\n' ...
             '  Psychtoolbox 在 Windows 连续运行超过约 48 天后，会拒绝执行\n' ...
             '  任何计时函数（"Maximum allowable uptime ... exceeded"）。\n' ...
             '  原因是这种运行时长下 Windows 的计时不可靠——而本范式依赖\n' ...
             '  500 ms 运动 / 200 ms 掩蔽 / 1200 ms 空屏 / 165 Hz 刷新，\n' ...
             '  计时一旦漂移会静默污染数据。\n\n' ...
             '  ★ 请【重启实验机】后再开始实验。\n' ...
             '  （这不是程序 bug；重启后直接重跑即可，不需要改任何配置。）\n' ...
             '========================================================\n'], ...
             upDays, maxDays);
    end

    if hasCfg
        shx_say(cfg, '[环境检查] 系统已连续运行 %.1f 天（阈值 %d，PTB 上限约 48），正常', ...
            upDays, maxDays);
    end
end
