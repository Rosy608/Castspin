function B = shx_shift(A, dx, dy)
%SHX_SHIFT 把 HxWx4 RGBA 图层整体平移 (dx,dy) 像素，空出部分补 0（不环绕）。
%   dx>0 向右，dy>0 向下。

    if dx == 0 && dy == 0, B = A; return; end
    [h, w, ~] = size(A);
    B = zeros(size(A), 'like', A);

    % ★ dx>0 向右：源列 1..w-dx 搬到目的列 1+dx..w
    xs = max(1, 1 - dx) : min(w, w - dx);
    xd = xs + dx;
    ys = max(1, 1 - dy) : min(h, h - dy);
    yd = ys + dy;

    if isempty(xs) || isempty(ys), return; end
    B(yd, xd, :) = A(ys, xs, :);
end
