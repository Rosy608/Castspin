function out = shx_staircase(op, a, b)
%SHX_STAIRCASE 一维 1-down/1-up 阶梯：求「合理 / 不合理」的容忍边界。
%
%   为什么用 1-down/1-up
%     错位 Δ 越大，被试越可能答"不合理"。规则：
%       答"不合理" -> 缩小 Δ；答"合理" -> 放大 Δ。
%     这条规则收敛到 P(答"不合理") = 0.50 的点，也就是被试的【容忍边界】。
%     （若想收敛到 70.7%，改成 2-down/1-up，此处特意不用：
%       我们要的是"边界"，不是"高置信觉察点"。）
%
%   用法（与 shx_ang 相同的 op 风格）
%     st            = shx_staircase('init', opts, dir);
%     cur           = shx_staircase('current', st);        % 本次该呈现的 |Δ|（度）
%     [st, isRev]   = shx_staircase('update', st, saidBad);
%     done          = shx_staircase('done', st);
%     res           = shx_staircase('result', st);
%
%   opts 字段：startDeg / stepDeg / nStepPerSize / nRevStop / nRevAvg / maxDeg
%   dir  : +1 = 影子相对物体顺时针偏；-1 = 逆时针偏
%
%   res  : .W（边界，度，正数） .nRev .ok .nTrials .rev

    switch lower(op)
        case 'init'
            opts = a;  dir = b;
            st = struct( ...
                'dir', dir, 'cur', opts.startDeg, ...
                'stepIdx', 1, 'nAtStep', 0, 'nTrials', 0, ...
                'lastMove', 0, ...      % 上一次调整方向：+1 放大 / -1 缩小
                'rev', [], 'histD', [], 'histR', [], 'opts', opts);
            out = st;

        case 'current'
            out = a.cur;

        case 'update'
            st   = a;
            said = logical(b);
            stepV = st.opts.stepDeg;
            step  = stepV(min(st.stepIdx, numel(stepV)));

            % 本次呈现的 Δ（用于事后拟合，记录在 histD）
            st.histD(end+1) = st.dir * st.cur;
            st.histR(end+1) = said;

            % 方向：说"不合理" -> 缩小；说"合理" -> 放大
            if said, move = -1; else, move = +1; end

            % 反转 = 调整方向翻转；反转点的 Δ 就是边界的一次估计
            isRev = (st.lastMove ~= 0) && (move ~= st.lastMove);
            if isRev
                st.rev(end+1) = st.cur;
            end
            st.lastMove = move;

            st.cur = min(max(st.cur + move * step, 0), st.opts.maxDeg);

            % 每走满 nStepPerSize 次，步长换小一档
            st.nAtStep = st.nAtStep + 1;
            if st.nAtStep >= st.opts.nStepPerSize && st.stepIdx < numel(stepV)
                st.stepIdx = st.stepIdx + 1;
                st.nAtStep = 0;
            end
            st.nTrials = st.nTrials + 1;
            out = st;

        case 'done'
            st = a;
            out = numel(st.rev) >= st.opts.nRevStop;
            if nargin >= 3 && ~isempty(b) && st.nTrials >= b, out = true; end

        case 'result'
            st  = a;
            k   = st.opts.nRevAvg;
            ok  = numel(st.rev) >= k;
            if ok
                W = mean(st.rev(end-k+1:end));
            else
                W = NaN;
            end
            out = struct('dir', st.dir, 'W', W, 'nRev', numel(st.rev), ...
                         'ok', ok, 'nTrials', st.nTrials, 'rev', st.rev, ...
                         'histD', st.histD, 'histR', st.histR);

        otherwise
            error('ShadowExp:BadOp', 'shx_staircase: 未知操作 "%s"', op);
    end
end
