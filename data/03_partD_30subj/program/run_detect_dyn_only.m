function run_detect_dyn_only(subID, varargin)
%RUN_DETECT_DYN_ONLY 单独运行【动态版】失配觉察任务 —— 给已做过静态版的人补测
%
%   用途
%     之前已经做完主任务 + 静态觉察的被试，用一个短会话把动态版补上，
%     这样静态/动态就能做 2 x 4 的被试内对比。
%
%   与静态版只差「有没有运动」
%     动态：物体+影子沿主任务轨迹转动 motionMs(500 ms) -> 消失 -> 掩蔽 -> 提问
%     静态：物体+影子静止 800 ms -> 空屏 -> 提问
%   固定用长杆（不变短），物体与影子在 Δ=0 时几何自洽。
%
%   用法
%     run_detect_dyn_only('001')                        % 完整 80 次，约 4 分钟
%     run_detect_dyn_only('001', 'detectPerLevel', 10)  % 每档 10 次，共 40
%     run_detect_dyn_only('T01', 'smoke', true)         % 自动自检，8 次
%     run_detect_dyn_only                               % 交互式输入编号
%
%   反应：问「刚才那个影子是这个物体投下的吗？」  f = 是，j = 否
%
%   数据存成 data/partD_detect_dyn/partD_detect_dyn_<被试>.mat
%   若已有同名文件（再次补测），自动改存成带时间戳的名字，不覆盖旧数据。
%   跑完自动出 anx_partD_detect_dyn 与 anx_partD_detect_compare。

    if nargin < 1, subID = []; end

    fprintf('\n');
    fprintf('================================================================\n');
    fprintf('  单独运行：【动态版】失配觉察任务\n');
    fprintf('  不含主任务与静态觉察；结束后只保存 partD_detect_dyn 数据\n');
    fprintf('================================================================\n');

    run_exp2(subID, 'detectOnly', true, 'tasks', 'dynamic', varargin{:});
end
