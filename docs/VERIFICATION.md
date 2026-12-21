# Verification: what is tested, what the tests do and do not prove

Raw logs: [`test_results.txt`](test_results.txt) (41 passed), [`mutation_results.txt`](mutation_results.txt) (10/10 killed), [`../matlab/octave_run_log.txt`](../matlab/octave_run_log.txt).

## Test suite (41 tests, `make test`, ≈ 9 s)

| File | Tests | What it checks |
|---|---:|---|
| `test_adc_model.py` | 11 | Ideal ADC = floor quantizer and clips; ideal DNL/INL ≈ 0; **ideal SNR within 0.7 dB of 6.02N + 1.76 − 0.5 dB and ENOB 8.0 ± 0.1**; DSP recovers a known 40 dB SNR (±0.6 dB) and a known −40 dB 3rd harmonic (±0.05 dB); coherence helper; missing-code count equals an independent "codes never produced" count; reference error → gain error 5.26 %; offset of 3 LSB measured as 3.0 ± 0.05; noise of 1 LSB lowers SNR by the predicted 11.1 dB (±0.8); **known DNL profile from a +0.5 LSB MSB weight error recovered analytically** (DNL(127) = +0.5, INL ≈ ±0.25); **ENOB invariant with amplitude** (−6 dBFS → 8.0 ± 0.15) |
| `test_spice_methodology.py` | 6 | **Analytic circuits through the real ngspice runner**: RC low-pass AC vs. 1/(1+jf/fc) (error < 1e-4) and its −3 dB point; resistive divider DC (1e-9); **thermal noise of a 5 kΩ node vs. √(4kTR) within 2 %**; noise integrator vs. closed form; 1/f band edge (analytic, catches the ngspice-44 noise gap); runner raises on a broken netlist |
| `test_frontend.py` | 7 | Gain 5.0 ± 0.5 % and AC = DC gain; roll-off 34 … 45 dB at 1 MHz, no peaking, BW vs. analytic SK f0 ± 8 %; phase margins > 60°; linear range covers the ADC window and clips at the 3.3 V supply; **transient amplitude equals AC gain × input (2 %)**; noise plausibility (1/f present, white floor); nominal passes every spec and diagnoses nothing |
| `test_faults.py` | 12 | Each of 9 scenarios diagnosed correctly; each fault moves its metric by the expected amount; `diagnose()` depends only on the metric dict; no false positives on nominal |
| `test_regression.py` | 2 | Nominal metrics vs. committed golden JSON (tolerances 2 % generally, 5 % for noise, absolute for offset); behavioral ADC results bit-exact |
| `test_reports.py` | 3 | Files exist, Excel ↔ CSV PASS/FAIL consistent, README sheet carries the disclaimer, CSV round-trip equals in-memory values |

## Strength of the tests (`make mutation`)

Ten deliberate bugs were seeded one at a time into a temporary copy (SAR threshold shifted, DNL normalised wrongly, INL end-point correction removed, missing-code detector disabled, ENOB amplitude term dropped, harmonics not separated, −3 dB search at −6 dB, offset not input-referred, noise band edge moved, a diagnosis rule disabled). **All 10 were caught**; `mutation_results.txt` names the first test that failed for each. This is a bug-detection check, not a coverage metric.

Two honest notes on that result:

* The first run showed that three of the ADC mutants (DNL normalisation, ENOB amplitude term, INL end-point) were caught *only* by the golden regression, i.e. no direct behavioural test existed. I added two analytic tests (a known DNL profile from a +0.5 LSB MSB weight error; ENOB invariance with amplitude); the DNL and ENOB mutants are now caught directly.
* The INL end-point mutant is still caught only by the bit-exact regression (1e-9). Reason: for histogram-derived DNL, ΣDNL = 0 by construction, so the end-point correction changes INL by only ≈ 0.002 LSB. It is nearly an equivalent mutant, and no behavioural test at a sensible tolerance can distinguish it.

Test-suite findings during development (real bugs the tests exposed in the first draft): `sine_analysis` returned NaN for a noise-free pure sine (float residue) → fixed with a guard; a ramp that covered only ±2 LSB distorted DNL when the ADC offset was 4 LSB (DNL 0.9 instead of 0.2) → ramp over-range increased to ±16 LSB, now tested.

Regression sensitivity (manual negative control): R2 +3 %, ΔVT +0.5 mV, or SK C1 +5 % each make the golden comparison fail on the affected metrics. A < 2 % change of a non-noise metric is below the tolerance and would not be flagged.

## Cross-check in MATLAB/Octave

`matlab/*.m` recompute gain, −3 dB point, 500 kHz attenuation, DNL/INL, missing codes, SNR/SINAD/THD/ENOB from the exported CSVs. In GNU Octave 8.4.0 the differences from Python are ≤ 1.3e-10 (dynamic) and exactly 0 for the rest. **Executed in Octave, not MATLAB.** Because the same algorithms are re-implemented, this validates the CSV export and the implementation, not the methods themselves (those are validated against theory above).

## ngspice version dependence (found by CI)

The committed numbers and the golden file come from **ngspice 42**. GitHub's CI runner and Streamlit Cloud install **ngspice 44.2**. Everything deterministic (gain, bandwidth, offset, linear range, phase margin, all transient results) agrees within the regression tolerances, but **noise differs**: on 44.2 the level-1 flicker term from my KF coefficient is not applied, so input noise at 1 kHz is 16 nV/√Hz (white floor) instead of 49 nV/√Hz and output noise is 32.0 instead of 39.7 µVrms (still PASS against the 150 µV limit; the noise fault is still diagnosed). I did not debug ngspice's internals. The tests therefore treat noise with a 30 % tolerance when the major ngspice version differs from the golden's, and the dashboard shows whatever the installed ngspice produces. Treat the absolute noise numbers as ngspice-version dependent and illustrative.

## What this does NOT verify

* Agreement with real silicon or any real op-amp/ADC: no such data was used.
* Process/temperature/mismatch behaviour of the analog block (single nominal corner; no Monte Carlo).
* That the specs are the right specs: they are illustrative.
* Fault-diagnosis coverage beyond the 8 hand-chosen single faults; combined faults were not studied.
* Level-1 transistor-model accuracy; ngspice solver accuracy was only spot-checked on analytic circuits.
