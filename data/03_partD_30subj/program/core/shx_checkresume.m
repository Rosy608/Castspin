function [mode, existing] = shx_checkresume(cfg, tag, subID)
%SHX_CHECKRESUME 检查是否已有该被试的数据文件，决定"新跑"还是"继续"。
%
%   返回 mode: 'new' | 'resume'
%         existing: 已存在的数据（resume 时非空）
%
%   ★ 绝不静默覆盖既有数据。

    mode = 'new';
    existing = [];
    f = shx_datafile(cfg, tag, subID, 'mat');
    if ~exist(f, 'file'), return; end

    fprintf('\n检测到已有数据文件：\n  %s\n', f);
    if ~cfg.mode.resumeAsk
        error('ShadowExp:DataExists', ...
            ['数据文件已存在且 resumeAsk=false。为避免覆盖，已中止。\n' ...
             '请改名或删除该文件，或在配置里打开 cfg.mode.resumeAsk。']);
    end

    ans_ = input('  [r] 继续（追加到已有数据） / [o] 另存为新文件 / [q] 中止 ：', 's');
    switch lower(strtrim(ans_))
        case 'r'
            S = load(f);
            if isfield(S, 'results'), existing = S.results; end
            mode = 'resume';
            fprintf('  将以继续模式运行，已有 %d 个试次。\n', numel(existing));
        case 'o'
            mode = 'new';
            fprintf('  将以新文件运行。\n');
        otherwise
            error('ShadowExp:Aborted', '用户中止。');
    end
end
