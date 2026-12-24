function shdF = shx_mapframe(cfg, objF)
%SHX_MAPFRAME 物体帧 -> 影子帧，按 cfg.map 的映射规则。
%
%   ★ 这是全包唯一实现"物体—影子角度关系"的地方。
%     没有依据时不要假定物理几何投影 —— 只按配置的规则算，
%     并把阴影偏移量作为显式参数暴露出来。
%
%   mode = 'identity' : 影子与物体同角
%          'offset'   : 影子 = 物体 + cfg.map.shadowOffsetDeg（库角度方向）
%          'custom'   : 由 cfg.map.mapFcn(objF, cfg) 决定

    switch lower(cfg.map.mode)
        case 'identity'
            shdF = objF;
        case 'offset'
            shdF = zeros(size(objF));
            for i = 1:numel(objF)
                d = shx_ang('frame2lib', objF(i), cfg) + cfg.map.shadowOffsetDeg;
                shdF(i) = shx_ang('lib2frame', d, cfg);
            end
        case 'custom'
            if isempty(cfg.map.mapFcn)
                error('ShadowExp:NoMapFcn', 'map.mode=custom 但 map.mapFcn 为空。');
            end
            shdF = cfg.map.mapFcn(objF, cfg);
        otherwise
            error('ShadowExp:BadMapMode', '未知 map.mode: %s', cfg.map.mode);
    end
end
