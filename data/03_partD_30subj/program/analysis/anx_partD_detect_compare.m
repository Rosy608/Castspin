function T = anx_partD_detect_compare(cfg, subID)
%ANX_PARTD_DETECT_COMPARE 静态 vs 动态 觉察任务对比（2 x 4 被试内）
%
%   这两个任务的刺激条件只差「有没有运动」：
%     静态：物体+影子静止 viewMs -> 空屏 -> 提问
%     动态：物体+影子沿主任务轨迹转动 motionMs -> 消失 -> 掩蔽 -> 提问
%   Δ 档位、试次数、按键、问句语义完全一致。
%
%   用途
%     静态版聚焦注意 + 长曝光，明显更容易，所以它只能支持
%     「小偏移在主任务里也看不见」这一方向。动态版把条件对齐到主任务，
%     才能回答「大偏移在主任务里是否也看得见」。
%     若动态版 d′ 明显低于静态版，说明运动/短暂呈现确实抬高了阈限，
%     解释主任务 w 时就必须以动态版的阈限为准。
%
%   用法
%     T = anx_partD_detect_compare(experiment_config(), '001')

    if nargin < 2 || isempty(subID)
        error('ShadowExp:BadSubID', '需要被试编号。');
    end

    T = struct([]);
    Sd = anx_partD_detect(cfg, subID, 'verbose', false, 'makeFig', false);
    Dy = anx_partD_detect(cfg, subID, 'verbose', false, 'makeFig', false, ...
                          'tag', 'partD_detect_dyn', 'label', '动态');

    if isempty(Sd) && isempty(Dy)
        fprintf('  [觉察对比] 被试 %s 两个觉察任务都没有数据\n', subID);
        return
    end

    fprintf('\n');
    fprintf('================================================================\n');
    fprintf('  静态 vs 动态 觉察对比 · 被试 %s\n', subID);
    fprintf('================================================================\n');

    T = mergeTabs(Sd, Dy);

    fprintf('  %-8s %10s %10s %10s\n', 'Δ(度)', '静态 d''', '动态 d''', '差(动-静)');
    for i = 1:numel(T)
        fprintf('  %-8g %10.2f %10.2f %10.2f\n', T(i).deltaDeg, ...
            T(i).dprime_static, T(i).dprime_dynamic, ...
            T(i).dprime_dynamic - T(i).dprime_static);
    end

    fprintf('\n  %-8s %10s %10s\n', 'Δ(度)', '静态 答否%', '动态 答否%');
    for i = 1:numel(T)
        fprintf('  %-8g %10.1f %10.1f\n', T(i).deltaDeg, ...
            100*T(i).pNo_static, 100*T(i).pNo_dynamic);
    end

    % ---- 判读 ----
    fprintf('\n  ---------- 判读 ----------\n');
    d10s = getdp(T, 10, 'dprime_static');
    d20s = getdp(T, 20, 'dprime_static');
    d10d = getdp(T, 10, 'dprime_dynamic');
    d20d = getdp(T, 20, 'dprime_dynamic');

    fprintf('  静态：d''(10°)=%.2f  d''(20°)=%.2f\n', d10s, d20s);
    fprintf('  动态：d''(10°)=%.2f  d''(20°)=%.2f\n', d10d, d20d);

    if isfinite(d20d) && d20d >= 1
        fprintf('  ★ 动态条件下 20° 仍可觉察（d''≥1）：主任务里该偏移很可能被察觉而未被使用\n');
    elseif isfinite(d20d)
        fprintf('  ★ 动态条件下 20° 已接近阈下（d''<1）：主任务里可能确实没察觉，\n');
        fprintf('    低 w 不构成「主动忽略」的证据\n');
    end

    if isfinite(d10d) && d10d < 1
        fprintf('  ★ 动态条件下 10° 阈下，与静态一致 → ±10 档是纯隐性线索\n');
    elseif isfinite(d10d)
        fprintf('  ★ 动态条件下 10° 已能觉察（d''≥1），静态版低估了主任务的敏感性\n');
    end

    % ---- 画图 ----
    try
        fig = figure('Visible','off','Position',[100 100 660 460]);
        hold on; grid on; box off;
        if ~isempty(Sd)
            errorbar([Sd.deltaDeg], 100*[Sd.pNotBelong], [], [], 'o-', ...
                'LineWidth', 1.6, 'MarkerFaceColor','w');
        end
        if ~isempty(Dy)
            errorbar([Dy.deltaDeg], 100*[Dy.pNotBelong], [], [], 's--', ...
                'LineWidth', 1.6, 'MarkerFaceColor','w');
        end
        yline(50, 'r:', 'LineWidth', 1.2);
        xlabel('影子偏移 \Delta (度)'); ylabel('答"否"的比例 (%)');
        title(sprintf('静态 vs 动态觉察 · 被试 %s', subID));
        legend({'静态', '动态'}, 'Location', 'southeast'); legend boxoff;
        ylim([0 100]);
        out = fullfile(cfg.figDir, sprintf('partD_detect_compare_%s.png', subID));
        if ~exist(cfg.figDir,'dir'), mkdir(cfg.figDir); end
        print(fig, out, '-dpng', '-r140');
        close(fig);
        fprintf('\n  已保存图: %s\n', out);
    catch eP
        fprintf('  [对比图失败] %s\n', eP.message);
    end
end

% ----------------------------------------------------------------------
function T = mergeTabs(Sd, Dy)
    lv = [];
    if ~isempty(Sd), lv = [lv, [Sd.deltaDeg]]; end
    if ~isempty(Dy), lv = [lv, [Dy.deltaDeg]]; end
    lv = unique(lv);
    T = struct('deltaDeg', {}, 'pNo_static', {}, 'pNo_dynamic', {}, ...
               'dprime_static', {}, 'dprime_dynamic', {});
    for k = 1:numel(lv)
        r = struct('deltaDeg', lv(k), 'pNo_static', NaN, 'pNo_dynamic', NaN, ...
                   'dprime_static', NaN, 'dprime_dynamic', NaN);
        if ~isempty(Sd)
            j = find(abs([Sd.deltaDeg] - lv(k)) < 1e-9, 1);
            if ~isempty(j)
                r.pNo_static = Sd(j).pNotBelong;
                r.dprime_static = Sd(j).dprime;
            end
        end
        if ~isempty(Dy)
            j = find(abs([Dy.deltaDeg] - lv(k)) < 1e-9, 1);
            if ~isempty(j)
                r.pNo_dynamic = Dy(j).pNotBelong;
                r.dprime_dynamic = Dy(j).dprime;
            end
        end
        if isempty(T), T = r; else, T(end+1) = r; end %#ok<AGROW>
    end
end

% ----------------------------------------------------------------------
function v = getdp(T, lv, fld)
    v = NaN;
    if isempty(T), return; end
    j = find(abs([T.deltaDeg] - lv) < 1e-9, 1);
    if ~isempty(j), v = T(j).(fld); end
end
