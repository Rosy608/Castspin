function A = shx_imread4(p, nPx)
%SHX_IMREAD4 读 RGBA PNG，带尺寸/通道自检。
%
%   ★ MATLAB 的 imread 对 PNG 会把 alpha 作为【第三个输出】返回。
%     只写 img = imread(p) 时 alpha 直接丢掉，拿到 HxWx3；
%     透明区 RGB 是 0（黑），于是整块被当不透明黑画出来 —— 本项目踩过这个坑。

    if ~exist(p, 'file')
        error('ShadowExp:NoFile', '找不到素材: %s', p);
    end
    [rgb, ~, alpha] = imread(p);
    if isempty(alpha)
        error('ShadowExp:NoAlpha', ...
            ['素材没有 alpha 通道（%s）。多半是用了只取一个输出的 imread —— ' ...
             '必须写成 [rgb,~,alpha] = imread(p)。'], p);
    end
    A = cat(3, rgb, alpha);
    if nargin >= 2 && ~isempty(nPx)
        if size(A,1) ~= nPx || size(A,2) ~= nPx
            error('ShadowExp:BadSize', '素材尺寸不符：期望 %dx%d，实际 %dx%d（%s）', ...
                nPx, nPx, size(A,1), size(A,2), p);
        end
    end
end
