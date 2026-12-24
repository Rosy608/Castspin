function F = shx_orient_balance(lst, nCell, nPerCell, phase)
%SHX_ORIENT_BALANCE 让每个「条件格子」在起点帧格点上的边际分布完全一致。
%
%   为什么需要它
%     旧版是每试次独立地从 startFrameList 里抽一个起点帧。抽签本身无偏，
%     但每个格子只有三十几次，抽完之后各格子覆盖到的朝向集合并不相同，
%     于是「朝向」与「条件」在样本上出现系统性相关。朝向一旦与条件相关，
%     它造成的误差偏置就会被误读成条件效应。
%
%     这不是理论担忧：Exp2-1026 批（17 人）实测 条件×朝向 列联表
%     chi2(195) = 1157, p = 2.6e-136；个别条件之间的平均朝向相差 50 度。
%     原因还叠加了「MATLAB 每次启动把 RNG 重置到同一状态、而旧版没有播种」，
%     导致 17 人里只有 8 条不同的试次序列、10 人完全相同，污染无法被平均掉。
%
%   做法
%     把每个格子的 nPerCell 次试次按格点【循环展开】，第 k 个格子用相位
%         phi_k = mod(phase + round((k-1)*nL/nCell), nL)
%     当 nPerCell == nL 时，每个格子都恰好遍历全部格点一次 —— 各格子的
%     起点帧多重集完全相同，朝向与条件在样本上严格正交，不需要事后校正。
%     当 nPerCell < nL 时（练习或自定义试次数）退化为「各格取一段循环窗口」，
%     仍然保证格子之间用的是不同的朝向子集，但无法严格配平，调用方应给出提示。
%
%   用法
%     F = shx_orient_balance(cfg.partD.startFrameList, nCell, nPerCell, phase);
%
%   入参
%     lst       起点帧列表（1 x nL）
%     nCell     条件格子总数
%     nPerCell  每个格子的试次数
%     phase     被试级相位偏移（0..nL-1）；不同被试应不同，避免所有被试
%               用同一套「条件-朝向」配对
%
%   出参
%     F         nCell x nPerCell；F(k, j) 是第 k 格第 j 次试次用的起点帧

    lst = lst(:).';
    nL  = numel(lst);
    if nCell < 1 || nPerCell < 1
        error('ShadowExp:BadBalance', 'nCell 与 nPerCell 必须为正，收到 %d / %d。', nCell, nPerCell);
    end
    if nPerCell > nL
        error('ShadowExp:BadBalance', ...
            ['每格试次数 (%d) 超过格点数 (%d)：会重复使用同一朝向，' ...
             '请增加格点数或减少试次。'], nPerCell, nL);
    end

    F = zeros(nCell, nPerCell);
    for k = 1:nCell
        ph  = mod(phase + round((k-1) * nL / nCell), nL);
        idx = mod(ph + (0:nPerCell-1), nL) + 1;
        F(k, :) = lst(idx);
    end
end
