function out = analyze_adc_dynamic(datadir)
% Coherent-sine FFT analysis (SNR/SINAD/THD/ENOB) of the exported ADC codes; compares with Python.
if nargin < 1, datadir = fullfile(fileparts(mfilename('fullpath')), '..', 'reports', 'data'); end
T = dlmread(fullfile(datadir, 'adc_dynamic_codes.csv'), ',', 1, 0);   % sample, vin, code
ref = jsondecode(fileread(fullfile(datadir, 'reference_metrics.json')));
x = T(:,3); N = numel(x); nbits = ref.nbits; M = ref.cycles;
x = x - mean(x);
X = fft(x) / N; P = abs(X(1:N/2+1)).^2; P(2:N/2) = 2 * P(2:N/2); P(1) = 0;
ps = P(M+1);
hb = [];
for h = 2:10
    b = mod(h*M, N); if b > N/2, b = N - b; end
    if b ~= 0 && b ~= M && ~any(hb == b), hb(end+1) = b; end %#ok<AGROW>
end
ph = sum(P(hb+1)); pn = sum(P) - ps - ph;
out.snr = 10*log10(ps/pn); out.sinad = 10*log10(ps/(pn+ph)); out.thd = 10*log10(ph/ps);
app = 2*sqrt(2*ps);
out.enob = (out.sinad - 1.76 + 20*log10(2^nbits/app)) / 6.02;
fprintf('--- ADC dynamic (recomputed from code CSV) ---\n');
fprintf('SNR   %.3f dB (python %.3f)\n', out.snr, ref.snr_db);
fprintf('SINAD %.3f dB (python %.3f)\n', out.sinad, ref.sinad_db);
fprintf('THD   %.3f dB (python %.3f)\n', out.thd, ref.thd_db);
fprintf('ENOB  %.3f bit (python %.3f)\n', out.enob, ref.enob);
out.max_abs_diff = max(abs([out.snr-ref.snr_db, out.sinad-ref.sinad_db, out.enob-ref.enob]));
fprintf('max abs difference: %.2e\n', out.max_abs_diff);
end
