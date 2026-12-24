function paths = shx_save(cfg, R, tag, subID, meta)
%SHX_SAVE 保存试次数据：MAT（完整）+ CSV（扁平化）。
%
%   R     : struct 数组，每个元素一个试次
%   tag   : 'partA' | 'partB' | 'partC' | 'practice_expN'
%   meta  : 附加信息（cfg 摘要、时间、屏幕信息等）
%
%   ★ 大数组字段（如 frameTimes）只进 MAT，不进 CSV。
%   ★ 模拟数据文件名带 sim_ 前缀。

    paths = struct('mat', '', 'csv', '');
    if isempty(R)
        fprintf('[save] 没有数据，跳过 %s\n', tag);
        return;
    end

    if nargin < 5, meta = struct(); end
    meta.savedAt = datestr(now, 'yyyy-mm-dd HH:MM:SS');
    meta.version = cfg.version;
    meta.configVersion = cfg.configVersion;
    meta.subID = subID;
    meta.isSimulated = cfg.mode.simulate;

    % ---------- MAT ----------
    if cfg.mode.saveMAT
        f = shx_datafile(cfg, tag, subID, 'mat');
        f = ensureUnique(f);          % ★ 绝不覆盖已有被试数据
        cfgSave = cfg;
        % 不把巨大的运行时字段写进去
        if isfield(cfgSave, 'maskTex'), cfgSave = rmfield(cfgSave, 'maskTex'); end
        save(f, 'R', 'meta', 'cfgSave', '-v7.3');
        paths.mat = f;
        fprintf('[save] MAT -> %s（%d 试次）\n', f, numel(R));
    end

    % ---------- CSV ----------
    if cfg.mode.saveCSV
        f = shx_datafile(cfg, tag, subID, 'csv');
        f = ensureUnique(f);          % ★ 同上
        T = structToTable(R);          % ★ 手动建表，不用 struct2table
        if ~isempty(T)
            writetable(T, f, 'Encoding', 'UTF-8');
            paths.csv = f;
            fprintf('[save] CSV -> %s（%d 列 x %d 行）\n', f, width(T), height(T));
        else
            fprintf('[save] 跳过 CSV（没有可扁平化的字段）\n');
        end
    end
end

% ------------------------------------------------------------------------
function f = ensureUnique(f)
% 目标文件已存在时，改存成 <name>_<yyyymmdd-HHMMSS>.<ext>，避免静默覆盖。
%   场景：同一被试重跑、或漏做某部分后补做（例如只补觉察任务）。
%   读取方用 shx_finddata 取最新那份。

    if ~exist(f, 'file'), return; end
    [d, base, ext] = fileparts(f);
    stamp = datestr(now, 'yyyymmdd-HHMMSS');
    f2 = fullfile(d, sprintf('%s_%s%s', base, stamp, ext));

    % 同一秒内重复保存：再加序号
    k = 2;
    while exist(f2, 'file')
        f2 = fullfile(d, sprintf('%s_%s-%d%s', base, stamp, k, ext));
        k = k + 1;
    end
    fprintf('[save] 已有同名文件，改存为 %s（不覆盖旧数据）\n', f2);
    f = f2;
end

% ------------------------------------------------------------------------
function T = structToTable(R)
% 手动把 struct 数组转成 table：只收标量数值 / 标量逻辑 / 字符串字段，
% 其余（数组、cell、struct）一律跳过。不依赖 struct2table。

    T = table();
    if isempty(R), return; end
    fn = fieldnames(R);
    n  = numel(R);

    for k = 1:numel(fn)
        name = fn{k};
        v = cell(1, n);
        for i = 1:n
            v{i} = R(i).(name);
        end

        if all(cellfun(@(x) isnumeric(x) && isscalar(x), v))
            T.(name) = cell2mat(reshape(v, n, 1));
        elseif all(cellfun(@(x) islogical(x) && isscalar(x), v))
            T.(name) = logical(cell2mat(reshape(v, n, 1)));
        elseif all(cellfun(@(x) ischar(x), v))
            T.(name) = reshape(v, n, 1);
        else
            % 复杂字段（数组 / cell / struct）：只留在 MAT 里
        end
    end
end
