function r = shx_probe1(S, cfg, L, probeFrame)
%SHX_PROBE1 单根探针 + 是/否判断（C 部分用）。
%
%   屏幕中央画一根杆（在 probeFrame），被试回答"杆最终是不是停在这里？"
%     cfg.resp.yesKeyName -> 是
%     cfg.resp.noKeyName  -> 否
%
%   返回 r：resp（1=是，2=否，0=漏答）/ saidYes（1/0/NaN）/ rt / timedOut / tProbeVbl
%
%   ★ 屏幕上不出现任何文字（键义只在指导语里交代），与 A / B 部分一致。

    obLayer = shx_getlayer(L, 'obj', probeFrame, cfg);
    RGB = shx_compose(cfg, [], obLayer, 1, 1, S.bgGray);
    tex = Screen('MakeTexture', S.win, RGB);

    Screen('FillRect', S.win, S.bgGray);
    Screen('DrawTexture', S.win, tex, [], S.dstRect);
    tProbeVbl = Screen('Flip', S.win);

    [resp, rt, timedOut] = shx_yesno(S, cfg, cfg.partC.respMax);

    Screen('Close', tex);
    Screen('FillRect', S.win, S.bgGray);
    Screen('Flip', S.win);

    if resp > 0
        saidYes = double(resp == 1);
    else
        saidYes = NaN;
    end

    r = struct('resp', resp, 'saidYes', saidYes, 'rt', rt, ...
               'timedOut', timedOut, 'tProbeVbl', tProbeVbl, ...
               'probeFrame', probeFrame);
end
