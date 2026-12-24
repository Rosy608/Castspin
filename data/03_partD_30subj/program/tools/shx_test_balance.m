function ok = shx_test_balance(varargin)
%SHX_TEST_BALANCE 检验 partD 试次表的「朝向 / 光照」配平（不需要屏幕与素材）
%
%   用法（在包根目录或任何地方）：
%     matlab -batch "addpath('tools'); shx_test_balance"
%
%   检查项
%     1) 总试次数 = nBlocks * trialsPerBlock
%     2) 每个格子试次数相同
%     3) 每个格子的起点帧多重集完全相同（= 遍历全部格点各一次）
%     4) 每个有影格子的 LL / RL 各占一半
%     5) 导出 _test_trialtable.csv 供外部复核

    here = fileparts(mfilename('fullpath'));
    root = fileparts(here);
    addpath(root);
    cfg  = experiment_config();
    addpath(cfg.coreDir, cfg.partDDir, cfg.toolDir);

    T   = partD_buildtrials(cfg);
    ok  = true;
    nT  = numel(T);
    tpb = cfg.partD.trialsPerBlock;
    nB  = cfg.partD.nBlocks;
    nL  = numel(cfg.partD.startFrameList);

    fprintf('\n===== 试次表配平检验 =====\n');
    fprintf('总试次 %d（期望 %d × %d = %d）\n', nT, nB, tpb, nB*tpb);
    if nT ~= nB*tpb, fprintf('  [FAIL] 总试次数不符\n'); ok = false; end

    % 格子键 = 条件名 + Δ
    key = arrayfun(@(t) sprintf('%s|%+d', t.condName, round(t.deltaDeg)), T, ...
                   'UniformOutput', false);
    uk  = unique(key);

    fprintf('\n%-20s %-7s %6s %6s  %s\n', '格子', 'Δ', 'n', '光照', '起点帧多重集');
    ref = [];
    for i = 1:numel(uk)
        m   = strcmp(key, uk{i});
        sub = T(m);
        sf  = sort([sub.startFrame]);
        lt  = {sub.light};
        nLL = sum(strcmp(lt, 'LL'));  nRL = sum(strcmp(lt, 'RL'));
        ltStr = '—';
        if sub(1).hasShd, ltStr = sprintf('LL%+d/RL%+d', nLL, nRL); end
        % 起点帧是否正好是 1..nL 各一次
        good = (numel(sf) == nL) && isequal(sf(:), sort(cfg.partD.startFrameList(:)));
        if isempty(ref), ref = sf(:); else, good = good && isequal(sf(:), ref); end
        fprintf('%-20s %-7+3d %6d %6s  %s\n', sub(1).condName, round(sub(1).deltaDeg), ...
                numel(sub), ltStr, ternary(good, 'OK（全格点各一次）', '*** 不配平 ***'));
        if ~good, ok = false; end
        if sub(1).hasShd && (nLL ~= nRL)
            fprintf('      [FAIL] 光照不均\n'); ok = false;
        end
    end

    % 休息点数量
    nRest = sum([T.needRest]);
    fprintf('\n休息点 %d 个（期望 %d）\n', nRest, nB-1);
    if nRest ~= nB-1, ok = false; end

    % 导出
    p = fullfile(root, '_test_trialtable.csv');
    fid = fopen(p, 'w', 'n', 'UTF-8');
    fprintf(fid, 'trial,condName,deltaDeg,startFrame,light,block,needRest\n');
    for i = 1:nT
        fprintf(fid, '%d,%s,%d,%d,%s,%d,%d\n', i, T(i).condName, round(T(i).deltaDeg), ...
                T(i).startFrame, T(i).light, T(i).block, T(i).needRest);
    end
    fclose(fid);
    fprintf('试次表已导出: %s\n', p);

    % ================= 觉察任务（静态 / 动态）=================
    ph = 0;
    if isfield(cfg.partD, 'orientPhase') && ~isempty(cfg.partD.orientPhase)
        ph = cfg.partD.orientPhase;
    end
    for fld = {'detect', 'detectDyn'}
        f = fld{1};
        if ~isfield(cfg.partD, f) || ~isfield(cfg.partD.(f), 'startFrameList'), continue; end
        dc = cfg.partD.(f);
        fprintf('\n----- 觉察任务 %s -----\n', f);
        [Td, exact] = partD_detect_table(dc, cfg.partD.lights, dc.nPerLevel, ph);
        nLd = numel(dc.startFrameList);
        fprintf('总试次 %d（%d 档 × %d）   起点帧格点 %d 个（步长 %g）   严格配平: %d\n', ...
            numel(Td), numel(dc.deltas), dc.nPerLevel, nLd, ...
            median(diff(sort(dc.startFrameList))), exact);
        if ~exact, fprintf('  [FAIL] 未严格配平\n'); ok = false; end

        refd = [];
        for dk = 1:numel(dc.deltas)
            dv  = dc.deltas(dk);
            m   = [Td.deltaDeg] == dv;
            sub = Td(m);
            sf  = sort([sub.fObj]);
            lt  = {sub.light};
            nLL = sum(strcmp(lt,'LL')); nRL = sum(strcmp(lt,'RL'));
            good = isequal(sf(:), sort(dc.startFrameList(:)));
            if isempty(refd), refd = sf(:); else, good = good && isequal(sf(:), refd); end
            fprintf('  Δ=%+3d  n=%2d  LL/RL=%d/%d  起点帧 %s\n', dv, numel(sub), nLL, nRL, ...
                ternary(good, 'OK（全格点各一次）', '*** 不配平 ***'));
            if ~good, ok = false; end
            if nLL ~= nRL, fprintf('      [FAIL] 光照不均\n'); ok = false; end
        end
        pd = fullfile(root, sprintf('_test_trialtable_%s.csv', f));
        fid = fopen(pd, 'w', 'n', 'UTF-8');
        fprintf(fid, 'trial,deltaDeg,fObj,light\n');
        for i = 1:numel(Td)
            fprintf(fid, '%d,%d,%d,%s\n', i, Td(i).deltaDeg, Td(i).fObj, Td(i).light);
        end
        fclose(fid);
        fprintf('  已导出: %s\n', pd);
    end

    fprintf('\n===== %s =====\n', ternary(ok, '全部通过', '存在失败项'));
end

function s = ternary(c, a, b)
    if c, s = a; else, s = b; end
end
