function T = anx_partD_timecourse(cfg, subID, varargin)
%ANX_PARTD_TIMECOURSE 影子权重随实验进程的变化 —— 被试从第几次开始依赖影子？
%
%   回答两个问题
%     ① 被试在【第几次试次】开始明显加大影子权重？
%     ② 即使在【物体信息充足（长杆）】时，是否也照样往影子靠？
%
%   三个互补指标
%     1) 每试次「跟随比例」follow = adjErrDeg / deltaDeg      （只用 Δ≠0 的试次）
%          0 = 完全不理影子，1 = 完全跟着影子走，>1 = 超过影子
%        再取累计均值 cummean(follow)，看它随试次号怎么走 —— 这就是"从第几次开始"。
%     2) 滑动窗口的影子权重 w（窗口内对 Δ 回归，含 Δ=0 三个档）
%        每窗口给一个 w 与 bootstrap CI，可判断何时显著非零。
%     3) 按 block 分段拟合 w，给出粗粒度趋势。
%
%   用法
%     T = anx_partD_timecourse(cfg, '09')
%     T = anx_partD_timecourse(cfg, '09', 'winTrials', 60, 'stepTrials', 10)
%     T = anx_partD_timecourse(cfg, '09', 'thresh', 0.5, 'verbose', true)
%
%   返回表 T（滑窗结果），并保存
%     data/partD_timecourse/partD_timecourse_<subID>.csv
%     figures/partD_timecourse_<subID>.png

    p = inputParser;
    p.addParameter('winTrials',  60,  @(x) isscalar(x) && x >= 12);
    p.addParameter('stepTrials', 10,  @(x) isscalar(x) && x >= 1);
    p.addParameter('thresh',     0.5, @(x) isscalar(x) && x > 0);
    p.addParameter('nBoot',      2000,@(x) isscalar(x) && x >= 0);
    p.addParameter('verbose',    true,@(x) islogical(x) || isnumeric(x));
    p.addParameter('makeFig',    true,@(x) islogical(x) || isnumeric(x));
    p.parse(varargin{:});
    o = p.Results;

    %% ---------- 读数据 ----------
    f = shx_finddata(cfg, 'partD', subID, 'mat');   % 重跑会带时间戳，取最新
    if ~exist(f, 'file')
        error('ShadowExp:NoData', '找不到 partD 数据：%s', f);
    end
    D = load(f);
    if ~isfield(D, 'R'), error('ShadowExp:NoData', '数据文件里没有 R：%s', f); end
    R = D.R;
    R = R(~[R.isPractice]);

    % 按试次号排序（保证"进程"是对的）
    %   ★ 旧版程序（Exp2-2026-10-20 及更早）没有记录 rec.trial 字段，
    %     这时退回用数组下标当试次号 —— 数据本来就是按呈现顺序追加的，
    %     等价于试次顺序。否则老数据一跑就报「无法识别的字段名称 "trial"」。
    if isfield(R, 'trial')
        tr = [R.trial]';
        [~, ord] = sort(tr);
        R = R(ord);
    else
        fprintf('  [提示] 该数据没有 trial 字段（旧版程序），按存储顺序当作试次序\n');
        ord = (1:numel(R))';
    end

    nT = numel(R);
    e  = [R.adjErrDeg]';
    d  = [R.deltaDeg]';
    mo = logical([R.morph]');
    hs = logical([R.hasShd]');
    if isfield(R, 'trial')
        tr = [R.trial]';
    else
        tr = ord(:);
    end

    fprintf('\n');
    fprintf('================================================================\n');
    fprintf('  partD 时间进程分析 · 被试 %s · %d 试次\n', subID, nT);
    fprintf('  滑窗: %d 试次, 步长 %d, 阈值 %.2f\n', o.winTrials, o.stepTrials, o.thresh);
    fprintf('================================================================\n');

    %% ---------- 1. 每试次跟随比例 ----------
    %   follow = err / Δ：正 = 跟着影子走；只在 Δ≠0 的试次上有定义
    mF = hs & abs(d) > 1e-9;
    follow = nan(nT, 1);
    follow(mF) = e(mF) ./ d(mF);

    % ---- 累计均值（每个形状各一条轨迹）----
    cumLong  = nan(nT, 1);
    cumShort = nan(nT, 1);
    for k = 1:nT
        kk = mF(1:k) & ~mo(1:k);
        if sum(kk) >= 5,  cumLong(k)  = mean(follow(kk));  end
        kk = mF(1:k) &  mo(1:k);
        if sum(kk) >= 5,  cumShort(k) = mean(follow(kk));  end
    end

    % ---- 首次"持续超过阈值"的试次号 ----
    [xLong,  okL] = firstSustained(cumLong,  mF & ~mo, tr, o.thresh, 0.15);
    [xShort, okS] = firstSustained(cumShort, mF &  mo, tr, o.thresh, 0.15);

    if o.verbose
        fprintf('\n  ---------- ① 从第几次开始跟着影子走 ----------\n');
        fprintf('  判据：累计跟随比例首次 >= %.2f，且此后不再跌回低于 %.2f\n', ...
            o.thresh, o.thresh - 0.15);
        fprintf('    %-6s %s\n', '长杆', describeCross(xLong, okL, o.thresh));
        fprintf('    %-6s %s\n', '短杆', describeCross(xShort, okS, o.thresh));
        fprintf('  （长杆 = 物体信息充足时"依旧靠近影子"的证据）\n');
    end

    %% ---------- 1b. 逐试次趋势检验（最灵敏）----------
    %   直接把 follow 对试次号回归：斜率 > 0 表示"越做越依赖影子"。
    %   n = 全部 Δ≠0 试次，比 5 个 block 的分段估计灵敏得多。
    if o.verbose
        fprintf('\n  ---------- ①b 权重是否随试次号上升（逐试次回归）----------\n');
        for shapeName = {'long','short'}
            if strcmp(shapeName{1}, 'long'), sel = ~mo; else, sel = mo; end
            k = mF & sel;
            if sum(k) < 10, fprintf('  %s 数据不足\n', shapeName{1}); continue; end
            [b, ci] = fitSlope(tr(k), follow(k), o.nBoot);
            trend = ternary(ci(1) > 0, '【上升】', ...
                    ternary(ci(2) < 0, '【下降】', '无显著趋势'));
            fprintf('  %-6s n=%3d  斜率 = %+7.5f /试次  95%%CI [%+7.5f,%+7.5f]  %s\n', ...
                shapeName{1}, sum(k), b(2), ci(1), ci(2), trend);
            fprintf('         折合每 100 试次改变 %+.3f\n', b(2)*100);
        end
        fprintf('  （正斜率 = 被试越做越跟着影子走；长杆段为正即"物体在时也逐渐依赖影子"）\n');
    end

    %% ---------- 2. 滑动窗口 w ----------
    Tw = struct('winFrom', {}, 'winTo', {}, 'shape', {}, 'n', {}, ...
                'w', {}, 'w_lo', {}, 'w_hi', {}, 'pse0', {}, 'cumFollow', {});

    mS = hs;                                  % 滑窗用全部有影子试次（含 Δ=0），保证三点回归
    idx = find(mS);
    nS  = numel(idx);

    for s = 0:1
        if s == 0, shapeName = 'long';  sel = ~mo; else, shapeName = 'short'; sel = mo; end
        pool = idx(sel(idx));
        nP = numel(pool);
        if nP < o.winTrials, continue; end
        for a = 1:o.stepTrials:(nP - o.winTrials + 1)
            w = pool(a : a + o.winTrials - 1);
            dd = d(w); ee = e(w);
            if numel(unique(dd)) < 2, continue; end
            [b, ci] = fitSlope(dd, ee, o.nBoot);
            cf = mean(follow(w(abs(dd) > 1e-9)));
            if isempty(cf) || isnan(cf), cf = NaN; end
            r = struct('winFrom', tr(w(1)), 'winTo', tr(w(end)), 'shape', shapeName, ...
                       'n', numel(w), 'w', b(2), 'w_lo', ci(1), 'w_hi', ci(2), ...
                       'pse0', b(1), 'cumFollow', cf);
            if isempty(Tw), Tw = r; else, Tw(end+1) = r; end %#ok<AGROW>
        end
    end

    %% ---------- 3. 按 block 分段 ----------
    %   ★ 每 block 多少试次必须用【该数据自己那次运行】的值：
    %     旧版被试 01 是 5×72，现在配置是 5×84，用当前 cfg 会把 block 切错。
    %     数据文件里存了 cfgSave，优先用它。
    tpb = cfg.partD.trialsPerBlock;
    tpbSrc = '当前配置';
    if isfield(D, 'cfgSave') && isfield(D.cfgSave, 'partD') && ...
       isfield(D.cfgSave.partD, 'trialsPerBlock')
        tpb = D.cfgSave.partD.trialsPerBlock;
        tpbSrc = '该次运行的 cfgSave';
    end
    blk = floor((tr - 1) / tpb) + 1;
    fprintf('  分 block 用每块 %d 试次（来自%s）\n', tpb, tpbSrc);
    Tb = struct('block', {}, 'shape', {}, 'n', {}, 'w', {}, 'w_lo', {}, 'w_hi', {}, ...
                'meanErr', {}, 'follow', {});
    for b = unique(blk)'
        for s = 0:1
            if s == 0, shapeName = 'long'; sel = ~mo; else, shapeName = 'short'; sel = mo; end
            k = blk == b & hs & sel;
            if sum(k) < 8, continue; end
            [bb, ci] = fitSlope(d(k), e(k), o.nBoot);
            kf = k & abs(d) > 1e-9;
            r = struct('block', b, 'shape', shapeName, 'n', sum(k), ...
                       'w', bb(2), 'w_lo', ci(1), 'w_hi', ci(2), ...
                       'meanErr', mean(e(k)), 'follow', mean(follow(kf)));
            if isempty(Tb), Tb = r; else, Tb(end+1) = r; end %#ok<AGROW>
        end
    end

    if o.verbose && ~isempty(Tb)
        fprintf('\n  ---------- ② 按 block 分段（每 block %d 试次）----------\n', cfg.partD.trialsPerBlock);
        fprintf('  %-6s %-6s %5s %8s %20s %10s\n', 'block','形状','n','w','95%CI','跟随比例');
        for k = 1:numel(Tb)
            fprintf('  %-6d %-6s %5d %+8.3f   [%+6.3f,%+6.3f]   %+6.3f\n', ...
                Tb(k).block, Tb(k).shape, Tb(k).n, Tb(k).w, Tb(k).w_lo, Tb(k).w_hi, Tb(k).follow);
        end
        % 趋势检验：block 序号 对 w 回归
        for shapeName = {'long','short'}
            kk = strcmp({Tb.shape}, shapeName{1});
            if sum(kk) < 3, continue; end
            xs = [Tb(kk).block]'; ys = [Tb(kk).w]';
            [slo, ci] = fitSlope(xs, ys, o.nBoot);
            fprintf('  %s 的 w 随 block 的斜率 = %+.3f /block，95%%CI [%+.3f, %+.3f] %s\n', ...
                shapeName{1}, slo(2), ci(1), ci(2), ...
                ternary(ci(1) > 0, '→ 权重随时间【上升】', ...
                        ternary(ci(2) < 0, '→ 权重随时间【下降】', '→ 无明显趋势')));
        end
    end

    %% ---------- 4. 滑窗摘要 ----------
    if o.verbose && ~isempty(Tw)
        fprintf('\n  ---------- ③ 滑动窗口 w（窗口 %d 试次）----------\n', o.winTrials);
        fprintf('  %-6s %-14s %5s %8s %20s\n', '形状','试次区间','n','w','95%CI');
        for k = 1:numel(Tw)
            t2 = Tw(k);
            fprintf('  %-6s %4d-%-9d %5d %+8.3f   [%+6.3f,%+6.3f]\n', ...
                t2.shape, t2.winFrom, t2.winTo, t2.n, t2.w, t2.w_lo, t2.w_hi);
        end
        % 首次"w 的 95%CI 完全在 0 以上"的窗口
        for shapeName = {'long','short'}
            kk = strcmp({Tw.shape}, shapeName{1}) & [Tw.w_lo] > 0;
            if any(kk)
                first = Tw(find(kk, 1, 'first'));
                fprintf('  %s 的 w 首次显著为正：窗口 %d-%d（w=%+.3f）\n', ...
                    shapeName{1}, first.winFrom, first.winTo, first.w);
            else
                fprintf('  %s 的 w 从未达到显著为正\n', shapeName{1});
            end
        end
    end

    %% ---------- 保存 ----------
    try
        dOut = fullfile(cfg.dataDir, 'partD_timecourse');
        if ~exist(dOut, 'dir'), mkdir(dOut); end
        if ~isempty(Tw)
            writetable(struct2table(Tw), fullfile(dOut, sprintf('partD_timecourse_%s.csv', subID)), ...
                'Encoding', 'UTF-8');
        end
        if ~isempty(Tb)
            writetable(struct2table(Tb), fullfile(dOut, sprintf('partD_timecourse_block_%s.csv', subID)), ...
                'Encoding', 'UTF-8');
        end
        fprintf('\n  已保存: %s\n', dOut);
    catch eS
        fprintf('  [csv 保存失败] %s\n', eS.message);
    end

    if o.makeFig
        try
            plotAll(cfg, subID, tr, cumLong, cumShort, mF & ~mo, mF & mo, Tw, Tb, o.thresh);
        catch eP
            fprintf('  [画图失败] %s\n', eP.message);
        end
    end

    T = Tw;
end

% ======================================================================
function [xCross, ok] = firstSustained(cumv, validMask, trialNo, thresh, tol)
% 首次累计值 >= thresh，且之后（在有定义的点上）不再低于 thresh-tol
    ok = false; xCross = NaN;
    idx = find(validMask & isfinite(cumv));
    if isempty(idx), return; end
    hit = idx(cumv(idx) >= thresh);
    for h = 1:numel(hit)
        after = idx(idx >= hit(h));
        if all(cumv(after) >= thresh - tol)
            xCross = trialNo(hit(h));
            ok = true;
            return
        end
    end
end

function s = describeCross(x, ok, thresh)
    if ~ok
        s = sprintf('从未持续超过 %.2f（影子权重始终不高）', thresh);
    else
        s = sprintf('第 %d 次试次起持续超过 %.2f', x, thresh);
    end
end

% ======================================================================
function [b, ci] = fitSlope(x, y, nBoot)
    x = x(:); y = y(:);
    ok = isfinite(x) & isfinite(y);
    x = x(ok); y = y(ok);
    n = numel(y);
    b = [NaN NaN]; ci = [NaN NaN];
    if n < 3 || numel(unique(x)) < 2, return; end
    X = [ones(n,1), x];
    b = (X \ y)';
    if nBoot <= 0
        ci = [b(2) b(2)];
        return
    end
    bb = nan(nBoot, 1);
    for k = 1:nBoot
        i = randi(n, n, 1);
        if numel(unique(x(i))) < 2, continue; end
        tmp = [ones(n,1), x(i)] \ y(i);   % 2x1：[截距; 斜率]
        bb(k) = tmp(2);
    end
    bb = bb(isfinite(bb));
    if numel(bb) < 20
        ci = [b(2) b(2)];
    else
        ci = prctileLocal(bb, [2.5 97.5]);
    end
end

function q = prctileLocal(v, pcts)
    v = sort(v(:));
    q = zeros(1, numel(pcts));
    for i = 1:numel(pcts)
        k = max(1, min(numel(v), round(pcts(i)/100 * numel(v))));
        q(i) = v(k);
    end
end

% ======================================================================
function plotAll(cfg, subID, tr, cumLong, cumShort, mL, mS, Tw, Tb, thresh)
    f = figure('Visible','off','Position',[80 80 1180 760]);

    % --- 面板1：跟随比例累计均值 ---
    subplot(2,2,1); hold on; grid on; box off;
    plot(tr(mL), cumLong(mL),  'o-', 'LineWidth',1.4, 'MarkerSize',3);
    plot(tr(mS), cumShort(mS), 's-', 'LineWidth',1.4, 'MarkerSize',3);
    yline(0, 'k:'); yline(1, 'k--');
    yline(thresh, 'r:', 'LineWidth', 1.2);
    xlabel('试次号'); ylabel('累计跟随比例');
    title('① 跟随比例 = 误差/\Delta 的累计均值');
    legend({'长杆','短杆'}, 'Location','best'); ylim([-0.5 1.6]);

    % --- 面板2：滑窗 w ---
    subplot(2,2,2); hold on; grid on; box off;
    for sh = {'long','short'}
        kk = strcmp({Tw.shape}, sh{1});
        if ~any(kk), continue; end
        xm = ([Tw(kk).winFrom] + [Tw(kk).winTo]) / 2;
        yv = [Tw(kk).w]; lo = [Tw(kk).w_lo]; hi = [Tw(kk).w_hi];
        fill([xm fliplr(xm)], [lo fliplr(hi)], [0.85 0.85 0.85], 'EdgeColor','none');
        plot(xm, yv, '-o', 'LineWidth',1.4, 'MarkerSize',3);
    end
    yline(0,'k:'); yline(1,'k--');
    xlabel('试次号'); ylabel('影子权重 w');
    title('② 滑动窗口 w（阴影为 95%CI）');
    h = findobj(gca, 'Type', 'line');
    if numel(h) >= 2
        legend(flip(h(1:min(2,end))), {'长杆','短杆'}, 'Location','best');
    end

    % --- 面板3：按 block ---
    subplot(2,2,3); hold on; grid on; box off;
    if ~isempty(Tb)
        for sh = {'long','short'}
            kk = strcmp({Tb.shape}, sh{1});
            if ~any(kk), continue; end
            errorbar([Tb(kk).block], [Tb(kk).w], ...
                     [Tb(kk).w] - [Tb(kk).w_lo], [Tb(kk).w_hi] - [Tb(kk).w], ...
                     '-o', 'LineWidth',1.4, 'MarkerSize',5);
        end
    end
    yline(0,'k:'); yline(1,'k--');
    xlabel('block'); ylabel('影子权重 w');
    title(sprintf('③ 分 block 的 w（每 block %d 试次）', cfg.partD.trialsPerBlock));
    legend({'长杆','短杆'}, 'Location','best');

    % --- 面板4：说明 ---
    subplot(2,2,4); axis off;
    txt = { ...
      sprintf('被试 %s', subID), ...
      '', ...
      '① 跟随比例 = adjErrDeg / deltaDeg', ...
      '   0 = 不理影子   1 = 完全跟着影子走', ...
      '', ...
      '红线 = 判定阈值；曲线首次持续越过它', ...
      '的试次号即"开始依赖影子"的位置。', ...
      '', ...
      '长杆曲线（物体信息充足）也升到阈值以上，', ...
      '就说明"物体在的时候依旧靠近影子"。', ...
      '', ...
      '② 滑窗 w 的阴影带不含 0，表示该窗口', ...
      '   影子权重显著为正。'};
    text(0.02, 0.98, txt, 'VerticalAlignment','top', 'FontSize', 10);

    out = fullfile(cfg.figDir, sprintf('partD_timecourse_%s.png', subID));
    print(f, out, '-dpng', '-r140');
    close(f);
    fprintf('  已保存图: %s\n', out);
end

function s = ternary(c, a, b)
    if c, s = a; else, s = b; end
end
