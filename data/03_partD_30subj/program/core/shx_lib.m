function L = shx_lib(cfg, frames)
%SHX_LIB 预载素材库（persistent 缓存）。
%
%   L.obj{k}      物体第 k 帧（HxWx4 uint8）
%   L.shd.LL{k}   影子第 k 帧（左光源）
%   L.shd.RL{k}   影子第 k 帧（右光源）
%
%   可选 frames：只载入这些帧号（默认全部）。用于只跑少数朝向的场合，
%   可以显著缩短启动时间。★ 键是原始帧号，不是 1..n。
%
%   ★ 库【不放进 cfg】—— 否则 save(...,'cfg') 会把 1 GB 写进每个被试的 .mat。
%     调用方必须用一个单独变量接住再传进试次函数。

    persistent CACHE
    if nargin < 2 || isempty(frames)
        key = 'ALL';
        frames = 1:cfg.lib.nFrames;
    else
        frames = unique(frames(:)');
        key = sprintf('%d-', frames);
    end

    if ~isempty(CACHE) && strcmp(CACHE.key, key)
        L = CACHE.L;
        return;
    end

    t0 = tic;
    fprintf('预载素材：%d 帧 x 3 层 ...\n', numel(frames));
    L.obj = containers.Map('KeyType', 'double', 'ValueType', 'any');
    L.shdLL = containers.Map('KeyType', 'double', 'ValueType', 'any');
    L.shdRL = containers.Map('KeyType', 'double', 'ValueType', 'any');
    L.nPx = cfg.lib.nPx;

    for f = frames
        fn = sprintf('%04d.png', f);
        L.obj(f)   = shx_imread4(fullfile(cfg.objDir, fn), cfg.lib.nPx);
        L.shdLL(f) = shx_imread4(fullfile(cfg.shdDir, 'LL', fn), cfg.lib.nPx);
        L.shdRL(f) = shx_imread4(fullfile(cfg.shdDir, 'RL', fn), cfg.lib.nPx);
    end
    L.key = key;
    CACHE = struct('key', key, 'L', L);
    fprintf('预载完成，用时 %.1f s\n', toc(t0));
end
