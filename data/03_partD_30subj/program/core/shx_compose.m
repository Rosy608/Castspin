function RGB = shx_compose(cfg, shLayer, obLayer, fadeS, fadeO, bg)
%SHX_COMPOSE 纯色底 -> 影子 -> 物体，输出不透明 RGB(uint8)。
%
%   shLayer / obLayer : HxWx4 RGBA(uint8) 或 []（该层不画）
%   fadeS / fadeO     : 该层 alpha 系数 0..1
%   bg                : 1x3 底色（0-255），默认取 cfg.screen.bgGray
%
%   ★ 自己 source-over，不依赖 PTB alpha 混合：输出不透明 RGB 再 MakeTexture，
%     透明区不会再被当黑色实心画出来。
%   ★ 只在有内容的包围盒里算（素材 97% 全透明），省时间。

    if nargin < 4 || isempty(fadeS), fadeS = 1; end
    if nargin < 5 || isempty(fadeO), fadeO = 1; end
    if nargin < 6 || isempty(bg),    bg = cfg.screen.bgGray; end

    n = cfg.lib.nPx;
    C = repmat(reshape(single(bg), 1, 1, 3), n, n);
    if ~isempty(shLayer) && fadeS > 0, C = blend(C, shLayer, fadeS); end
    if ~isempty(obLayer) && fadeO > 0, C = blend(C, obLayer, fadeO); end
    RGB = uint8(min(max(C, 0), 255));
end

function C = blend(C, layer, k)
    a = single(layer(:, :, 4)) / 255 * k;
    if ~any(a(:) > 0), return; end
    ys = find(any(a > 0, 2));  xs = find(any(a > 0, 1));
    r = ys(1):ys(end);  c = xs(1):xs(end);
    aa = a(r, c);
    C(r, c, :) = single(layer(r, c, 1:3)) .* aa + C(r, c, :) .* (1 - aa);
end
