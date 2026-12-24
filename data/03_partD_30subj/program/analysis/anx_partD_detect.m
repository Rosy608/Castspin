function T = anx_partD_detect(cfg, subID, varargin)
%ANX_PARTD_DETECT 失配觉察分析 —— 被试从多大的偏移开始能看出影子与物体不匹配？
%
%   这个分析回答一个关键问题：主任务里 W 低，是因为
%     (a) 偏移 10° 根本没被察觉（那它就是条无效线索，低 w 合理）
%     (b) 偏移被看出来了，被试主动忽略（那是策略，不是线索没信息）
%
%   输出
%     每档 Δ 的「说否」比例 + Wilson CI
%     d′ 与判据 c（以 Δ=0 为噪声）
%     逻辑斯蒂拟合求 50% 觉察阈限
%     与主任务 Δ 档位（10 / 20 度）对照的结论
%
%   静态版与动态版共用本函数：动态版由 anx_partD_detect_dyn 包装，只是换 tag。
%
%   用法
%     T = anx_partD_detect(experiment_config(), '001')
%     T = anx_partD_detect(experiment_config(), '001', 'verbose', true)
%     T = anx_partD_detect(cfg, '001', 'tag', 'partD_detect_dyn', 'label', '动态')

    p = inputParser;
    p.addParameter('verbose', true, @(x) islogical(x) || isnumeric(x));
    p.addParameter('makeFig', true, @(x) islogical(x) || isnumeric(x));
    p.addParameter('nBoot',   2000, @(x) isscalar(x) && x >= 0);
    p.addParameter('tag',   'partD_detect', @(x) ischar(x) && ~isempty(x));
    p.addParameter('label', '静态',         @(x) ischar(x));
    p.parse(varargin{:});
    o = p.Results;

    %% ---- 读数据 ----
    f = shx_finddata(cfg, o.tag, subID, 'mat');  % 补做会带时间戳，取最新
    if ~exist(f, 'file')
        fprintf('  [觉察分析] 没有觉察数据：%s（跳过）\n', f);
        T = struct([]);
        return
    end
    D = load(f);
    if ~isfield(D, 'R'), T = struct([]); return; end
    R = D.R;

    dv  = [R.deltaDeg];
    nb  = logical([R.saidNo]);          % 被试回答"否"= 认为影子不属于该物体
    rt  = [R.rt];
    to  = logical([R.timedOut]);

    levels = unique(dv);
    fprintf('\n');
    fprintf('================================================================\n');
    fprintf('  %s失配觉察分析 · 被试 %s · %d 试次（超时 %d）\n', o.label, subID, numel(R), sum(to));
    fprintf('  中位反应时 %.2f s\n', median(rt(~to)));
    fprintf('================================================================\n');

    %% ---- 1. 每档回答"否"的比例 ----
    P = nan(numel(levels), 1);
    CI = nan(numel(levels), 2);
    for k = 1:numel(levels)
        m = (dv == levels(k));
        P(k) = mean(nb(m));
        [lo, hi] = wilson(sum(nb(m)), sum(m));
        CI(k, :) = [lo hi];
        if o.verbose
            fprintf('  Δ = %4.0f°   n=%3d   答"否"  %4.1f%%  [%4.1f, %4.1f]\n', ...
                levels(k), sum(m), 100*P(k), 100*lo, 100*hi);
        end
    end

    %% ---- 2. d′ 与判据 c（以 Δ=0 为噪声）----
    i0 = find(abs(levels) < 1e-9, 1);
    dd = nan(numel(levels), 1);
    cc = nan(numel(levels), 1);
    if ~isempty(i0)
        FA = min(max(P(i0), 0.5/sum(dv == levels(i0))), 1 - 0.5/sum(dv == levels(i0)));
        for k = 1:numel(levels)
            if abs(levels(k)) < 1e-9, continue; end
            nk = sum(dv == levels(k));
            H  = min(max(P(k), 0.5/nk), 1 - 0.5/nk);
            dd(k) = normInv(H) - normInv(FA);
            cc(k) = -0.5 * (normInv(H) + normInv(FA));
        end
        if o.verbose
            fprintf('\n  d′ 与判据（以 Δ=0 的虚报率 %.1f%% 为噪声）\n', 100*P(i0));
            fprintf('  %-8s %8s %8s   %s\n', 'Δ', 'd''', 'c', '判读');
            for k = 1:numel(levels)
                if isnan(dd(k)), continue; end
                if dd(k) < 1
                    v = '基本看不出';
                elseif dd(k) < 2
                    v = '勉强能看出';
                else
                    v = '清楚看得出';
                end
                fprintf('  %5.0f°   %8.2f %8.2f   %s\n', levels(k), dd(k), cc(k), v);
            end
        end
    end

    %% ---- 3. 逻辑斯蒂拟合求 50% 觉察阈限 ----
    %   ★ 先判退化情形：若所有测过的档位都在 50% 的同侧，说明阈限落在
    %     所测范围之外，硬拟合会吐出负数或离谱数字（例如全 0 数据能拟合出
    %     -62°）。这种情况如实报告"阈限 > 最大档"或"< 最小档"，不给假点估计。
    thr = NaN; thrCI = [NaN NaN];
    thrNote = '';
    kk = levels > 0;                       % 只用正偏移拟合
    if sum(kk) >= 3 && ~isempty(i0)
        % 注意：MATLAB 不支持链式索引 levels(kk)(:)，必须先取出再转列
        xk = levels(kk);  yk = P(kk);
        x  = xk(:);       y  = yk(:);
        n  = arrayfun(@(v) sum(dv == v), x);
        % 把 Δ=0 的点也放进来（y 应接近虚报率）
        x = [0; x]; y = [P(i0); y]; n = [sum(dv == 0); n];
        ok = n > 0;
        x = x(ok); y = y(ok); n = n(ok);

        if all(y < 0.5)
            thrNote = sprintf('阈限 > %g°（所有档位都没到 50%%）', max(x));
        elseif all(y > 0.5)
            thrNote = sprintf('阈限 < %g°（最小档位已超过 50%%）', min(x(x > 0)));
        else
            [b, bci] = fitLogistic(x, y, n, o.nBoot);
            if ~isempty(b) && abs(b(2)) > 1e-9
                cand = -b(1)/b(2);
                % 合理性检查：阈限应落在所测范围附近，超出太多视为不可信
                if cand >= min(x) - 2*range(x) && cand <= max(x) + 2*range(x)
                    thr = cand;
                    if all(isfinite(bci(:))) && abs(bci(2,2) - bci(2,1)) > 1e-9
                        thrCI = [-(bci(1,2))/b(2), -(bci(1,1))/b(2)];  % 粗略
                    end
                else
                    thrNote = sprintf('阈限估计 %.1f° 超出所测范围，不可信', cand);
                end
            else
                thrNote = '逻辑斯蒂拟合失败（数据不足或曲线太平）';
            end
        end
    else
        thrNote = '档位不足（需 Δ=0 加上至少 3 个正档），未估计阈限';
    end
    if o.verbose
        if isfinite(thr)
            if all(isfinite(thrCI))
                fprintf('\n  50%% 觉察阈限 ≈ %.1f°（bootstrap 95%% CI 粗略 %.1f–%.1f°）\n', ...
                    thr, min(thrCI), max(thrCI));
            else
                fprintf('\n  50%% 觉察阈限 ≈ %.1f°（粗估，CI 不可靠）\n', thr);
            end
        else
            fprintf('\n  觉察阈限无法给出点估计：%s\n', thrNote);
        end
    end

    %% ---- 4. 与主任务 Δ 档位对照 ----
    if o.verbose
        fprintf('\n  ---------- 与主任务对照 ----------\n');
        mainD = cfg.partD.deltaLevels * cfg.partD.sweepDeg * cfg.partD.deltaPct / 100;
        for v = mainD
            k = find(abs(levels - abs(v)) < 1e-9, 1);
            if isempty(k)
                fprintf('  主任务 Δ=%+5.0f°：觉察任务未测该档\n', v);
                continue
            end
            if dd(k) >= 2
                verdict = '清楚看得出 → 主任务低 w 可能是【主动忽略】';
            elseif dd(k) >= 1
                verdict = '勉强看得出 → 半察觉，w 可能被部分压低估';
            else
                verdict = '基本看不出 → 低 w 说明该线索确实【没被利用】';
            end
            fprintf('  主任务 Δ=%+5.0f°：d''=%.2f  %s\n', v, dd(k), verdict);
        end
        fprintf('  ★ 若各档 d'' 都 < 1：影子偏移始终未被察觉，主任务的 w 是纯隐性测量\n');
        fprintf('  ★ 若某档 d'' 已 > 2：该幅度下 w 反映的是显性策略，需分开解释\n');
    end

    %% ---- 表 ----
    T = struct('deltaDeg', {}, 'n', {}, 'pNotBelong', {}, 'ci_lo', {}, ...
               'ci_hi', {}, 'dprime', {}, 'crit', {});
    for k = 1:numel(levels)
        r = struct('deltaDeg', levels(k), 'n', sum(dv == levels(k)), ...
                   'pNotBelong', P(k), 'ci_lo', CI(k,1), 'ci_hi', CI(k,2), ...
                   'dprime', dd(k), 'crit', cc(k));
        if isempty(T), T = r; else, T(end+1) = r; end %#ok<AGROW>
    end

    %% ---- 保存与画图 ----
    try
        dOut = fullfile(cfg.dataDir, o.tag);   % 静态/动态各自写进自己的目录
        if ~exist(dOut, 'dir'), mkdir(dOut); end
        writetable(struct2table(T), fullfile(dOut, sprintf('%s_summary_%s.csv', o.tag, subID)), ...
            'Encoding', 'UTF-8');
        fprintf('\n  已保存: %s\n', dOut);
    catch eS
        fprintf('  [csv 保存失败] %s\n', eS.message);
    end

    if o.makeFig
        try
            fig = figure('Visible','off','Position',[100 100 620 440]);
            hold on; grid on; box off;
            errorbar(levels, 100*P, 100*(P-CI(:,1)), 100*(CI(:,2)-P), ...
                'o-', 'LineWidth', 1.6, 'MarkerFaceColor', 'w');
            yline(50, 'r:', 'LineWidth', 1.2);
            xlabel('影子偏移 \Delta (度)'); ylabel('答"否"的比例 (%)');
            title(sprintf('%s失配觉察 · 被试 %s', o.label, subID));
            ylim([0 100]);
            out = fullfile(cfg.figDir, sprintf('%s_%s.png', o.tag, subID));
            print(fig, out, '-dpng', '-r140');
            close(fig);
            fprintf('  已保存图: %s\n', out);
        catch eP
            fprintf('  [画图失败] %s\n', eP.message);
        end
    end
end

% ======================================================================
function [lo, hi] = wilson(k, n)
    if n == 0, lo = NaN; hi = NaN; return; end
    z = 1.96; ph = k/n;
    den = 1 + z^2/n;
    ctr = (ph + z^2/(2*n)) / den;
    hw  = z*sqrt(ph*(1-ph)/n + z^2/(4*n^2)) / den;
    lo = max(0, ctr - hw); hi = min(1, ctr + hw);
end

function z = normInv(p)
    p = min(max(p, 1e-6), 1 - 1e-6);
    % Acklam 近似
    a = [-3.969683028665376e+01, 2.209460984245205e+02, -2.759285104469687e+02, ...
          1.383577518672690e+02, -3.066479806614716e+01, 2.506628277459239e+00];
    b = [-5.447609879822406e+01, 1.615858368580409e+02, -1.556989798598866e+02, ...
          6.680131188771972e+01, -1.328068155288572e+01];
    c = [-7.784894002430293e-03, -3.223964580411365e-01, -2.400758277161838e+00, ...
         -2.549732539343734e+00, 4.374664141464968e+00, 2.938163982698783e+00];
    d = [7.784695709041462e-03, 3.224671290700398e-01, 2.445134137142996e+00, ...
         3.754408661907416e+00];
    pl = 0.02425;
    if p < pl
        q = sqrt(-2*log(p));
        z = (((((c(1)*q+c(2))*q+c(3))*q+c(4))*q+c(5))*q+c(6)) / ...
            ((((d(1)*q+d(2))*q+d(3))*q+d(4))*q+1);
    elseif p <= 1-pl
        q = p - 0.5; r = q*q;
        z = (((((a(1)*r+a(2))*r+a(3))*r+a(4))*r+a(5))*r+a(6))*q / ...
            (((((b(1)*r+b(2))*r+b(3))*r+b(4))*r+b(5))*r+1);
    else
        q = sqrt(-2*log(1-p));
        z = -(((((c(1)*q+c(2))*q+c(3))*q+c(4))*q+c(5))*q+c(6)) / ...
             ((((d(1)*q+d(2))*q+d(3))*q+d(4))*q+1);
    end
end

function [b, bci] = fitLogistic(x, y, n, nBoot)
    b = []; bci = [];
    if numel(x) < 3, return; end
    b0 = [0.1 0.1];
    obj = @(bb) -sum(y.*log(max(psy(x,bb),1e-9)) + (n-y).*log(max(1-psy(x,bb),1e-9)));
    opts = optimset('Display','off');
    b = fminsearch(obj, b0, opts);
    if nBoot <= 0, bci = [b; b]; return; end
    bs = nan(nBoot, 2);
    for k = 1:nBoot
        idx = randi(numel(x), numel(x), 1);
        if numel(unique(x(idx))) < 2, continue; end
        bs(k,:) = fminsearch(obj, b, opts);
    end
    bs = bs(all(isfinite(bs),2), :);
    if size(bs,1) < 20, bci = [b; b]; return; end
    bci = [prctileLocal(bs(:,1), [2.5 97.5]); prctileLocal(bs(:,2), [2.5 97.5])];
end

function p = psy(x, b)
    p = 1 ./ (1 + exp(-(b(1) + b(2)*x)));
end

function q = prctileLocal(v, pcts)
    v = sort(v(:));
    q = zeros(1, numel(pcts));
    for i = 1:numel(pcts)
        k = max(1, min(numel(v), round(pcts(i)/100 * numel(v))));
        q(i) = v(k);
    end
end
