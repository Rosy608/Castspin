function S = shx_layout(cfg, S)
%SHX_LAYOUT 计算刺激区矩形，并预载 mask 纹理。
%   在 shx_setup 之后调用一次。

    S.dstRect = CenterRectOnPointd([0 0 cfg.stim.objPx cfg.stim.objPx], ...
                                   S.screenX/2, S.screenY/2);
    S.maskTex = [];
    S.maskRect = [];
    if cfg.stim.maskDur > 0 && exist(cfg.maskFile, 'file')
        m = imread(cfg.maskFile);
        if size(m, 3) == 1, m = repmat(m, 1, 1, 3); end
        S.maskTex = Screen('MakeTexture', S.win, m);
        side = round(cfg.stim.objPx * cfg.stim.maskFrac);
        side = min(side, max(size(m, 1), size(m, 2)));
        S.maskRect = CenterRectOnPointd([0 0 side side], S.screenX/2, S.screenY/2);
        fprintf('Mask: 源 %dx%d -> 绘制 %dx%d（maskFrac=%.2f）\n', ...
            size(m,2), size(m,1), side, side, cfg.stim.maskFrac);
    elseif cfg.stim.maskDur > 0
        warning('ShadowExp:NoMask', '找不到 mask 文件，掩蔽将被跳过: %s', cfg.maskFile);
    end
end
