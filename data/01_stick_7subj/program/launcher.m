function Exp_Main()
    % Exp_Main - 阴影不一致感知阈限测量实验 · 总控程序
    % ============================================================
    % 功能:
    %   1. 输入被试编号（通过全局变量 SUB_ID 传递给各子实验）
    %   2. 按键选择要运行的实验
    %   3. 实验结束后返回主菜单，可继续选择其他实验
    %   4. 自动检测已有数据文件，防止误覆盖
    % ============================================================

    clearvars;
    clc;

    global SUB_ID;

    % ==================== 被试信息输入 ====================
    fprintf('========================================\n');
    fprintf('    阴影不一致感知阈限测量实验总控\n');
    fprintf('========================================\n\n');

    SUB_ID = strtrim(input('请输入被试编号 (如 001): ', 's'));
    if isempty(SUB_ID)
        SUB_ID = 'test';
        fprintf('未输入编号，使用默认值: %s\n', SUB_ID);
    end

    resDir = fullfile('Result', SUB_ID);
    if ~exist(resDir, 'dir')
        mkdir(resDir);
        fprintf('已创建结果目录: %s\n\n', resDir);
    end
    pause(0.5);

    % ==================== 实验定义 ====================
    % 每个实验: {显示名称, 函数句柄, 结果文件名}
    experiments = {
        '动态实验 - 200ms 呈现',  @dynamic_exp,    sprintf('sub%s_dynamic_200_results.mat', SUB_ID);
        '动态实验 -  80ms 呈现',  @exp_dynamic_80, sprintf('sub%s_dynamic_80_results.mat',  SUB_ID);
        '静态实验 -  80ms 呈现',  @static_exp,     sprintf('sub%s_static_80_results.mat',   SUB_ID);
    };
    nExp = size(experiments, 1);

    % ==================== 主循环 ====================
    while true
        clc;
        fprintf('========================================\n');
        fprintf('    阴影不一致感知阈限测量实验总控\n');
        fprintf('========================================\n');
        fprintf(' 被试编号 : %s\n', SUB_ID);
        fprintf(' 结果目录 : %s\n\n', resDir);
        fprintf('----------------------------------------\n');

        % 列出实验并标记已完成项
        for i = 1:nExp
            dataPath = fullfile(resDir, experiments{i, 3});
            if exist(dataPath, 'file')
                fprintf('  [%d] %s  ✔ 已完成\n', i, experiments{i, 1});
            else
                fprintf('  [%d] %s\n', i, experiments{i, 1});
            end
        end
        fprintf('  [Q] 退出程序\n');
        fprintf('----------------------------------------\n\n');

        choice = strtrim(input('请选择实验 (输入数字或 Q): ', 's'));
        choice = upper(choice);

        % 退出判断
        if strcmp(choice, 'Q')
            clc;
            fprintf('========================================\n');
            fprintf('  实验全部结束，感谢参与！\n');
            fprintf('  被试编号: %s\n', SUB_ID);
            fprintf('========================================\n\n');
            clear global SUB_ID;
            break;
        end

        % 解析数字选项
        idx = str2double(choice);
        if isnan(idx) || idx < 1 || idx > nExp
            fprintf('\n⚠ 无效选项，请重新输入。\n');
            pause(1);
            continue;
        end

        % 检查是否已完成
        dataPath = fullfile(resDir, experiments{idx, 3});
        if exist(dataPath, 'file')
            fprintf('\n⚠ 该实验数据已存在: %s\n', dataPath);
            overwrite = strtrim(input('   是否覆盖重做？(y/n): ', 's'));
            if ~strcmpi(overwrite, 'y')
                fprintf('   已跳过，返回主菜单。\n');
                pause(1);
                continue;
            end
        end

        % 启动子实验
        expName = experiments{idx, 1};
        expFunc = experiments{idx, 2};
        fprintf('\n>>> 启动 [%s] ...\n', expName);
        fprintf('>>> 进入实验后可按 ESC 键中止\n');
        fprintf('>>> 按任意键继续...\n');
        pause;

        try
            expFunc();                     % 调用子实验函数
            fprintf('\n<<< [%s] 已完成。\n', expName);
            fprintf('<<< 数据已保存至: %s\n', dataPath);
        catch ME
            fprintf('\n❌ 实验运行出错: %s\n', ME.message);
            fprintf('   返回主菜单。\n');
        end

        fprintf('\n按任意键返回主菜单...\n');
        pause;
    end
end