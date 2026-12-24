function f = shx_datafile(cfg, tag, subID, ext)
%SHX_DATAFILE 拼出数据文件路径。★ 模拟数据一律带 sim_ 前缀，绝不与真实数据混淆。

    if nargin < 4 || isempty(ext), ext = 'mat'; end
    pre = shx_prefix(cfg);
    d = fullfile(cfg.dataDir, tag);
    if ~exist(d, 'dir'), mkdir(d); end
    f = fullfile(d, sprintf('%s%s_%s.%s', pre, tag, subID, ext));
end
