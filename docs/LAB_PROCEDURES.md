# Measurement procedures: simulation and how they map to a real bench

> **Nothing in this document was measured on hardware.** Section A is what this repository actually runs. Section B describes how the *corresponding* experiments *could* be performed in a laboratory, written from general measurement practice. It is a plan, not a result. Nothing in B has been executed.

## A. Reproducing the simulated measurements

```bash
pip install -r requirements.txt && sudo apt install ngspice
python -m analogscope.report reports        # runs every test below for 9 scenarios, writes reports/
python -c "from analogscope.pipeline import run_scenario; r=run_scenario('amp_gain'); print(r['specs']); print(r['findings'])"
ngspice -b netlists/frontend_ac.cir          # a single analysis in plain ngspice (writes ac_out.dat)
```

Every run is deterministic: ngspice is deterministic and the behavioral ADC is seeded (`ADCParams.seed`). Versions are recorded in `reports/provenance.json`.

## B. Mapping each test to a bench experiment (plan only)

Equipment: bench **power supply** (3.3 V, current-limited), **waveform generator** (arbitrary, with sync output / 10 MHz reference), **oscilloscope** (≥ 100 MHz, ≥ 8-bit, FFT and averaging), **DMM** (≥ 6½ digits preferable), low-capacitance probes, a board with the amplifier/filter and an 8-bit ADC (or ADC evaluation board) and a logic analyser or capture board for the codes.

| # | Simulated test | Bench experiment | Instruments | Computation / pass criterion | Typical pitfalls |
|---|---|---|---|---|---|
| 1 | Supply & bias check (operating point `.op`) | Apply 3.3 V with current limit; measure VDD, Vmid and the op-amp output with inputs at Vmid | PSU, DMM | Output near Vmid; supply current compare with the simulated 0.74 mA (two op-amps + bias) | Missing decoupling → oscillation; check with scope |
| 2 | Gain @1 kHz (`.ac`) | Sine at 1 kHz, 100 mVpp around Vmid; measure input and filter output | Generator, scope (same probes type, same coupling) | G = Vout,pp / Vin,pp; compare 4.90 … 5.10 | 50 Ω source/load mismatch, probe loading (10× probe ≈ 10 pF), generator amplitude accuracy; calibrate with both probes on the same signal |
| 3 | Frequency response, −3 dB (`.ac`) | Sweep 10 Hz … 10 MHz at constant amplitude; log Vout/Vin | Generator sweep, scope cursors or DMM AC | f at gain = G1k − 3 dB; atten @500 kHz | Keep amplitude small (no slew/clipping); probe bandwidth; generator flatness |
| 4 | Offset (`.dc` at Vin = Vmid) | Short input to Vmid reference, measure output DC; divide by gain | DMM (not the scope) | Vos,in = (Vout − Vmid)/G; ±2 mV | Thermal EMFs, DMM input range; allow settling; repeat after warm-up; flip/average; measure Vmid itself |
| 5 | Clipping / linear range (`.dc` sweep) | Slowly ramp or step the input DC (DMM on input and output), or large low-frequency triangle on the scope in XY | Generator (triangle 100 Hz), scope XY, DMM | Output range where deviation from the best-fit line ≤ 1 LSB (9.8 mV) | Ramp too fast adds filter distortion; don't exceed absolute-max ratings |
| 6 | Noise (`.noise`) | Input terminated with the source impedance; scope AC-coupled with bandwidth limit and long averaging, or FFT; ideally a spectrum analyser / low-noise preamp | Scope (or SA), shielded enclosure | rms over 10 Hz … 1 MHz ≤ 150 µV; compare with the 8-bit scope's own noise floor | **The scope's noise floor (several hundred µV at high sensitivity) may exceed the signal**: measure the instrument alone first and subtract in quadrature; ground loops, mains pick-up |
| 7 | Op-amp stability (open-loop `.ac`) | Step response of the closed loop (small square wave): overshoot and ringing; or loop-gain measurement with an injection resistor | Generator, scope | Overshoot < ~10 % ↔ PM ≳ 60° (rule of thumb) | Probe capacitance itself changes the PM |
| 8 | System waveforms (`.tran`) | Sine at 32.7 kHz through the chain; capture ADC codes | Generator, scope, capture | compare shapes; check that no clipping occurs | Sync the generator to the ADC clock |
| 9 | ADC static: DNL/INL, missing codes (ramp code-density) | Feed a very slow, accurate ramp or triangle (≥ 16 hits/code, better 256) beyond full scale; histogram the codes | Generator with high-resolution DAC (≥ 12-bit, linearity much better than 1/4 LSB) or precision source, capture | DNL(k) = H(k)/mean(H) − 1; INL = Σ DNL, end-point corrected | Source nonlinearity/noise contaminates the histogram (use a source ≥ 3 bits better than the ADC); source slew rate; coverage over-range |
| 10 | ADC offset / gain | DC inputs at several levels with the DMM as reference; read code averages | PSU/DMM or calibrator, capture | slope/intercept of mean code vs. input | Reference accuracy and temperature |
| 11 | ADC dynamic: SNR, SINAD, ENOB (coherent sine) | Sine from a **low-phase-noise generator locked to the ADC clock**; choose cycles M odd, coprime with N (e.g. 127 in 4096), amplitude ≈ −0.5 dBFS; FFT of the codes | Generator with 10 MHz sync, capture/PC | SINAD = signal/(noise + harmonics); ENOB = (SINAD − 1.76 + 20 log(FS/A))/6.02 | Generator distortion/noise must be better than the ADC (often needs a band-pass filter on the source); clock jitter; coherence errors cause leakage |
| 12 | Reference error (fault `adc_ref`) | Measure the ADC reference pin with the DMM; run test 10 | DMM | gain error ≈ −ΔVref/Vref | Loading the reference pin with the DMM leads |
| 13 | Troubleshooting flow (fault diagnosis) | Follow the same logic as `faults.diagnose`: test the analog block alone with the ADC disconnected (tests 2–7), the ADC alone with a clean source (9–11), then the chain (8) | All | A fault that appears only in the chain points at the interface | Isolating blocks needs test points |

### Why the simulation is organised like a bench plan

The analog metrics are measured on the front-end alone and the ADC metrics on the ADC alone with an ideal input. That is deliberate: it is the same isolation strategy used to troubleshoot a board (fix the stimulus, measure one block), and it is what lets the diagnosis tell an amplifier gain error (analog test) from an ADC reference error (ramp test) even though both change the chain's end-to-end gain.

### Differences between this simulation and a bench

* No instrument errors: no probe loading, scope/DMM accuracy, generator noise or jitter. Real tests add these and a measurement-uncertainty budget.
* No temperature, supply or process variation, and no repeatability statistics (only one deterministic run per scenario).
* Real ADCs have sampling switches, input kickback and clock jitter, none modelled here.
