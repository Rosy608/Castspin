function T = anx_partD(cfg, subID, varargin)
%ANX_PARTD 【新实验】partD 的分析：PSE 估计 + 影子权重 w
%
%   模型（每个条件各自一条）
%       PSE(Δ) = PSE0 + w · Δ
%   把被试的平均调整误差对 Δ 做最小二乘回归：
%       w = 斜率        （0 = 完全不看影子，1 = 完全信影子）
%       PSE0 = 截距     （Δ=0 时的偏移，即"没有影子干扰时的外推偏差"）
%
%   条件含义
%       A 长杆无影子 -> PSE0_A            （信息充足基线）
%       B 长->短无影子 -> PSE0_B          （信息不足时的外推）
%       C 长杆有影子 -> w_long,  PSE0_C
%       D 长->短有影子 -> w_short, PSE0_D
%
%   核心检验
%       ① w_short > w_long              信息不足时更依赖影子
%       ② PSE0_B ≠ PSE0_A               短杆本身是否带来外推偏移
%       ③ PSE0_D - PSE0_B               影子在"无冲突"时对终点的拉动量
%
%   用法
%     T = anx_partD(experiment_config(), '001')
%     T = anx_partD(experiment_config(), '001', 'verbose', true)

    % ★ 必须在任何引用 cfg/subID 之前先判 nargin，
    %   否则不传参数时会报「输入参数的数目不足」而看不出真正原因。
    if nargin < 2
        error('ShadowExp:Usage', ...
            ['用法：  anx_partD(cfg, subID)\n' ...
             '  例如：  anx_partD(experiment_config(), ''T01'')\n' ...
             '  正常情况不用手动调，run_exp2 跑完会自动分析。']);
    end

    p = inputParser;
    p.addParameter('verbose', true, @(x) islogical(x) || isnumeric(x));
    p.addParameter('boot', [], @(x) isempty(x) || (isscalar(x) && x >= 0));
    p.parse(varargin{:});
    verbose = p.Results.verbose;
    nBoot   = p.Results.boot;
    if isempty(nBoot)
        if isfield(cfg.fit, 'nBoot'), nBoot = cfg.fit.nBoot; else, nBoot = 2000; end
    end

    %% ---------- 读数据 ----------
    f = shx_finddata(cfg, 'partD', subID, 'mat');   % 重跑会带时间戳，取最新
    if ~exist(f, 'file')
        error('ShadowExp:NoData', '找不到 partD 数据：%s', f);
    end
    D = load(f);
    if isfield(D, 'R'), R = D.R; else, error('ShadowExp:NoData', '数据文件里没有 R：%s', f); end
    R = R(~[R.isPractice]);
    if isfield(D, 'meta'), meta = D.meta; else, meta = struct(); end

    fprintf('\n');
    fprintf('================================================================\n');
    fprintf('  partD 分析 · 被试 %s · %d 试次\n', subID, numel(R));
    fprintf('================================================================\n');

    %% ---------- 分三组拟合 ----------
    % 不再依赖条件字符串：直接按 R 里的 morph(形状) / hasShd / deltaDeg 分组。
    %   无影组   hasShd = false                    -> 每形状一个 PSE（截距意义）
    %   有影组   hasShd = true, Δ ∈ {0, ±dUnit}    -> 每形状回归得 w
    T = struct('shape', {}, 'grp', {}, 'n', {}, 'pse0', {}, 'pse0_ci', {}, ...
               'w', {}, 'w_ci', {}, 'slope_p', {}, 'r2', {}, 'rmse', {}, ...
               'meanErr', {}, 'sdErr', {});

    shapes = {'long', 'short'};
    isShort = [R.morph];
    for si = 1:2
        shName = shapes{si};
        if si == 1, sm = ~isShort; else, sm = isShort; end

        % ---- 无影组 ----
        m0 = sm & ~[R.hasShd];
        if any(m0)
            e0 = [R(m0).adjErrDeg]';
            row = mkRow(shName, 'noShadow', e0, 0, [], nBoot);
            if isempty(T), T = row; else, T(end+1) = row; end %#ok<AGROW>
            if verbose
                fprintf('  %-6s 无影    n=%3d  PSE=%+7.2f° [%+6.2f,%+6.2f]\n', ...
                    shName, row.n, row.pse0, row.pse0_ci(1), row.pse0_ci(2));
            end
        end

        % ---- 有影组：Δ = 0 与 ±dUnit 一起回归 ----
        m1 = sm & [R.hasShd];
        if any(m1)
            e1 = [R(m1).adjErrDeg]';
            d1 = [R(m1).deltaDeg]';
            row = mkRow(shName, 'shadow', e1, 0, d1, nBoot);
            if isempty(T), T = row; else, T(end+1) = row; end %#ok<AGROW>
            if verbose
                fprintf('  %-6s 有影    n=%3d  PSE0=%+7.2f° [%+6.2f,%+6.2f]  w=%+6.3f [%+6.3f,%+6.3f]  p=%.4f  R2=%.3f\n', ...
                    shName, row.n, row.pse0, row.pse0_ci(1), row.pse0_ci(2), ...
                    row.w, row.w_ci(1), row.w_ci(2), row.slope_p, row.r2);
            end
        end
    end

    %% ---------- 核心对比 ----------
    g = @(sh, gr) T(strcmp({T.shape}, sh) & strcmp({T.grp}, gr));
    fprintf('\n  ================ 核心对比 ================\n');

    hasLong  = any(strcmp({T.shape}, 'long')  & strcmp({T.grp}, 'shadow'));
    hasShort = any(strcmp({T.shape}, 'short') & strcmp({T.grp}, 'shadow'));

    if hasLong && hasShort
        Lw = g('long', 'shadow');  Sw = g('short', 'shadow');
        fprintf('  w_长 (长杆有影) = %+6.3f [%+6.3f, %+6.3f]\n', Lw.w, Lw.w_ci(1), Lw.w_ci(2));
        fprintf('  w_短 (短杆有影) = %+6.3f [%+6.3f, %+6.3f]\n', Sw.w, Sw.w_ci(1), Sw.w_ci(2));
        fprintf('  w_短 - w_长     = %+6.3f\n', Sw.w - Lw.w);
        fprintf('  ★ 预期 w_短 > w_长：%s\n', verdict(Sw.w > Lw.w, ...
            '支持"信息不足时更依赖影子"', '不支持（信息不足并未提高影子权重）'));
        if min(Lw.w, Sw.w) > 0.9
            fprintf('  ★ 两侧 w 都 >0.9：影子几乎完全决定判断。可增大 deltaPct 或缩短 delayMs。\n');
        end
        % 无冲突时（Δ=0）影子対判断的拉动
        Lz = g('long', 'noShadow');  Sz = g('short', 'noShadow');
        if ~isempty(Lz), fprintf('  长杆：影子存在(Δ=0)相对无影的拉动 = %+6.2f°\n', Lw.pse0 - Lz.pse0); end
        if ~isempty(Sz), fprintf('  短杆：影子存在(Δ=0)相对无影的拉动 = %+6.2f°\n', Sw.pse0 - Sz.pse0); end
        % 形状效应（无影条件下）
        if ~isempty(Lz) && ~isempty(Sz)
            fprintf('  无影条件下 短杆 - 长杆 = %+6.2f°  （<- 短杆本身的外推偏移）\n', Sz.pse0 - Lz.pse0);
        end
    end

    %% ---------- 画图 ----------
    if isfield(cfg.mode, 'makeFigures') && cfg.mode.makeFigures
        try
            plotAll(cfg, R, T, subID);
        catch e
            fprintf('  [plot] 画图失败（不影响结果）：%s\n', e.message);
        end
    end

    % 也存一份表格
    try
        writetable(struct2table(T), shx_datafile(cfg, 'partD_weights', subID, 'csv'));
        fprintf('\n  已保存权重表: %s\n', shx_datafile(cfg, 'partD_weights', subID, 'csv'));
    catch e
        fprintf('  [csv] 写表失败：%s\n', e.message);
    end
end

% ======================================================================
function [b, bci, pval, r2, rmse] = fitLine(x, y, nBoot)
% 最小二乘 y = b1 + b2*x，带 bootstrap 置信区间与斜率双侧 p
    x = x(:); y = y(:);
    ok = isfinite(x) & isfinite(y);
    x = x(ok); y = y(ok);
    n  = numel(y);

    if n < 3 || numel(unique(x)) < 2
        b = [mean(y), 0]; bci = [nan(2,1), nan(2,1)];
        pval = nan; r2 = nan; rmse = nan;
        if n >= 1, b(1) = mean(y); end
        return;
    end

    X = [ones(n,1), x];
    b = X \ y;

    yh  = X * b;
    ssr = sum((y - yh).^2);
    sst = sum((y - mean(y)).^2);
    if sst > 0, r2 = 1 - ssr/sst; else, r2 = nan; end
    rmse = sqrt(ssr / max(n - 2, 1));

    % ---- 斜率 t 检验 ----
    dof = n - 2;
    if dof > 0 && ssr > 0
        s2 = ssr / dof;
        Cov = s2 * ((X' * X) \ eye(2));
        se = sqrt(Cov(2,2));
        if se > 0
            tval = b(2) / se;
            pval = 2 * (1 - tcdf(abs(tval), dof));
        else
            pval = nan;
        end
    else
        pval = nan;
    end

    % ---- bootstrap ----
    if nBoot > 0
        bb = nan(nBoot, 2);
        for k = 1:nBoot
            idx = randi(n, n, 1);
            xk = x(idx); yk = y(idx);
            if numel(unique(xk)) < 2, continue; end
            Xk = [ones(n,1), xk];
            bb(k,:) = (Xk \ yk)';
        end
        bci = [prctileLocal(bb(:,1), [2.5 97.5]); prctileLocal(bb(:,2), [2.5 97.5])];
    else
        bci = [nan(1,2); nan(1,2)];
    end
end

function q = prctileLocal(v, pcts)
    v = v(isfinite(v));
    if isempty(v), q = nan(1, numel(pcts)); return; end
    v = sort(v);
    q = zeros(1, numel(pcts));
    for i = 1:numel(pcts)
        idx = max(1, min(numel(v), round(pcts(i)/100 * numel(v))));
        q(i) = v(idx);
    end
end

function s = verdict(ok, good, bad)
    if ok, s = good; else, s = bad; end
end

function plotAll(cfg, R, ~, subID)
    f = figure('Visible', 'off', 'Position', [100 100 900 380]);
    conds = cfg.partD.condNames;
    cols  = lines(numel(conds));
    hold on;
    lg = {};
    for c = 1:numel(conds)
        m = strcmp({R.cond}, conds{c});
        if ~any(m), continue; end
        d = [R(m).deltaDeg]; e = [R(m).adjErrDeg];
        ud = unique(d);
        mu = arrayfun(@(k) mean(e(d == k)), ud);
        se = arrayfun(@(k) std(e(d == k))/sqrt(max(sum(d == k),1)), ud);
        errorbar(ud, mu, se, 'o-', 'Color', cols(c,:), 'MarkerFaceColor', cols(c,:));
        lg{end+1} = conds{c}; %#ok<AGROW>
    end
    xlabel('影子偏移 \Delta (deg)');
    ylabel('判断误差 (deg, 顺时针为正)');
    title(sprintf('partD · 被试 %s · 斜率即影子权重 w', subID));
    legend(lg, 'Location', 'best');
    grid on; box off;
    out = fullfile(cfg.figDir, sprintf('partD_weights_%s.png', subID));
    print(f, out, '-dpng', '-r150');
    close(f);
    fprintf('  已保存图: %s\n', out);
end

% ======================================================================
function row = mkRow(shape, grp, e, ~, d, nBoot)
% 组装一行结果；d 为空时只算均值（无影组），否则对 Δ 回归
    row = struct();
    row.shape  = shape;
    row.grp    = grp;
    row.n      = numel(e);
    row.meanErr = mean(e);
    row.sdErr   = std(e);
    if isempty(d)
        row.pse0    = mean(e);
        se = std(e) / sqrt(max(numel(e), 1));
        row.pse0_ci = [row.pse0 - 1.96*se, row.pse0 + 1.96*se];
        row.w = 0; row.w_ci = [0 0]; row.slope_p = nan; row.r2 = nan; row.rmse = se;
    else
        [b, bci, pval, r2, rmse] = fitLine(d, e, nBoot);
        row.pse0    = b(1);
        row.pse0_ci = bci(1, :);
        row.w       = b(2);
        row.w_ci    = bci(2, :);
        row.slope_p = pval;
        row.r2      = r2;
        row.rmse    = rmse;
    end
end
