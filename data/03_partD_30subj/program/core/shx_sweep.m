function frames = shx_sweep(cfg, startFrame, extentDeg, nFrames)
%SHX_SWEEP 生成一段匀速扫过的帧号序列。
%
%   startFrame : 起始帧号（1..nFrames_lib）
%   extentDeg  : 扫过的【库角度】总幅度（正 = 沿帧号增加方向）
%   nFrames    : 需要几帧
%
%   ★ 返回的是素材库帧号，直接用 L.obj{f} / L.shd.LL{f} 取图层。
%   ★ 角度换算一律走 shx_ang，避免各处定义不一致。

    if nFrames < 2
        frames = repmat(startFrame, 1, max(nFrames, 1));
        return;
    end
    d0 = shx_ang('frame2lib', startFrame, cfg);
    d  = d0 + extentDeg * (0:(nFrames-1)) / (nFrames - 1);
    frames = zeros(1, nFrames);
    for i = 1:nFrames
        frames(i) = shx_ang('lib2frame', d(i), cfg);
    end
end
