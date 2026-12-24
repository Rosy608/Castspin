function G = grp_partD(cfg, subs, varargin)
%GRP_PARTD 组水平汇总：影子权重 + 形状效应 + 觉察（静态/动态）+ 组检验
%
%   一次读入全部被试的派生表，打印逐被试表与组检验，并写出汇总 CSV。
%   只依赖已生成的 CSV（partD_weights / partD_detect*_summary），不重跑回归，
%   所以很快；想让数据是最新的，先跑一遍 ana_all_subjects。
%
%   用法
%     cfg = experiment_config();
%     cfg.dataDir = 'D:\...\data1026\data';       % 指向要分析的那批数据
%     G = grp_partD(cfg, {'01','02',...,'11'});
%
%     G = grp_partD(cfg, subs, 'verbose', true);
%
%   输出 G：逐被试结构体数组，字段见文件末尾 rowStruct

    p = inputParser;
    p.addParameter('verbose', true, @(x) islogical(x) || isnumeric(x));
    p.addParameter('cleanOnly', false, @(x) islogical(x) || isnumeric(x));
    p.parse(varargin{:});
    o = p.Results;

    if ischar(subs), subs = {subs}; end
    n = numel(subs);
    G = repmat(rowStruct(), 0, 1);

    for i = 1:n
        s = subs{i};
        G(end+1) = oneSubject(cfg, s); %#ok<AGROW>
    end

    if o.verbose
        printTables(G);
    end

    % ---- 写 CSV ----
    try
        T = struct2table(G);
        f = fullfile(cfg.dataDir, sprintf('group_summary_%s.csv', datestr(now,'yyyymmdd-HHMMSS')));
        writetable(T, f, 'Encoding', 'UTF-8');
        fprintf('\n  已写汇总表: %s\n', f);
    catch eS
        fprintf('  [汇总 CSV 失败] %s\n', eS.message);
    end
end

% ======================================================================
function r = rowStruct()
    r = struct('sub','', ...
        'w_long',NaN,'w_long_lo',NaN,'w_long_hi',NaN, ...
        'w_short',NaN,'w_short_lo',NaN,'w_short_hi',NaN, ...
        'w_diff',NaN, ...
        'A_mean',NaN,'B_mean',NaN,'shape_BA',NaN,'SD_A',NaN,'SD_B',NaN,'SD_ratio',NaN, ...
        'st_d5',NaN,'st_d10',NaN,'st_d20',NaN,'st_fa',NaN, ...
        'dy_d5',NaN,'dy_d10',NaN,'dy_d20',NaN,'dy_fa',NaN, ...
        'dy_minus_st_20',NaN, ...
        'has_dyn',false);
end

% ======================================================================
function r = oneSubject(cfg, s)
    r = rowStruct();
    r.sub = s;

    % ---- w ----
    f = fullfile(cfg.dataDir, 'partD_weights', sprintf('partD_weights_%s.csv', s));
    if exist(f,'file')
        T = readtable(f, 'Encoding','UTF-8');
        r.w_long   = pick(T, 'long',  'shadow');
        r.w_short  = pick(T, 'short', 'shadow');
        r.w_diff   = r.w_short - r.w_long;
        [r.w_long_lo,  r.w_long_hi]  = pickCI(T, 'long',  'shadow');
        [r.w_short_lo, r.w_short_hi] = pickCI(T, 'short', 'shadow');
        % ★ noShadow 组没有回归，w 恒为 0，均值必须取 meanErr 那一列
        r.A_mean  = pickMean(T, 'long',  'noShadow');
        r.B_mean  = pickMean(T, 'short', 'noShadow');
        r.shape_BA = r.B_mean - r.A_mean;
        r.SD_A    = pickSD(T, 'long',  'noShadow');
        r.SD_B    = pickSD(T, 'short', 'noShadow');
        if ~isnan(r.SD_A) && r.SD_A > 0, r.SD_ratio = r.SD_B / r.SD_A; end
    end

    % ---- 静态觉察 ----
    f = fullfile(cfg.dataDir, 'partD_detect', sprintf('partD_detect_summary_%s.csv', s));
    if exist(f,'file')
        T = readtable(f, 'Encoding','UTF-8');
        r.st_d5  = pickDp(T, 5);  r.st_d10 = pickDp(T, 10);  r.st_d20 = pickDp(T, 20);
        r.st_fa  = pickP(T, 0);
    end

    % ---- 动态觉察 ----
    f = fullfile(cfg.dataDir, 'partD_detect_dyn', sprintf('partD_detect_dyn_summary_%s.csv', s));
    if exist(f,'file')
        T = readtable(f, 'Encoding','UTF-8');
        r.dy_d5  = pickDp(T, 5);  r.dy_d10 = pickDp(T, 10);  r.dy_d20 = pickDp(T, 20);
        r.dy_fa  = pickP(T, 0);
        r.has_dyn = true;
        if ~isnan(r.st_d20) && ~isnan(r.dy_d20)
            r.dy_minus_st_20 = r.dy_d20 - r.st_d20;
        end
    end
end

function v = pick(T, shape, grp)
    k = strcmp(T.shape, shape) & strcmp(T.grp, grp);
    if any(k), v = T.w(find(k,1)); else, v = NaN; end
end
function [lo, hi] = pickCI(T, shape, grp)
    k = strcmp(T.shape, shape) & strcmp(T.grp, grp);
    if any(k), j = find(k,1); lo = T.w_ci_1(j); hi = T.w_ci_2(j); else, lo = NaN; hi = NaN; end
end
function v = pickMean(T, shape, grp)
    k = strcmp(T.shape, shape) & strcmp(T.grp, grp);
    if any(k), v = T.meanErr(find(k,1)); else, v = NaN; end
end
function v = pickSD(T, shape, grp)
    k = strcmp(T.shape, shape) & strcmp(T.grp, grp);
    if any(k), v = T.sdErr(find(k,1)); else, v = NaN; end
end
function v = pickDp(T, lv)
    k = abs(T.deltaDeg - lv) < 1e-9;
    if any(k), v = T.dprime(find(k,1)); else, v = NaN; end
end
function v = pickP(T, lv)
    k = abs(T.deltaDeg - lv) < 1e-9;
    if any(k), v = T.pNotBelong(find(k,1)); else, v = NaN; end
end

% ======================================================================
function printTables(G)
    n = numel(G);
    fprintf('\n');
    fprintf('================================================================================\n');
    fprintf('  组水平汇总 · %d 名被试\n', n);
    fprintf('================================================================================\n');

    fprintf('\n--- 1. 影子权重 w ---\n');
    fprintf('%-4s %9s %20s %9s %20s %9s\n', 'sub','w_long','w_long 95%CI','w_short','w_short 95%CI','diff');
    for i = 1:n
        r = G(i);
        fprintf('%-4s %+9.3f %20s %+9.3f %20s %+9.3f\n', r.sub, r.w_long, ...
            sprintf('[%+.3f,%+.3f]', r.w_long_lo, r.w_long_hi), ...
            r.w_short, sprintf('[%+.3f,%+.3f]', r.w_short_lo, r.w_short_hi), r.w_diff);
    end
    grpTest('w_short - w_long', [G.w_diff]);
    grpTest('w_long  vs 0',     [G.w_long]);
    grpTest('w_short vs 0',     [G.w_short]);
    fprintf('  差值为正: %d/%d\n', sum([G.w_diff] > 0), n);

    fprintf('\n--- 2. 形状效应与操纵检验（无影子条件）---\n');
    fprintf('%-4s %9s %9s %9s %8s %8s %8s\n', 'sub','A(长)','B(短)','B-A','SD_A','SD_B','SD比');
    for i = 1:n
        r = G(i);
        fprintf('%-4s %+9.2f %+9.2f %+9.2f %8.2f %8.2f %8.2f\n', r.sub, ...
            r.A_mean, r.B_mean, r.shape_BA, r.SD_A, r.SD_B, r.SD_ratio);
    end
    grpTest('B - A (形状)', [G.shape_BA]);
    fprintf('  SD_B/SD_A 均值 = %.2f（>1 表示变短确实增加了不确定性）\n', ...
        mean([G.SD_ratio], 'omitnan'));

    fprintf('\n--- 3. 觉察 d′：静态 vs 动态 ---\n');
    fprintf('%-4s %7s %7s %7s %7s %7s %7s %8s\n', 'sub','静10','静20','动10','动20','静FA','动FA','动-静@20');
    for i = 1:n
        r = G(i);
        fprintf('%-4s %7.2f %7.2f %7.2f %7.2f %6.0f%% %6.0f%% %+8.2f\n', r.sub, ...
            r.st_d10, r.st_d20, r.dy_d10, r.dy_d20, 100*r.st_fa, 100*r.dy_fa, ...
            r.dy_minus_st_20);
    end
    fprintf('\n');
    grpTest('静态 d''(10°) vs 0', [G.st_d10]);
    grpTest('静态 d''(20°) vs 0', [G.st_d20]);
    grpTest('动态 d''(10°) vs 0', [G.dy_d10]);
    grpTest('动态 d''(20°) vs 0', [G.dy_d20]);
    grpTest('配对: 动-静 @20°',   [G.dy_minus_st_20]);
end

% ======================================================================
function grpTest(label, v)
    v = v(~isnan(v));
    n = numel(v);
    if n < 2
        fprintf('  %-24s 数据不足 (n=%d)\n', label, n); return
    end
    m  = mean(v); sd = std(v); se = sd/sqrt(n);
    df = n - 1;
    if ~(se > 0)
        fprintf('  %-24s 全部取值相同，无法检验 (n=%d, 均值 %+.3f)\n', label, n, m);
        return
    end
    t  = m/se;
    p  = tP(t, df);
    tc = tCrit(df);
    fprintf('  %-24s 均值 %+.3f  SD %.3f  SE %.3f  t(%d)=%+.2f  p=%.3f  95%%CI [%+.3f, %+.3f]  (n=%d)\n', ...
        label, m, sd, se, df, t, p, m - tc*se, m + tc*se, n);
end

% ---- t 分布（纯 core MATLAB，不依赖统计工具箱）----
function p = tP(t, df)
    if ~isfinite(t) || df < 1
        p = NaN; return
    end
    x = df / (df + t*t);
    x = min(max(x, 0), 1);         % betainc 要求 [0,1]
    p = betainc(x, df/2, 0.5);     % 双尾 p
end

function tc = tCrit(df, alpha)
    if nargin < 2, alpha = 0.05; end
    lo = 0; hi = 100;
    for k = 1:200
        mid = (lo + hi)/2;
        if tP(mid, df) > alpha, lo = mid; else, hi = mid; end
    end
    tc = (lo + hi)/2;
end
