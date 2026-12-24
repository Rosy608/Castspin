function r = shx_probe(S, cfg, L, probeFrame, promptLines, K, meta)
%SHX_PROBE 呈现探针并采集二选一反应。
%
%   探针 = 在 probeFrame 处画出的物体（可加一根指示杆，见 cfg.probe.showProbeAsBar）。
%   屏幕上方显示问题文本。探针在反应期间保持呈现。
%
%   返回 r：resp / rt / timedOut / tProbeVbl / tResp
%
%   ★ 问题措辞统一为【目标位置在探针的顺时针方向还是逆时针方向】，避免
%     "过了/没过"这类有歧义的问法。

    if nargin < 7, meta = struct(); end

    obLayer = shx_getlayer(L, 'obj', probeFrame, cfg);
    RGB = shx_compose(cfg, [], obLayer, 1, 1, S.bgGray);
    tex = Screen('MakeTexture', S.win, RGB);

    Screen('FillRect', S.win, S.bgGray);
    Screen('DrawTexture', S.win, tex, [], S.dstRect);
    if isfield(meta, 'prompt') && ~isempty(meta.prompt)
        for i = 1:numel(promptLines)
            DrawFormattedText(S.win, promptLines{i}, 'center', ...
                S.screenY*0.06 + (i-1)*round(S.screenY*0.035), [0 0 0]);
        end
    end
    tProbeVbl = Screen('Flip', S.win);

    [resp, rt, timedOut] = shx_getresp(S, cfg, K, cfg.probe.respMax);
    tResp = GetSecs;

    Screen('Close', tex);
    Screen('FillRect', S.win, S.bgGray);
    Screen('Flip', S.win);
    WaitSecs(cfg.stim.itiDur);

    r = struct('resp', resp, 'rt', rt, 'timedOut', timedOut, ...
               'tProbeVbl', tProbeVbl, 'tResp', tResp, ...
               'probeFrame', probeFrame);
end
