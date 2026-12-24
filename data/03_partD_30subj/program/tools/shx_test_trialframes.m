function ok = shx_test_trialframes(varargin)
%SHX_TEST_TRIALFRAMES 无显示、无 PTB 的全量帧号校验。
%
%   为什么需要
%     冒烟模式把 nBlocks 压到 1、觉察每档压到 2 次，所以【真实长度】的路径
%     （432 试次 / 6 block / 觉察每档 20 次）从未被完整跑过。这里不碰屏幕，
%     只按 partD_run / partD_detect 的同一套公式把全部试次的帧号算一遍，
%     检查有没有越界、影子偏移是否与 Δ 一致、morph 索引是否合法。
%
%   用法
%     matlab -batch "addpath('tools'); shx_test_trialframes"

    here = fileparts(mfilename('fullpath'));
    root = fileparts(here);
    addpath(root);
    cfg  = experiment_config();
    addpath(cfg.coreDir, cfg.partDDir, cfg.toolDir);

    ok  = true;
    nF  = cfg.lib.nFrames;
    nObj = max(2, round(cfg.partD.motionMs/1000 / 0.0060606060606060606));
    % 与 partD_run 一致：nObjFrames 依赖实测 ifi，这里用 165 Hz 的典型值
    try
        nObj = round(cfg.partD.motionMs/1000 / (1/165));
    catch
    end

    fprintf('\n===== 帧号全量校验 =====\n');
    fprintf('素材帧数 %d，运动帧数 nObjFrames≈%d，扫角 %g 度\n', ...
        nF, nObj, cfg.partD.sweepDeg);

    % ---------- 主任务 ----------
    T = partD_buildtrials(cfg);
    nBad = 0; worstD = 0;
    for i = 1:numel(T)
        t   = T(i);
        objF = shx_sweep(cfg, t.startFrame, cfg.partD.sweepDeg, nObj);
        stopF = objF(end);
        iMorph = max(1, round(cfg.partD.morphFrac * nObj));
        shdF  = mod(stopF - 1 - round(t.deltaDeg), nF) + 1;
        cwS = shx_ang('frame2cw', shdF,  cfg);
        cwO = shx_ang('frame2cw', stopF, cfg);
        d   = shx_ang('sdiff', cwS, cwO);
        err = abs(d - t.deltaDeg);
        worstD = max(worstD, err);
        bad = any(objF < 1 | objF > nF) || stopF < 1 || stopF > nF || ...
              shdF < 1 || shdF > nF || iMorph < 1 || iMorph > nObj || err > 1e-9;
        if bad
            nBad = nBad + 1;
            if nBad <= 5
                fprintf('  [BAD] 试次 %d %s Δ=%+g start=%d stop=%d shd=%d err=%.3g\n', ...
                    i, t.condName, t.deltaDeg, t.startFrame, stopF, shdF, err);
            end
        end
    end
    fprintf('主任务 %d 试次：越界/不一致 %d 条；|影子偏移−Δ| 最大偏差 %.2e\n', ...
        numel(T), nBad, worstD);
    if nBad > 0, ok = false; end
    nRest = sum([T.needRest]);
    fprintf('  休息点 %d 个，位置 %s\n', nRest, mat2str(find([T.needRest])));

    % ---------- 觉察任务 ----------
    ph = 0;
    if isfield(cfg.partD,'orientPhase') && ~isempty(cfg.partD.orientPhase)
        ph = cfg.partD.orientPhase;
    end
    for fld = {'detect','detectDyn'}
        f = fld{1};
        if ~isfield(cfg.partD, f) || ~isfield(cfg.partD.(f), 'startFrameList'), continue; end
        dc = cfg.partD.(f);
        Td = partD_detect_table(dc, cfg.partD.lights, dc.nPerLevel, ph);
        nBad = 0; worstD = 0;
        for i = 1:numel(Td)
            fObj = Td(i).fObj;  dv = Td(i).deltaDeg;
            shdF = mod(fObj - 1 - round(dv), nF) + 1;
            d = shx_ang('sdiff', shx_ang('frame2cw', shdF, cfg), shx_ang('frame2cw', fObj, cfg));
            err = abs(d - dv);
            worstD = max(worstD, err);
            if fObj < 1 || fObj > nF || shdF < 1 || shdF > nF || err > 1e-9
                nBad = nBad + 1;
                if nBad <= 5
                    fprintf('  [BAD] %s 试次 %d Δ=%+g fObj=%d shd=%d err=%.3g\n', ...
                        f, i, dv, fObj, shdF, err);
                end
            end
        end
        fprintf('觉察 %s：%d 试次，越界/不一致 %d 条；|偏移−Δ| 最大偏差 %.2e\n', ...
            f, numel(Td), nBad, worstD);
        if nBad > 0, ok = false; end
    end

    % ---------- 素材索引可用性（只查文件是否存在，不读图） ----------
    miss = 0;
    for f = [1 82 180 270 360]
        if ~exist(fullfile(cfg.objDir, sprintf('%04d.png', f)), 'file'), miss = miss + 1; end
        if ~exist(fullfile(cfg.partD.objShortDir, sprintf('%04d.png', f)), 'file'), miss = miss + 1; end
        if ~exist(fullfile(cfg.shdDir, 'LL', sprintf('%04d.png', f)), 'file'), miss = miss + 1; end
        if ~exist(fullfile(cfg.shdDir, 'RL', sprintf('%04d.png', f)), 'file'), miss = miss + 1; end
    end
    fprintf('素材抽样检查（帧 1/82/180/270/360 × 4 套）：缺 %d 个\n', miss);
    if miss > 0, ok = false; end

    fprintf('\n===== %s =====\n', ternary(ok, '全部通过', '存在失败项'));
end

function s = ternary(c, a, b)
    if c, s = a; else, s = b; end
end
