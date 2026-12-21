function out = analyze_adc_static(datadir)
% Code-density DNL/INL recomputed from the exported ramp histogram; compares with Python results.
if nargin < 1, datadir = fullfile(fileparts(mfilename('fullpath')), '..', 'reports', 'data'); end
T = dlmread(fullfile(datadir, 'adc_static_histogram.csv'), ',', 1, 0);   % code,hits,dnl,inl
hits = T(:,2); inner = hits(2:end-1);
dnl = inner / mean(inner) - 1;
raw = cumsum(dnl); k = (0:numel(raw)-1)';
inl = raw - (raw(1) + (raw(end) - raw(1)) * k / (numel(k) - 1));      % end-point corrected
out.dnl_max = max(abs(dnl)); out.inl_max = max(abs(inl));
out.missing = sum(inner <= 0.01 * mean(inner));
d_py = T(2:end-1, 3); i_py = T(2:end-1, 4);
out.max_diff_dnl = max(abs(dnl - d_py)); out.max_diff_inl = max(abs(inl - i_py));
fprintf('--- ADC static (recomputed from histogram CSV) ---\n');
fprintf('max|DNL| %.4f LSB, max|INL| %.4f LSB, missing codes %d\n', out.dnl_max, out.inl_max, out.missing);
fprintf('max |matlab-python| difference: DNL %.2e, INL %.2e LSB\n', out.max_diff_dnl, out.max_diff_inl);
end
