function shx_text(S, lines, color)
%SHX_TEXT 在屏幕上居中显示若干行文字并 Flip。lines 为 cell 数组。
%   color 可选，默认 [0 0 0]。

    if nargin < 3 || isempty(color), color = [0 0 0]; end
    if ischar(lines), lines = {lines}; end

    Screen('FillRect', S.win, S.bgGray);
    lh = round(S.screenY * 0.035);
    y0 = S.screenY/2 - lh * numel(lines) / 2;
    for i = 1:numel(lines)
        DrawFormattedText(S.win, lines{i}, 'center', y0 + lh*(i-1), color);
    end
    Screen('Flip', S.win);
end
