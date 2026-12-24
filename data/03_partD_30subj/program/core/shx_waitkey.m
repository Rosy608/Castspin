function keyName = shx_waitkey(cfg)
%SHX_WAITKEY 等任意键（除 ESC）。返回按键名。
%   ★ 内部先 KbReleaseWait，避免上一次按键的残留被立刻读到。
%   ★ 自动应答模式下（仅冒烟测试）直接返回，不等键。

    if isfield(cfg.mode, 'autoRespond') && cfg.mode.autoRespond
        keyName = 'auto';
        WaitSecs(0.05);
        return;
    end

    KbReleaseWait;
    keyName = '';
    while isempty(keyName)
        [kd, ~, kc] = KbCheck;
        if kd
            if kc(KbName(cfg.resp.allowQuit))
                error('ShadowExp:Aborted', '被试/主试按下了 %s，实验中断。', cfg.resp.allowQuit);
            end
            names = KbName(find(kc));
            if ischar(names), keyName = names; else, keyName = names{1}; end
        end
        WaitSecs(0.005);
    end
end
