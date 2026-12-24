function M = partD_loadshort(cfg)
%PARTD_loadshort 预载【短杆物体层】素材（stimuli/object_nocap）。
%
%   M(f) = HxWx4 uint8，键是原始帧号 1..nFrames。
%
%   ★ 不走 shx_lib：shx_lib 用 persistent 缓存、且键只看帧号，改 cfg.objDir
%     后再调用会直接命中旧缓存，拿到的还是长杆那套。所以这里自己读。

    persistent CACHE
    nF = cfg.lib.nFrames;

    if ~isempty(CACHE) && CACHE.nF == nF && strcmp(CACHE.dir, cfg.partD.objShortDir)
        M = CACHE.M;
        return;
    end

    if ~exist(cfg.partD.objShortDir, 'dir')
        error('ShadowExp:NoShortObj', '找不到短杆素材目录：%s', cfg.partD.objShortDir);
    end

    t0 = tic;
    shx_say(cfg, '预载短杆物体层：%d 帧 ...', nF);
    M = containers.Map('KeyType', 'double', 'ValueType', 'any');
    for f = 1:nF
        fn = sprintf('%04d.png', f);
        p  = fullfile(cfg.partD.objShortDir, fn);
        if ~exist(p, 'file')
            error('ShadowExp:NoShortObj', '短杆素材缺帧：%s', p);
        end
        M(f) = shx_imread4(p, cfg.lib.nPx);
    end
    CACHE = struct('nF', nF, 'dir', cfg.partD.objShortDir, 'M', M);
    shx_say(cfg, '短杆层预载完成，用时 %.1f s', toc(t0));
end
