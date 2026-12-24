function c = shx_centroid(A)
%SHX_CENTROID HxWx4 RGBA 图层中 alpha 加权的质心 [cx, cy]（1-based）。
%   空图层返回 [NaN NaN]。

    if size(A, 3) < 4
        error('ShadowExp:NotRGBA', '需要 HxWx4 的 RGBA 图层。');
    end
    a = double(A(:, :, 4));
    s = sum(a(:));
    if s < 1, c = [NaN NaN]; return; end
    [h, w] = size(a);
    cx = sum(a, 1) * (1:w)';
    cy = sum(a, 2)' * (1:h)';
    c = [cx / s, cy / s];
end
