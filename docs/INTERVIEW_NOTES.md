# Interview preparation notes

> Preparation material, **drafted by the AI**. It is not a record of anything you have done. Read it, check the claims against the code and rewrite the answers in your own words. Numbers are from the committed run (`reports/`).

## A. The project in 30 seconds
"AnalogScope is a simulation-based validation lab. A transistor-level sense amplifier and Sallen-Key filter run in ngspice; an 8-bit SAR ADC is a behavioral Python model. Python automates the measurements I'd do on a bench (gain, offset, bandwidth, noise, clipping, INL/DNL, missing codes, SNR/SINAD/ENOB), checks them against my own illustrative specs, injects faults, and diagnoses them from the measurements alone. 40 tests plus seeded-bug checks. It's all simulation: generic level-1 models, no silicon, no lab."

## B. Design and circuits
1. **Why a two-stage Miller op-amp?** Gain: first stage gm1·(ro2‖ro4) ≈ 290 (hand, level-1 numbers) × second stage gm6·(ro6‖ro7) ≈ 120 (unloaded) → ≈ 91 dB by hand vs. 92.6 dB simulated (5 pF test load). With a resistive load such as the feedback network the second-stage gain, and so the total, is much lower. At G = 5 the simulated closed-loop gain error is 0.02 %. Miller capacitance Cc = 20 pF moves the dominant pole: UGF = gm1/(2π Cc) ≈ 4.2 MHz.
2. **Why Rz in series with Cc?** Cc creates a right-half-plane zero at gm6/Cc; Rz ≈ 1/gm6 (330 Ω) moves it to infinity/left plane. Simulated phase margin 88° (NMOS), 90° (PMOS buffer).
3. **How do I get zero systematic offset?** Choose (W/L)6/(W/L)4 = I6/I4 so Vsg6 = Vsg4. Real silicon still has random mismatch; I did not model it (the 0.008 mV is not realistic).
4. **Why a second, PMOS-input op-amp for the filter?** My first version used the NMOS one and the DC sweep showed the output stopped following below 0.6 V: an NMOS pair needs Vcm > Vgs + Vdsat(tail) ≈ 0.85 V. The PMOS-input version reaches 0.03 V. (Cost: its upper limit is 2.6 V; I check the 0.25–2.25 V window is covered.)
5. **Filter**: unity-gain Sallen-Key, f0 = 1/(2πR√(C1C2)) = 105 kHz, Q = √(C1C2)/(2C2) = 0.73 → maximally-flat-ish; simulated −3 dB at 107 kHz, 28.8 dB down at 500 kHz.
6. **Why behavioral for the ADC?** A full SAR (comparator, capacitor array, switches) is a project of its own, and a behavioral model lets me inject exactly known non-idealities (bit-weight error, noise, reference error) and check my test methods against theory. The limitation: its non-idealities are assumptions.

## C. Measurements
7. **Input-referred offset**: output at Vin = Vmid minus Vmid, divided by gain. In the lab I'd use a DMM, not a scope.
8. **Noise**: ngspice `.noise` gives densities; I integrate S² over 10 Hz–1 MHz (log-frequency trapezoid). Verified against 4kTR for a resistor within 2 %. On a bench, 40 µVrms is below the noise floor of most scopes: measure the instrument first and subtract in quadrature, or use a low-noise preamp/spectrum analyser.
9. **DNL/INL (code density)**: ramp beyond full scale, histogram, DNL = H(k)/mean(H) − 1, INL = Σ DNL. Over-range matters: with a 4 LSB offset a too-short ramp gave DNL 0.9 instead of 0.2 (a bug I hit). Missing code ⇔ DNL = −1 (histogram bin empty).
10. **Coherent sampling**: choose M cycles in N samples with M odd and gcd(M,N) = 1 (127 in 4096) → each sample sees a different phase, the tone sits on one bin, no window is needed, no leakage. Non-coherent sampling needs a window and loses accuracy.
11. **SNR vs SINAD vs THD vs ENOB**: SNR excludes harmonics; SINAD includes them; THD = harmonic power/signal; ENOB = (SINAD − 1.76 + 20·log10(FS/A))/6.02 (the last term corrects for sub-full-scale amplitude). Ideal 8-bit at −0.5 dBFS: 49.4 dB → my model gives 49.5 dB, ENOB 8.01.
12. **How do I check my own test code?** Analytic circuits (RC filter, resistor noise), ideal-ADC theory, a known-DNL profile, and a mutation check (10 seeded bugs, all caught). A finding: INL end-point correction is nearly a no-op for histogram-derived DNL (ΣDNL = 0).

## D. Troubleshooting / validation thinking
13. **Chain ENOB is low: what do you do?** Isolate: (a) analog block alone with the ADC disconnected: gain, offset, noise, BW, clipping; (b) ADC alone with a clean source: ramp (static) and sine (dynamic); (c) compare. That is exactly how `faults.diagnose` is organised.
14. **How do you tell an amplifier gain error from an ADC reference error?** Both change the end-to-end gain. The analog `.ac` gain test shows 5.4 V/V for the first and 5.0 for the second; the ADC ramp shows +6.3 % gain error for the second only.
15. **ADC noise vs. analog noise?** Analog `.noise` integrated rms (318 µVrms in the fault case, below the ADC's own noise, so it barely changed system ENOB: 7.63 vs 7.61) vs. ADC-alone SNR with an ideal sine (36.9 dB in the ADC-noise fault).
16. **Why does the reference error fail SINAD but not SNR?** The −0.5 dBFS sine exceeds the shrunken range and clips → harmonics; SNR (harmonics excluded) stays 46.7 dB.
17. **Limits of the diagnosis**: nine single-fault scenarios, rules by the author, no statistics, no multiple faults, no measurement uncertainty. It demonstrates the method.

## E. Bench plan
18. See `docs/LAB_PROCEDURES.md`: for each test, instrument, computation, pitfalls (probe loading, source quality for ADC tests, 10 MHz sync for coherence, scope noise floor). None of it was executed.

## F. Honest answers to hard questions
19. **"Did you measure this?"** No. Simulation only, generic models.
20. **"Are those the SolarEdge specs?"** No, they're illustrative limits I wrote.
21. **"Why does everything pass?"** The limits were set after seeing the nominal run. What matters is that each fault trips the right limit and the tests catch seeded bugs.
22. **"What did you use AI for?"** The whole implementation was AI-assisted; see AI_USAGE.md, including the bugs it made and how they were found. (Only claim understanding you have; use the learning exercises.)
23. **"What would you do next?"** Monte Carlo of mismatch for offset/INL distributions, PVT corners, a real open PDK (e.g. SKY130 as in PowerLens), a transistor-level SAR comparator, jitter and sample-and-hold settling, uncertainty budgets for the bench plan.

## G. Context for a power-electronics employer (do not over-claim)
Current/voltage sensing chains in power conversion also need amplifier + anti-alias filter + ADC, and characterization of gain, offset, noise, linearity and ENOB. This project exercises that *kind* of work in simulation. It says nothing about any company's actual designs.
