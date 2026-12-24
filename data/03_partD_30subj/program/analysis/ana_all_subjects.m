function ana_all_subjects(cfg, subs, varargin)
%ANA_ALL_SUBJECTS 对一批被试依次跑全部派生分析（w / 静态觉察 / 动态觉察 / 对比）
%
%   只是把下面四句包成一个循环，省得手敲。跑完再用 grp_partD 出组水平表。
%
%   用法
%     cfg = experiment_config();
%     cfg.dataDir = 'D:\...\data1026\data';
%     subs = arrayfun(@(k) sprintf('%02d',k), 1:11, 'UniformOutput', false);
%     ana_all_subjects(cfg, subs);
%     grp_partD(cfg, subs);
%
%   注意：anx_partD 的参数名是 'boot'，不是 'makeFig'；这里统一用最简调用。

    p = inputParser;
    p.addParameter('skip', {}, @(x) iscell(x) || ischar(x));
    p.parse(varargin{:});
    o = p.Results;

    skip = o.skip;
    if ischar(skip), skip = {skip}; end
    if ischar(subs), subs = {subs}; end

    for i = 1:numel(subs)
        s = subs{i};
        if any(strcmp(skip, s))
            fprintf('%s  跳过\n', s); continue
        end
        fprintf('\n##### 被试 %s\n', s);

        try, anx_partD(cfg, s, 'verbose', false);            fprintf('  w      OK\n');
        catch e, fprintf('  w      FAIL %s\n', e.message); end

        try, anx_partD_timecourse(cfg, s);                    fprintf('  时程   OK\n');
        catch e, fprintf('  时程   FAIL %s\n', e.message); end

        try, anx_partD_detect(cfg, s, 'verbose', false, 'makeFig', false);
             fprintf('  静态   OK\n');
        catch e, fprintf('  静态   FAIL %s\n', e.message); end

        try, anx_partD_detect_dyn(cfg, s, 'verbose', false, 'makeFig', false);
             fprintf('  动态   OK\n');
        catch e, fprintf('  动态   SKIP/FAIL %s\n', e.message); end

        try, anx_partD_detect_compare(cfg, s);                fprintf('  对比   OK\n');
        catch e, fprintf('  对比   FAIL %s\n', e.message); end
    end
    fprintf('\n=== 全部完成 ===\n');
end
