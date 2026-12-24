function R = partD_detect(S, cfg, L, isSmoke)
%PARTD_DETECT 失配觉察任务 —— 被试能不能看出影子与物体不匹配？
%
%   为什么要有这个任务
%     只看 w 降不降，分不清两种完全相反的情况：
%       (a) 影子偏移 10° 根本没被察觉，所以它作为线索就是没用
%       (b) 偏移被看出来了，被试主动忽略影子 —— 这是"策略"，不是"没信息"
%     这个任务直接测出「能看出不匹配的最小偏移」，把两种解释分开。
%
%   为什么放在主任务【之后】
%     先问影子是否匹配，会让被试带着"影子可能是偏的"这个念头进入主任务，
%     人为压低 w。放在后面，主任务保持干净；觉察阈限本身不受先后顺序影响太多。
%
%   流程（每个试次）
%     注视 -> 静态呈现物体+影子 viewMs -> 空屏 -> 回答"是"或"否"
%       问句：这个影子是这个物体投下的吗？
%       f = 是（与主任务同一套键）
%       j = 否
%
%   返回 R：每试次一行
%     .cond .deltaDeg .saidNo .rt .timedOut .objFrame .light

    dc = cfg.partD.detect;
    R  = repmat(struct(), 0, 1);

    if ~isfield(dc, 'on') || ~dc.on
        return
    end

    Ky  = KbName(dc.keyYes);
    Kn  = KbName(dc.keyNo);
    Ke  = KbName(cfg.resp.allowQuit);
    nF  = cfg.lib.nFrames;

    % 冒烟测试时把每档试次压到 2，否则一次自检要跑满 160 试次。
    nPer = dc.nPerLevel;
    if isSmoke, nPer = min(nPer, 2); end
    nT  = numel(dc.deltas) * nPer;

    shx_say(cfg, '=== 失配觉察任务 === %d 试次（%d 档 x %d）', ...
        nT, numel(dc.deltas), nPer);

    if ~isSmoke
        try
            Screen('TextFont', S.win, 'Microsoft YaHei');
            Screen('TextSize', S.win, round(S.screenY * 0.034));
        catch
        end
        shx_text(S, {'接下来有一个小任务', '', ...
                     '屏幕上会出现物体和它的影子', '', ...
                     '请判断：这个影子是这个物体投下的吗？', '', ...
                     sprintf('%s = 是        %s = 否', ...
                             dc.keyYes, dc.keyNo), '', ...
                     '准备好后按任意键开始'});
        KbReleaseWait;
        shx_waitkey(cfg);
    end

    % ---- 试次表：Δ 均衡 + 起点帧/光照按格点配平（详见 partD_detect_table）----
    %   ★ 旧做法每试次独立抽起点帧，每档只抽 20 次而格点有 40 个，
    %     于是各 Δ 档覆盖的朝向集合不同 —— 实测 Δ×朝向 χ²(21)=164.8, p=2.5e-24。
    ph = 0;
    if isfield(cfg.partD, 'orientPhase') && ~isempty(cfg.partD.orientPhase)
        ph = cfg.partD.orientPhase;
    end
    [Tl, exact] = partD_detect_table(dc, cfg.partD.lights, nPer, ph);
    if exact
        shx_say(cfg, '[觉察-静态] 起点帧 %d 格点 / 每档 %d 次 → 每档遍历全部格点一次（严格配平）', ...
            numel(dc.startFrameList), nPer);
    else
        shx_say(cfg, '[觉察-静态] 起点帧 %d 格点 / 每档 %d 次 → 未严格配平（练习/冒烟可接受）', ...
            numel(dc.startFrameList), nPer);
    end

    for i = 1:numel(Tl)
        dv       = Tl(i).deltaDeg;
        fObj     = Tl(i).fObj;
        lightDir = Tl(i).light;

        % ---- 1. 注视 ----
        vbl = shx_fixation(S, cfg, []);

        % ---- 2. 静态画面：物体 + 影子（影子偏 dv 度）----
        ob = shx_getlayer(L, 'obj', fObj, cfg);
        fShd = mod(fObj - 1 - round(dv), nF) + 1;
        sh   = shx_getlayer(L, ['shd' lightDir], fShd, cfg);
        img  = shx_compose(cfg, sh, ob, 1, 1, S.bgGray);
        tex  = Screen('MakeTexture', S.win, img);
        Screen('FillRect', S.win, S.bgGray);
        Screen('DrawTexture', S.win, tex, [], S.dstRect);
        vbl = Screen('Flip', S.win, vbl);
        Screen('Close', tex);
        % 保持 viewMs
        while (GetSecs - vbl) < dc.viewMs/1000
            [~, ~, kc] = KbCheck;
            if kc(Ke), error('ShadowExp:Aborted', '被试按下了 ESC。'); end
            WaitSecs(0.01);
        end

        % ---- 3. 空屏 + 提示 + 等反应 ----
        Screen('FillRect', S.win, S.bgGray);
        DrawFormattedText(S.win, '这个影子是这个物体投下的吗？', 'center', ...
            S.screenY/2 - S.screenY*0.10, [0 0 0]);
        DrawFormattedText(S.win, sprintf('%s = 是        %s = 否', ...
            dc.keyYes, dc.keyNo), 'center', ...
            S.screenY/2 + S.screenY*0.02, [60 60 60]);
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
        rec.trial          = i;
        rec.subID          = cfg.subID;
        rec.cond           = sprintf('detect_%g', dv);
        rec.deltaDeg       = dv;
        rec.trueSame       = (abs(dv) < 1e-9);  % 真实情况：影子是否真属于该物体
        rec.resp           = resp;              % 1=是 2=否 0=超时
        rec.saidNo         = (resp == 2);
        rec.rt             = rt;
        rec.timedOut       = tOut;
        rec.objFrame       = fObj;
        rec.shdFrame       = fShd;
        rec.light          = lightDir;
        rec.viewMs         = dc.viewMs;
        rec.isPractice     = false;
        rec.timeStamp      = datestr(now, 'yyyy-mm-dd HH:MM:SS');

        if isempty(R), R = rec; else, R(end+1) = rec; end %#ok<AGROW>

        if ~isSmoke && mod(i, 30) == 0
            shx_say(cfg, '  觉察任务 %d / %d', i, numel(Tl));
        end
    end

    if ~isSmoke
        shx_text(S, {'这部分结束', '', '按任意键继续'});
        KbReleaseWait;
        shx_waitkey(cfg);
    end
end
