function shx_check()
%SHX_CHECK 对 Exp2 全包跑 MATLAB checkcode，报告写到 UTF-8 文件。
%
%   用法
%     matlab -batch "addpath('...\Exp2\tools'); shx_check;"
%
%   ★ MATLAB 控制台默认 GBK，中文经管道捕获会变乱码 —— 所以写文件而不是抓 stdout。
%   ★ -batch 结束时 MATLAB 会 assert 崩溃（退出码非 0），但工作已完成、文件已写出。

    here = fileparts(mfilename('fullpath'));
    root = fileparts(here);
    subs = {'', 'core', 'partA', 'partB', 'partC', 'analysis', 'tools'};

    outFile = fullfile(root, '_check_report.txt');
    fid = fopen(outFile, 'w', 'n', 'UTF-8');
    if fid < 0, error('ShadowExp:CannotWrite', '无法写报告: %s', outFile); end
    w = @(s) fwrite(fid, unicode2native(s, 'UTF-8'));

    w(sprintf('Exp2 checkcode 报告\n包根目录: %s\n时间: %s\n\n', root, datestr(now)));

    total = 0;  nErr = 0;
    for si = 1:numel(subs)
        d = fullfile(root, subs{si});
        if ~exist(d, 'dir'), continue; end
        files = dir(fullfile(d, '*.m'));
        if isempty(files), continue; end
        w(sprintf('--- %s ---\n', ternary(isempty(subs{si}), '(root)', subs{si})));
        for i = 1:numel(files)
            msgs = checkcode(fullfile(d, files(i).name), '-struct');
            total = total + numel(msgs);
            w(sprintf('%-34s %3d 条\n', files(i).name, numel(msgs)));
            for k = 1:numel(msgs)
                w(sprintf('    L%-5d %s\n', msgs(k).line, msgs(k).message));
            end
        end
        w(sprintf('\n'));
    end
    w(sprintf('TOTAL MESSAGES: %d\n', total));
    fclose(fid);

    fprintf('检查完成：%d 条消息。报告: %s\n', total, outFile);
    if nErr > 0
        fprintf('发现 %d 处需要处理的问题。\n', nErr);
    end
end

function s = ternary(c, a, b)
    if c, s = a; else, s = b; end
end
