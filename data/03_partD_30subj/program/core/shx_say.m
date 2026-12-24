function shx_say(cfg, fmt, varargin)
%SHX_SAY 只在 cfg.mode.verboseConsole = true 时打印。
%
%   ★ 为什么要这个开关
%     被试就坐在屏幕前，MATLAB 的命令窗口他也看得见。
%     启动时把实验设计、方法、个体 PSE 数字一股脑打出来，等于把假设摊在被试面前。
%     所以：真实采集时关掉（默认 false），只有 test / dryRun / simulate 这类
%     调试运行才自动打开。
%
%   不影响任何数据与行为，只是控制台输出。

    if ~isfield(cfg, 'mode') || ~isfield(cfg.mode, 'verboseConsole'), return; end
    if ~cfg.mode.verboseConsole, return; end
    fprintf(fmt, varargin{:});
end
