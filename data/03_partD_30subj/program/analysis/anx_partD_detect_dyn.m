function T = anx_partD_detect_dyn(cfg, subID, varargin)
%ANX_PARTD_DETECT_DYN 动态版失配觉察分析（运动过程中能否看出影子偏了）
%
%   与静态版共用同一套计算，只是换数据 tag 与标题。
%   想看两者对比用 anx_partD_detect_compare。
%
%   用法
%     T = anx_partD_detect_dyn(experiment_config(), '001')

    T = anx_partD_detect(cfg, subID, 'tag', 'partD_detect_dyn', ...
                         'label', '动态', varargin{:});
end
