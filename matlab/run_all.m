% Runs all analysis scripts and prints a combined summary. MATLAB R2016b+ or GNU Octave >= 7.
here = fileparts(mfilename('fullpath'));
a = analyze_frequency_response();
b = analyze_adc_static();
c = analyze_adc_dynamic();
ok = a.rel_err < 1e-3 && b.max_diff_dnl < 1e-9 && b.max_diff_inl < 1e-9 && c.max_abs_diff < 1e-6;
if ok, fprintf('\nALL MATLAB/Octave cross-checks agree with Python.\n'); else, fprintf('\nMISMATCH between MATLAB/Octave and Python.\n'); end
