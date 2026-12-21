function out = analyze_frequency_response(datadir)
% Re-computes gain @1 kHz, -3 dB bandwidth and 500 kHz attenuation from the exported ngspice AC sweep
% and compares with the Python-side numbers. Works in MATLAB and GNU Octave (no toolboxes).
if nargin < 1, datadir = fullfile(fileparts(mfilename('fullpath')), '..', 'reports', 'data'); end
T = dlmread(fullfile(datadir, 'analog_frequency_response.csv'), ',', 1, 0);
f = T(:,1); g = T(:,3);                       % freq_hz, gain_out_db
ref = jsondecode(fileread(fullfile(datadir, 'reference_metrics.json')));
g1k = interp1(log10(f), g, 3);                % gain at 1 kHz [dB]
i = find(g < g1k - 3 & f > 1e3, 1, 'first');
f3 = 10^interp1(g([i i-1]), log10(f([i i-1])), g1k - 3);
att = g1k - interp1(log10(f), g, log10(500e3));
out.gain_vv = 10^(g1k/20); out.bw_3db_hz = f3; out.atten_500k_db = att;
fprintf('--- frequency response (recomputed from CSV) ---\n');
fprintf('gain @1kHz : %.4f V/V   (python %.4f)\n', out.gain_vv, ref.gain_ac_1k_vv);
fprintf('f-3dB      : %.1f Hz    (python %.1f)\n', out.bw_3db_hz, ref.bw_3db_hz);
fprintf('atten 500k : %.2f dB    (python %.2f)\n', out.atten_500k_db, ref.atten_500k_db);
out.rel_err = max(abs([out.gain_vv/ref.gain_ac_1k_vv, out.bw_3db_hz/ref.bw_3db_hz, out.atten_500k_db/ref.atten_500k_db] - 1));
fprintf('max relative difference: %.2e\n', out.rel_err);
end
