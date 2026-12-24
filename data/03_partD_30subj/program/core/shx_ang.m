function y = shx_ang(op, a, b, c)
%SHX_ANG 全包唯一的【角度工具函数】—— 所有角度换算都走这里，避免各实验定义不一致。
%
%   约定（★ 全包统一，改只改这里）
%     · 素材库有 cfg.lib.nFrames 帧，覆盖整圈 -> 1 度/帧
%     · 帧号 f 从 1 开始；库角度 libDeg(f) = (f-1) * cfg.lib.degPerFrameSign
%     · cfg.lib.degPerFrameSign = +1 时，帧号增加 = 逆时针（CCW）
%     · 心理量一律使用【顺时针为正】的 cwDeg：cwDeg = -libDeg
%     · 探针偏移 q 也遵循同一约定：q > 0 = 探针相对参考位置【顺时针】偏移
%
%   用法
%     shx_ang('norm',  d)              % 归一化到 [-180, 180)
%     shx_ang('sdiff', a, b)           % 最短有符号差 a-b，落在 [-180,180)
%     shx_ang('frame2lib', f, cfg)     % 帧号 -> 库角度
%     shx_ang('lib2frame', libDeg, cfg)% 库角度 -> 帧号(1..n)
%     shx_ang('cw2frame', cwDeg, cfg)  % 顺时针角度 -> 帧号
%     shx_ang('frame2cw', f, cfg)      % 帧号 -> 顺时针角度
%     shx_ang('probe', refCw, q, cfg)  % 参考角 + 探针偏移 -> 探针帧号

    switch lower(op)
        case 'norm'
            y = mod(a + 180, 360) - 180;

        case 'sdiff'
            y = mod(a - b + 180, 360) - 180;

        case 'frame2lib'
            cfg = b;
            y = (a - 1) * cfg.lib.degPerFrameSign;

        case 'lib2frame'
            cfg = b;
            y = mod(round(a / cfg.lib.degPerFrameSign), cfg.lib.nFrames) + 1;

        case 'cw2frame'
            cfg = b;
            % 顺时针角度 -> 库角度取负 -> 帧号
            y = shx_ang('lib2frame', -a, cfg);

        case 'frame2cw'
            cfg = b;
            y = -shx_ang('frame2lib', a, cfg);

        case 'probe'
            % shx_ang('probe', refFrame, q, cfg)
            q = b;  cfg = c;
            refCw = shx_ang('frame2cw', a, cfg);
            y = shx_ang('cw2frame', refCw + q, cfg);

        otherwise
            error('ShadowExp:BadAngOp', '未知角度操作: %s', op);
    end
end
