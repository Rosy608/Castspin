function lay = shx_getlayer(L, kind, frame, cfg)
%SHX_GETLAYER 从库里按【帧号】取图层。
%   kind: 'obj' | 'shdLL' | 'shdRL' | 'shd'
%   kind='shd' 时需要 cfg.light.fixedDir 指定光源方向。

    f = mod(round(frame) - 1, cfg.lib.nFrames) + 1;   % 归一到 1..n
    switch kind
        case 'obj'
            lay = L.obj(f);
        case 'shdLL'
            lay = L.shdLL(f);
        case 'shdRL'
            lay = L.shdRL(f);
        case 'shd'
            if strcmpi(cfg.light.fixedDir, 'RL'), lay = L.shdRL(f);
            else, lay = L.shdLL(f); end
        otherwise
            error('ShadowExp:BadLayer', '未知图层类型: %s', kind);
    end
end
