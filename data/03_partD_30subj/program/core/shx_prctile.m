function q = shx_prctile(v, pct)
%SHX_PRCTILE 线性插值分位数（不依赖统计工具箱）。

    v = sort(v(:));
    n = numel(v);
    if n == 0, q = nan(size(pct)); return; end
    q = zeros(1, numel(pct));
    for i = 1:numel(pct)
        idx = 1 + (n - 1) * pct(i) / 100;
        lo = floor(idx);  hi = ceil(idx);
        q(i) = v(lo) + (v(hi) - v(lo)) * (idx - lo);
    end
end
