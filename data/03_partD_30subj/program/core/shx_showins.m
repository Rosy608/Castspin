function shx_showins(S, cfg, fileBase, lines)
%SHX_SHOWINS 显示指导语。查找顺序：
%     1) <fileBase>_odd.jpg / <fileBase>_even.jpg（按被试编号奇偶）
%     2) <fileBase>.jpg
%     3) 内置文字版（lines）
%   显示后等一次按键。
%
%   ★ 图片一律【原图直出】，不在上面叠加任何文字（本项目既定约定）。

    cands = {};
    n = str2double(regexprep(cfg.subID, '\D', ''));
    if ~isnan(n)
        if mod(n, 2) == 1
            cands{end+1} = [fileBase '_odd.jpg'];  %#ok<AGROW>
        else
            cands{end+1} = [fileBase '_even.jpg']; %#ok<AGROW>
        end
    end
    cands{end+1} = [fileBase '.jpg'];

    for i = 1:numel(cands)
        insPath = fullfile(cfg.picDir, cands{i});
        if ~exist(insPath, 'file'), continue; end
        img = imread(insPath);
        if size(img, 3) == 1, img = repmat(img, 1, 1, 3); end
        tex = Screen('MakeTexture', S.win, img);
        Screen('FillRect', S.win, cfg.screen.bgGray);
        sz = [size(img,2), size(img,1)];
        sc = min(S.screenX/sz(1), S.screenY/sz(2));
        Screen('DrawTexture', S.win, tex, [], ...
            CenterRectOnPointd([0 0 sz*sc], S.screenX/2, S.screenY/2));
        Screen('Flip', S.win);
        Screen('Close', tex);
        shx_waitkey(cfg);
        return;
    end

    if nargin < 4 || isempty(lines)
        lines = {'（缺少指导语图片与文字）', '', '按任意键继续'};
    end
    shx_text(S, lines);
    shx_waitkey(cfg);
end
