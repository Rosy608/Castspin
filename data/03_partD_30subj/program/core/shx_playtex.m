function [vblFirst, vblLast, frameTimes] = shx_playtex(S, tex, dstRect, vblIn)
%SHX_PLAYTEX 按【恰好一个刷新周期】逐帧播放一组纹理，并记录逐帧时间戳。
%
%   tex     : 纹理句柄数组；0 表示该帧只画背景（不画刺激）
%   dstRect : 绘制矩形
%   vblIn   : 上一处 Flip 的 vbl（用于对齐）；空则自行起一帧
%
%   返回 vblFirst / vblLast / frameTimes
%
%   ★ 绝不用 WaitSecs / pause 做动画时序；时序完全由 Flip(vbl + 0.5*ifi) 决定。

    n = numel(tex);
    frameTimes = nan(1, n);

    if nargin < 4 || isempty(vblIn)
        Screen('FillRect', S.win, S.bgGray);
        vbl = Screen('Flip', S.win);
    else
        vbl = vblIn;
    end

    for i = 1:n
        Screen('FillRect', S.win, S.bgGray);
        if tex(i) > 0
            Screen('DrawTexture', S.win, tex(i), [], dstRect);
        end
        vbl = Screen('Flip', S.win, vbl + 0.5*S.ifi);
        frameTimes(i) = vbl;
    end
    vblFirst = frameTimes(1);
    vblLast  = frameTimes(end);
end
