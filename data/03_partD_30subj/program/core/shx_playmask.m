function [vblOut, nMask] = shx_playmask(S, cfg, vblIn)
%SHX_PLAYMASK 呈现掩蔽。cfg.stim.maskDur 为 0 或无 mask 纹理时直接返回。
%
%   ★ 掩蔽对四个条件完全相同（同一张图、同一时长），不依赖实验条件。

    nMask = 0;
    vblOut = vblIn;
    if cfg.stim.maskDur <= 0 || isempty(S.maskTex), return; end

    nMask = max(1, round(cfg.stim.maskDur / S.ifi));
    vbl = vblIn;
    for k = 1:nMask
        Screen('FillRect', S.win, S.bgGray);
        Screen('DrawTexture', S.win, S.maskTex, [], S.maskRect);
        vbl = Screen('Flip', S.win, vbl + 0.5*S.ifi);
    end
    vblOut = vbl;
end
