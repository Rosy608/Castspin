function [Tl, exact] = partD_detect_table(dc, lights, nPer, phase)
%PARTD_DETECT_TABLE 觉察任务的试次表：Δ 均衡 + 起点帧按格点配平 + 光照配平。
%
%   为什么需要
%     旧做法是每试次独立从 startFrameList 里抽起点帧。每档只有 20 次，而格点有
%     40 个，于是各 Δ 档覆盖到的朝向集合必然不同。实测（Exp2-1026 批，N=17）：
%       静态  Δ × 朝向8段  chi2(21) = 164.8,  p = 2.5e-24
%       动态  Δ × 朝向8段  chi2(21) = 172.2,  p = 9.8e-26
%     而朝向对觉察准确率影响极大（控制 Δ 后 8 段 chi2=145.89, p<.0001；
%     d' 在不同朝向区间从 -0.46 到 +0.89）。这个相关会被直接读成
%     「某些 Δ 档更难察觉」，把 d' 的绝对水平搞错。
%
%   做法
%     起点帧改用 20 个格点（dc.startFrameList = 1:18:360）。每档 nPer 次，
%     当 nPer == 20 时每档恰好遍历全部格点一次 → Δ × 朝向严格正交，
%     而且【不需要增加任何试次】。
%
%   入参
%     dc       cfg.partD.detect 或 cfg.partD.detectDyn
%     lights   cfg.partD.lights，例如 {'LL','RL'}
%     nPer     每档试次数（通常 = dc.nPerLevel）
%     phase    被试级相位偏移（传 cfg.partD.orientPhase 即可，内部会对 nL 取模）
%
%   出参
%     Tl    试次表，字段 deltaDeg / fObj / light，已整体洗牌
%     exact true = 每档恰好遍历全部格点各一次（严格配平）

    lst = dc.startFrameList(:).';
    nL  = numel(lst);
    dvs = dc.deltas(:).';
    nD  = numel(dvs);

    if nPer > nL
        error('ShadowExp:BadBalance', ...
            ['觉察任务每档 %d 次，超过起点帧格点数 %d。\n' ...
             '  改法：nPerLevel 取 <= %d，或加密 detect.startFrameList。'], ...
             nPer, nL, nL);
    end

    F = shx_orient_balance(lst, nD, nPer, phase);
    exact = (nPer == nL);

    Tl = repmat(struct('deltaDeg', 0, 'fObj', 1, 'light', ''), 0, 1);
    for dk = 1:nD
        for r = 1:nPer
            e = struct();
            e.deltaDeg = dvs(dk);
            e.fObj     = F(dk, r);
            if nargin >= 2 && ~isempty(lights)
                e.light = lights{mod(r + dk - 1 + phase, numel(lights)) + 1};
            else
                e.light = 'LL';
            end
            Tl(end+1) = e; %#ok<AGROW>
        end
    end
    Tl = Tl(randperm(numel(Tl)));
end
