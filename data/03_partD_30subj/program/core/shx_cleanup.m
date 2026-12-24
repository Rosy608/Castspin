function shx_cleanup()
%SHX_CLEANUP 出错 / Ctrl+C / 正常结束都执行：复位键盘与屏幕。
%   由 onCleanup(@() shx_cleanup()) 挂在调用者作用域上。

    ShowCursor;
    ListenChar(0);
    try, Screen('CloseAll'); catch, end
    fprintf('已复位键盘与屏幕\n');
end
