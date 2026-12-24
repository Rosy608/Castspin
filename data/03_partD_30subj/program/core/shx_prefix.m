function pre = shx_prefix(cfg)
%SHX_PREFIX 模拟数据的文件名前缀（'sim_' 或 ''）。
%
%   ★ 全包唯一的"模拟数据隔离"规则：
%       真实数据 <tag>_<subID>.mat
%       模拟数据 sim_<tag>_<subID>.mat
%     写文件、读文件、扫目录都必须经过这里，避免两种数据混在一起。

    pre = '';
    if isfield(cfg, 'mode') && isfield(cfg.mode, 'simulate') && cfg.mode.simulate
        pre = 'sim_';
    end
end
