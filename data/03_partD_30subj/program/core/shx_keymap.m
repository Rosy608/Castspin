function K = shx_keymap(cfg)
%SHX_KEYMAP 返回本被试的反应键映射（顺时针 / 逆时针）。
%   ★ 三个部分共用同一个函数 —— 按键映射绝不随实验悄悄改变。
%   cfg.resp.balanceParity = true 时按被试编号奇偶翻转两键，
%   抵消左右手/左右侧的残余偏向。

    cw  = KbName(cfg.resp.cwKeyName);    % 顺时针
    ccw = KbName(cfg.resp.ccwKeyName);   % 逆时针

    flip = false;
    if cfg.resp.balanceParity
        n = str2double(regexprep(cfg.subID, '\D', ''));
        if ~isnan(n), flip = (mod(n, 2) == 0); end
    end

    if flip
        K.cwKey = ccw;  K.ccwKey = cw;
        K.cwKeyName = cfg.resp.ccwKeyName;  K.ccwKeyName = cfg.resp.cwKeyName;
    else
        K.cwKey = cw;   K.ccwKey = ccw;
        K.cwKeyName = cfg.resp.cwKeyName;   K.ccwKeyName = cfg.resp.ccwKeyName;
    end
    K.flipped = flip;
    K.mapTxt  = sprintf('%s = 顺时针，  %s = 逆时针', ...
        upper(K.cwKeyName), upper(K.ccwKeyName));
end
