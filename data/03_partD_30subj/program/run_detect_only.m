function run_detect_only(subID, varargin)
%RUN_DETECT_ONLY 单独运行「失配察觉任务」——补做 / 预试用
%
%   只跑主任务最后那个小觉察任务，完全不碰指导语、练习和正式主任务。
%   与 run_exp2(subID,'detectOnly',true,...) 完全等价，只是不用记参数。
%
%   什么时候用
%     1) 某个被试漏做了这一部分，单独把他叫回来补做。
%        数据存成 data/partD_detect/partD_detect_<被试>.mat；
%        若该被试已有同名文件（重跑/再次补做），会自动改存成
%        partD_detect_<被试>_<时间戳>.mat，【绝不覆盖】旧数据。
%        分析脚本会自动取最新那份。
%     2) 上被试之前先单独看看这个任务的画面、时长、按键是否正常，
%        不必熬完整个 40 分钟。
%
%   用法
%     run_detect_only('001')                        % 完整 80 次，约 4 分钟
%     run_detect_only('001', 'detectPerLevel', 10)  % 每档 10 次，共 40（快速看画面）
%     run_detect_only('T01', 'smoke', true)         % 自动自检，8 次，无人值守
%     run_detect_only                               % 不给编号 -> 交互式输入
%
%   试次构成：Δ = 0 / 5 / 10 / 20 度，每档 detectPerLevel 次（默认 20）
%   反应：问「这个影子是这个物体投下的吗？」  f = 是，j = 否
%
%   跑完自动调用 anx_partD_detect，打印逐档「否」比例、d′ 与 50% 阈限。

    if nargin < 1, subID = []; end

    fprintf('\n');
    fprintf('================================================================\n');
    fprintf('  单独运行：失配觉察任务（补做 / 预试）\n');
    fprintf('  不含主任务；结束后只保存 partD_detect 数据\n');
    fprintf('================================================================\n');

    run_exp2(subID, 'detectOnly', true, varargin{:});
end
