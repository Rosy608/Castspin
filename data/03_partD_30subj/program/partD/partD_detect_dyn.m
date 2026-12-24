function R = partD_detect_dyn(S, cfg, L, isSmoke)
%PARTD_DETECT_DYN 动态版失配觉察任务 —— 在【运动过程中】能不能看出影子偏了？
%
%   为什么要再做一个动态版
%     静态版（partD_detect.m）是聚焦注意 + 静止画面 + 明确提问，
%     而主任务是分心 + 影子只出现 500 ms 且随后被掩蔽。静态版仍然更容易，
%     所以它只能支持「小偏移在主任务里肯定也看不见」这个方向，
%     不能支持「大偏移在主任务里也看见了」。
%     动态版把刺激条件对齐到主任务，才能补上后半句。
%
%   与静态版的唯一差别 = 有没有运动
%     · 静态版：物体+影子静止 500 ms -> 空屏 -> 提问
%     · 动态版：物体+影子按主任务参数转动 500 ms -> 消失 -> 掩蔽 -> 提问
%     两者总呈现时长相同（都取 cfg.partD.motionMs），只差「有没有运动」。
%     两者 Δ 档位、试次数、按键、问句语义完全一致，构成 2(静态/动态) x 4(Δ) 设计。
%
%   ★ 只用【长杆】，不做变短
%     短杆条件下影子是按长杆渲染的（只有一套影子素材），物体与影子的形状
%     本来就不匹配，与 Δ 无关。若动态版也用短杆，「对得上」这个正确答案就不成立，
%     觉察指标无法解释。故这里固定用长杆，物体与影子在 Δ=0 时几何自洽。
%
%   返回 R：每试次一行
%     .trial .deltaDeg .trueSame .resp .saidNo .rt .timedOut
%     .stopFrame .shdFrame .light .nObjFrames .motionMs

    dc = cfg.partD.detectDyn;
    R  = repmat(struct(), 0, 1);

    if ~isfield(dc, 'on') || ~dc.on
        return
    end

    Ky  = KbName(dc.keyYes);
    Kn  = KbName(dc.keyNo);
    Ke  = KbName(cfg.resp.allowQuit);
    nF  = cfg.lib.nFrames;

    % 冒烟测试时每档压到 2 次
    nPer = dc.nPerLevel;
    if isSmoke, nPer = min(nPer, 2); end
    nT = numel(dc.deltas) * nPer;

    % 运动帧数：与主任务完全同一套推算方式
    nObj = max(2, round(cfg.partD.motionMs/1000 / S.ifi));

    shx_say(cfg, '=== 动态失配觉察 === %d 试次（%d 档 x %d）| 运动 %d ms / %d 帧', ...
        nT, numel(dc.deltas), nPer, cfg.partD.motionMs, nObj);

    if ~isSmoke
        try
            Screen('TextFont', S.win, 'Microsoft YaHei');
            Screen('TextSize', S.win, round(S.screenY * 0.034));
        catch
        end
        shx_text(S, {'再做一个小任务', '', ...
                     '这次物体是【动】的：它会转动一下，然后消失', '', ...
                     '请判断：刚才那个影子是这个物体投下的吗？', '', ...
                     sprintf('%s = 是        %s = 否', dc.keyYes, dc.keyNo), '', ...
                     '准备好后按任意键开始'});
        KbReleaseWait;
        shx_waitkey(cfg);
    end

    % ---- 试次表：Δ 均衡 + 起点帧/光照按格点配平（详见 partD_detect_table）----
    %   ★ 旧做法每试次独立抽起点帧 → Δ×朝向 χ²(21)=172.2, p=9.8e-26。
    ph = 0;
    if isfield(cfg.partD, 'orientPhase') && ~isempty(cfg.partD.orientPhase)
        ph = cfg.partD.orientPhase;
    end
    [Tl, exact] = partD_detect_table(dc, cfg.partD.lights, nPer, ph);
    if exact
        shx_say(cfg, '[觉察-动态] 起点帧 %d 格点 / 每档 %d 次 → 每档遍历全部格点一次（严格配平）', ...
            numel(dc.startFrameList), nPer);
    else
        shx_say(cfg, '[觉察-动态] 起点帧 %d 格点 / 每档 %d 次 → 未严格配平（练习/冒烟可接受）', ...
            numel(dc.startFrameList), nPer);
    end

    for i = 1:numel(Tl)
        dv       = Tl(i).deltaDeg;
        startF   = Tl(i).fObj;
        lightDir = Tl(i).light;

        objF = shx_sweep(cfg, startF, cfg.partD.sweepDeg, nObj);
        stopF = objF(end);
        dFr   = round(dv);
        % 与主任务同一符号约定：顺时针为正 -> 影子帧要减 Δ
        fShd  = mod(stopF - 1 - dFr, nF) + 1;

        % ---- 1. 注视 ----
        vbl = shx_fixation(S, cfg, []);

        % ---- 2. 运动：逐帧建纹理后整段播放（与 partD_run 的 runTrial 同一做法）----
        tex = nan(1, nObj);
        for k = 1:nObj
            f   = objF(k);
            ob  = shx_getlayer(L, 'obj', f, cfg);
            sh  = shx_getlayer(L, ['shd' lightDir], mod(f - 1 - dFr, nF) + 1, cfg);
            img = shx_compose(cfg, sh, ob, 1, 1, S.bgGray);
            tex(k) = Screen('MakeTexture', S.win, img);
        end
        [~, vblLast, ~] = shx_playtex(S, tex, S.dstRect, vbl);
        Screen('Close', tex);

        % ---- 3. 消失 + 后向掩蔽（与主任务一致）----
        Screen('FillRect', S.win, S.bgGray);
        vbl = Screen('Flip', S.win, vblLast);
        if cfg.stim.maskDur > 0
            vbl = shx_playmask(S, cfg, vbl);
        end

        % ---- 4. 空屏（可调，默认 0 = 掩蔽后立刻提问）----
        blankEnd = GetSecs + dc.blankMs/1000;
        while GetSecs < blankEnd
            Screen('FillRect', S.win, S.bgGray);
            vbl = Screen('Flip', S.win, vbl + 0.5*S.ifi);
        end

        % ---- 5. 提问 + 等反应 ----
        Screen('FillRect', S.win, S.bgGray);
        DrawFormattedText(S.win, '刚才那个影子是这个物体投下的吗？', 'center', ...
            S.screenY/2 - S.screenY*0.10, [0 0 0]);
        DrawFormattedText(S.win, sprintf('%s = 是        %s = 否', dc.keyYes, dc.keyNo), ...
            'center', S.screenY/2 + S.screenY*0.02, [60 60 60]);
        Screen('Flip', S.win);

        resp = 0; rt = NaN; tOut = false;
        t0 = GetSecs;
        KbReleaseWait;
        while true
            [kd, ~, kc] = KbCheck;
            if kd
                if kc(Ke), error('ShadowExp:Aborted', '被试按下了 ESC。'); end
                if kc(Ky), resp = 1; rt = GetSecs - t0; break; end   % 是
                if kc(Kn), resp = 2; rt = GetSecs - t0; break; end   % 否
            end
            if (GetSecs - t0) > dc.respMax
                tOut = true; break
            end
            WaitSecs(0.01);
        end

        rec = struct();
        rec.trial       = i;
        rec.subID       = cfg.subID;
        rec.cond        = sprintf('detectdyn_%g', dv);
        rec.deltaDeg    = dv;
        rec.trueSame    = (abs(dv) < 1e-9);
        rec.resp        = resp;                 % 1=是 2=否 0=超时
        rec.saidNo      = (resp == 2);
        rec.rt          = rt;
        rec.timedOut    = tOut;
        rec.stopFrame   = stopF;
        rec.shdFrame    = fShd;
        rec.light       = lightDir;
        rec.nObjFrames  = nObj;
        rec.motionMs    = cfg.partD.motionMs;
        rec.blankMs     = dc.blankMs;
        rec.isPractice  = false;
        rec.timeStamp   = datestr(now, 'yyyy-mm-dd HH:MM:SS');

        if isempty(R), R = rec; else, R(end+1) = rec; end %#ok<AGROW>

        if ~isSmoke && mod(i, 20) == 0
            shx_say(cfg, '  动态觉察 %d / %d', i, numel(Tl));
        end
    end

    if ~isSmoke
        shx_text(S, {'这部分结束', '', '按任意键继续'});
        KbReleaseWait;
        shx_waitkey(cfg);
    end
end
