function vbl = shx_fixation(S, cfg, vblIn)
%SHX_FIXATION 呈现注视点。

    if nargin < 3 || isempty(vblIn)
        vbl = Screen('Flip', S.win);
    else
        vbl = vblIn;
    end
    Screen('FillRect', S.win, S.bgGray);
    DrawFormattedText(S.win, '+', 'center', 'center', [0 0 0]);
    vbl = Screen('Flip', S.win, vbl + cfg.stim.fixDur - 0.5*S.ifi);
end
