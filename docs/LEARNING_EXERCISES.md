# Learning exercises (for you, not part of the verified project)

None of these have been done yet. They are here so you can review and do them later; AI_USAGE.md will only say you completed one after you tell the AI (or edit it yourself).

Status key: `[ ]` not done.

## Circuits and hand calculation
- [ ] **E1 - Hand-derive the numbers.** From the netlist, compute gm1, the first-stage gain, the second-stage gain, DC gain, UGF = gm1/(2πCc), the SK f0 and Q. Compare with `reports/data/reference_metrics.json`. Explain every discrepancy larger than 10 %.
- [ ] **E2 - Zero nulling.** Set Rz = 0 in `circuits.py`, re-run the open-loop test and read the phase margin. Explain with the RHP zero. Then try Rz = 1/gm6 and 2/gm6.
- [ ] **E3 - Common-mode range.** Re-create the NMOS-input filter buffer. Plot the DC transfer and mark where it breaks; compute the expected limit by hand.
- [ ] **E4 - Monte Carlo offset.** Add random ΔVT to M1/M2 (σ ≈ A_VT/√(WL)), run 200 samples, plot the offset histogram and compare with the ±2 mV spec. Why is the nominal 0.008 mV unrealistic?
- [ ] **E5 - Temperature/supply.** Sweep `TEMP` and VDD (2.7–3.6 V) and report gain, bandwidth, linear range. Which spec fails first?

## Measurement and DSP
- [ ] **E6 - Leakage experiment.** Run the sine test with a non-coherent frequency, with and without a Hann window. Compare SNR/ENOB with the coherent result and explain.
- [ ] **E7 - Prove ΣDNL = 0.** Show why the INL end-point correction is almost a no-op for code-density DNL (see `docs/VERIFICATION.md`). When would it matter (e.g. servo-loop transition levels)?
- [ ] **E8 - Write your own test.** Delete `test_known_dnl_profile_is_recovered_analytically`, rewrite it from the requirement alone, then check that it fails when you break the DNL normalisation.
- [ ] **E9 - Uncertainty budget.** For the offset test on a bench (DMM accuracy, thermal EMF, resolution), write a measurement-uncertainty budget and compare with the ±2 mV limit.

## Diagnosis and ADC
- [ ] **E10 - New fault.** Add a "supply droop" scenario (VDD 3.3 → 2.4 V). Predict which metrics move, run it, and extend `diagnose()` without breaking the other scenarios.
- [ ] **E11 - Combined faults.** Inject two faults at once (e.g. gain error + ADC noise). Does the diagnosis still name both? What rule changes are needed?
- [ ] **E12 - Comparator offset.** Add a comparator offset/noise to `SarADC` and show how INL/DNL patterns change versus capacitor mismatch.

## Tooling
- [ ] **E13 - MATLAB.** Run `matlab/run_all.m` in real MATLAB (if you have access) and note differences from Octave.
- [ ] **E14 - Bench plan on paper.** Draw the bench setup for the ADC dynamic test (generator, filter, clock sync, capture) and list what could make the measured ENOB worse than the ADC's true ENOB.
