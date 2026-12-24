function dirs = shx_lights(cfg, expNum)
%SHX_LIGHTS 返回某个实验实际使用的光源方向列表。
%
%   规则
%     · cfg.light.dirs 只有一个元素 -> 就用它
%     · A 部分且 cfg.light.enabledPartA = false -> 用 cfg.light.fixedDir
%     · 其余情况 -> 用 cfg.light.dirs（逐试次随机并平衡）
%
%   ★ 若某个刺激实现下左侧/右侧光源不适用，应在配置里明确关掉，
%     而不是生成不合理的视觉线索。

    if numel(cfg.light.dirs) == 1
        dirs = cfg.light.dirs;
    elseif expNum == 1 && ~cfg.light.enabledPartA
        dirs = {cfg.light.fixedDir};
    else
        dirs = cfg.light.dirs;
    end
end
