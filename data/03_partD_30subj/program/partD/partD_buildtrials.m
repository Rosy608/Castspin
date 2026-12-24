function Tl = partD_buildtrials(cfg)
%PARTD_BUILDTRIALS 生成 partD 的平衡区组试次表。
%
%   从 partD_run 里拆出来的原因
%     试次表决定了「条件 × 朝向 × 光照」的联合分布，是最容易出隐蔽 bug 的地方
%     （Exp2-1026 批就是这里没配平，导致朝向与条件相关）。拆成独立函数之后
%     可以脱离屏幕和素材单独生成、单独检验：
%         cfg = experiment_config(); T = partD_buildtrials(cfg);
%
%   结构
%     每 block 内所有格子（A/B/C/D + E/F 各四档 Δ，共 12 个）等量全混后洗牌，
%     被试无法预判下一个试次，也不会学会「这个 block 影子总偏 10 度」去主动纠正。
%     起点帧与光照按 shx_orient_balance 确定性配平，见该函数说明。

    dUnit    = cfg.partD.sweepDeg * cfg.partD.deltaPct / 100;
    longOnly = isfield(cfg.partD, 'longOnly') && cfg.partD.longOnly;
    lst      = cfg.partD.startFrameList(:).';
    lts      = cfg.partD.lights;
    nL       = numel(lst);
    nBlocks  = cfg.partD.nBlocks;

    proto = struct('condName', '', 'morph', false, 'hasShd', false, ...
                   'deltaDeg', 0, 'light', '', 'startFrame', 1, ...
                   'stopFrame', 1, 'shdFrame', 1, 'needRest', false, ...
                   'block', 0, 'iMorph', 1);
    cells = repmat(proto, 0, 1);

    for c = 1:numel(cfg.partD.condTable)
        ct = cfg.partD.condTable(c);
        if longOnly && (ct.morph || strcmpi(ct.deltaMode, 'shift')), continue; end
        if strcmpi(ct.deltaMode, 'shift')
            deltas = cfg.partD.deltaLevels * dUnit;
        else
            deltas = 0;
        end
        for d = deltas
            e = proto;
            e.condName = ct.name; e.morph = ct.morph;
            e.hasShd = ct.hasShd; e.deltaDeg = d;
            cells(end+1) = e; %#ok<AGROW>
        end
    end

    nCell = numel(cells);
    tpb   = cfg.partD.trialsPerBlock;
    base  = floor(tpb / nCell);
    remN  = tpb - base*nCell;
    if base < 1
        error('ShadowExp:BadCfg', ...
            'trialsPerBlock (%d) 少于格子数 (%d)，每格至少要 1 个。', tpb, nCell);
    end

    % ---- 朝向配平矩阵：F(k, gi) = 第 k 格累计第 gi 次试次的起点帧 ----
    phase = 0;
    if isfield(cfg.partD, 'orientPhase') && ~isempty(cfg.partD.orientPhase)
        phase = cfg.partD.orientPhase;
    end
    nPerCellAll = nBlocks * base;
    F = shx_orient_balance(lst, nCell, nPerCellAll, phase);

    if remN == 0 && nPerCellAll == nL
        if isfield(cfg.mode,'verboseConsole') && cfg.mode.verboseConsole
            fprintf(['[试次表] 格子 %d 个，每格 %d 次；朝向已配平：' ...
                     '每格恰好覆盖 %d 个格点各一次（相位 %d）\n'], ...
                     nCell, nPerCellAll, nL, phase);
        end
    else
        fprintf(['[试次表] 注意：每格 %d 次 / 格点 %d 个（remN=%d），无法完全配平；' ...
                 '条件与朝向可能相关，只适合练习/冒烟。\n'], nPerCellAll, nL, remN);
    end

    % ---- 逐 block 生成、块内洗牌 ----
    rows = repmat(proto, 0, 1);
    for b = 1:nBlocks
        cnt = base * ones(1, nCell);
        if remN > 0
            pick = randperm(nCell, remN);
            cnt(pick) = cnt(pick) + 1;
        end
        blk = repmat(proto, 0, 1);
        for k = 1:nCell
            for r = 1:cnt(k)
                e = cells(k);
                e.block = b;
                gi = (b-1)*base + min(r, base);      % 该格累计第几次
                e.startFrame = F(k, gi);
                if e.hasShd
                    % 光照同样按次数配平：每格内 LL/RL 各占一半
                    e.light = lts{mod(gi + k - 1 + phase, numel(lts)) + 1};
                else
                    e.light = 'LL';                   % 无影子时光照无意义，固定
                end
                blk(end+1) = e; %#ok<AGROW>
            end
        end
        blk = blk(randperm(numel(blk)));
        rows = [rows; blk(:)]; %#ok<AGROW>
    end

    % ---- 休息点：按【位置】标，不依赖 block 字段 ----
    for b = 1:nBlocks-1
        idx = b * tpb;
        if idx >= 1 && idx <= numel(rows)
            rows(idx).needRest = true;
        end
    end

    Tl = rows;
end
