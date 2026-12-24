function f = shx_finddata(cfg, tag, subID, ext)
%SHX_FINDDATA 找到某被试某标签的数据文件；重跑/补做会带时间戳后缀，故取【最新】那份。
%
%   为什么需要它
%     shx_save 绝不覆盖已有数据：目标已存在时会改存成带时间戳的名字。
%     于是同一个被试可能同时存在
%         partD_detect_001.mat                  （第一次）
%         partD_detect_001_20261021-153012.mat  （补做）
%     分析必须取修改时间最新的那个，否则会默默分析旧数据。
%
%   用法
%     f = shx_finddata(cfg, 'partD_detect', '001')
%     if ~exist(f, 'file'), ... 没有数据 ...

    if nargin < 4 || isempty(ext), ext = 'mat'; end

    pre  = shx_prefix(cfg);
    d    = fullfile(cfg.dataDir, tag);
    base = sprintf('%s%s_%s', pre, tag, subID);
    fExact = fullfile(d, [base '.' ext]);

    % ---- 收集所有候选：精确名 + 带 _时间戳 的名字 ----
    cand = [];
    if exist(d, 'dir')
        L = dir(fullfile(d, [base '*.' ext]));
        if ~isempty(L)
            keep = false(1, numel(L));
            exactName = [base '.' ext];
            for i = 1:numel(L)
                nm = L(i).name;
                keep(i) = strcmp(nm, exactName) || ...
                          strncmp(nm, [base '_'], numel(base) + 1);
            end
            cand = L(keep);
        end
    end

    if isempty(cand)
        f = fExact;          % 交给调用方按"找不到"处理
        return
    end

    % ---- 取修改时间最新的 ----
    [~, iMax] = max([cand.datenum]);
    f = fullfile(d, cand(iMax).name);
    if ~strcmp(f, fExact)
        fprintf('  [找数据] 同名数据有多份，使用最新的: %s\n', cand(iMax).name);
    end
end
