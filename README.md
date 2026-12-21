# 📟 AnalogScope: Automated Analog & Mixed-Signal Characterization Lab

[![ci](https://github.com/shahdmoh205-dotcom/analogscope/actions/workflows/ci.yml/badge.svg)](https://github.com/shahdmoh205-dotcom/analogscope/actions/workflows/ci.yml)

**Live demo:** https://signal-scope-lab.streamlit.app  |  **Code:** https://github.com/shahdmoh205-dotcom/analogscope

AnalogScope is a compact, reproducible **simulation-based validation** workflow for a sensing signal chain:
a transistor-level CMOS **sense amplifier + 2nd-order anti-alias filter** simulated in **ngspice**, followed by a
**behavioral 8-bit SAR ADC** in NumPy. Python automates the measurements a validation engineer would make on a bench
(gain, offset, bandwidth, noise, clipping; INL, DNL, missing codes, SNR, SINAD, ENOB), reports PASS/FAIL against
project-defined limits, injects controlled faults and diagnoses them **from the simulated measurements**.

> **Scope, stated plainly.**
> * This is a **simulation-based validation project**. There is **no measured silicon and no laboratory hardware** anywhere in it.
> * Transistor models are **generic level-1 MOSFET cards written for this project** (not a foundry PDK, not SolarEdge technology).
> * The ADC is a **behavioral model** (math in NumPy), *not* a transistor-level SPICE circuit. The analog front-end is SPICE; the ADC is not.
> * All specifications are **project-defined and illustrative. They are not SolarEdge requirements.** They were chosen after seeing the nominal result, so the nominal design passing is by construction; the meaningful result is that injected faults are caught.
> * Built with AI assistance; see [AI_USAGE.md](AI_USAGE.md).

Built to demonstrate: analog/mixed-signal characterization, validation and troubleshooting thinking, measurement automation, SPICE, Python, test engineering.

![block diagram](docs/figures/block_diagram.png)

## Quick demo (30 seconds)

Open the live dashboard → **Quick Demo** tab → pick a scenario in the selector (e.g. *ADC missing codes*): every number is re-simulated,
the PASS/FAIL table updates and the diagnosis names the fault with its evidence. Locally: `make app`.

## Results (all from the committed run, `reports/`, ngspice 42)

Nominal design vs **project-defined** limits (17/17 PASS):

| Block | Metric | Measured | Project limit |
|---|---|---:|---|
| Analog | Closed-loop gain @1 kHz | 4.999 V/V | 4.90 … 5.10 |
| Analog | Input-referred offset | 0.008 mV | ±2 mV |
| Analog | −3 dB bandwidth | 107.2 kHz | 80 … 120 kHz |
| Analog | Attenuation @500 kHz | 28.8 dB | ≥ 25 dB |
| Analog | Output noise, 10 Hz–1 MHz | 39.7 µVrms | ≤ 150 µVrms |
| Analog | Linear output range | 0.029 … 2.60 V | covers 0.25 … 2.25 V |
| Analog | Op-amp phase margin (unity feedback) | 88.2° (NMOS amp), 90.3° (PMOS buffer) | ≥ 60° |
| ADC | max \|DNL\| / max \|INL\| | 0.20 / 0.18 LSB | ≤ 0.5 / ≤ 0.5 LSB |
| ADC | Missing codes | 0 | 0 |
| ADC | Offset / gain error | 0.09 LSB / −0.10 % | ±1 LSB / ±2 % |
| ADC | SNR / SINAD / ENOB (coherent sine, −0.5 dBFS) | 46.95 / 46.89 dB / 7.58 bit | ≥ 45 / 43.9 dB / 7.0 bit |
| System | End-to-end ENOB (amp + filter + ADC) | 7.61 bit | ≥ 6.5 bit |

Fault campaign: **9/9 scenarios identified correctly** (1 healthy + 8 injected faults), diagnosis from measured metrics only:

| Injected fault | What changed | Measured symptom | Diagnosed |
|---|---|---|---|
| Amplifier gain error | R2 40 k → 44 k | gain 5.399 V/V | `AMP_GAIN` |
| Amplifier offset | ΔVT(M1) = +10 mV | offset 10.01 mV (input-referred) | `AMP_OFFSET` |
| Excess analog noise | 2 MΩ in series with sense input | output noise 318 µVrms (8× nominal) | `ANALOG_NOISE` |
| Filter drift | SK capacitors +60 % | −3 dB at 67.4 kHz | `FILTER_BW` |
| ADC missing codes | MSB weight −2.6 LSB | codes 126, 127 missing; DNL −1.0 | `ADC_MISSING_CODES` |
| ADC reference error | Vref −6 % | ADC gain error +6.28 % | `ADC_REF_GAIN` |
| Excessive ADC noise | 0.25 → 1.2 LSB rms | SNR 36.9 dB, ENOB 5.92 | `ADC_NOISE` |
| ADC offset | +4 LSB | offset 4.09 LSB | `ADC_OFFSET` |

Limits of that claim: 9 hand-chosen single-fault scenarios and rules written by the author. It demonstrates the method; it is **not** a fault-coverage statistic.

![frequency response](reports/figures/frequency_response.png)

## Circuit

Op-amp X1 (NMOS-input two-stage Miller, gain 1 + R2/R1 = 5) → Sallen-Key low-pass (f0 ≈ 105 kHz, Q ≈ 0.73) built around X2
(the same topology with a PMOS input pair so the filter can swing down to 0.25 V; found necessary in simulation, see
[ARCHITECTURE](docs/ARCHITECTURE.md)). Supply 3.3 V, signal centred on Vmid = 1.25 V, ADC range 0 … 2.5 V.

| Front-end schematic | Transistor-level op-amp |
|---|---|
| ![front end](docs/figures/frontend_schematic.png) | ![opamp](docs/figures/opamp_transistor_level.png) |

## What is automated

| Test | Method | Code |
|---|---|---|
| Gain, bandwidth, frequency response | ngspice `.ac`, −3 dB by log-interpolation | `analog_char.measure_ac` |
| Offset, clipping, linear range | ngspice `.dc` sweep 0 … 3.3 V, best-fit line, ±1 ADC-LSB linearity band | `analog_char.measure_dc` |
| Noise | ngspice `.noise`, integrated 10 Hz–1 MHz in log-frequency | `analog_char.measure_noise` |
| Op-amp stability | open-loop `.ac` (DC loop closed by 1 GH inductor), phase margin at unity-gain crossover | `analog_char.opamp_openloop` |
| Waveforms / system test | ngspice `.tran`, coherent sampling at 1 MS/s → behavioral ADC | `pipeline.chain_test` |
| ADC transfer, DNL, INL, missing codes | linear-ramp **code-density** test, 256 hits/code, ±16 LSB over-range | `adc_char.static_test` |
| ADC offset, gain error | straight-line fit of mean code vs. input | `adc_char.static_test` |
| SNR, SINAD, THD, SFDR, ENOB | **coherent sine** (N = 4096, 127 cycles, gcd = 1), no window, harmonics 2…10 | `dsp.sine_analysis` |
| Specs, PASS/FAIL | one table | `specs.py` |
| Faults + diagnosis | 8 scenarios; rule-based diagnosis on metrics only | `faults.py` |

## Verify everything

```bash
sudo apt install ngspice            # or use the preinstalled one
pip install -r requirements.txt -r requirements-dev.txt
make test        # 40 tests: theory checks, analytic SPICE circuits, faults, golden regression, reports
make mutation    # 10 seeded bugs -> all 10 caught
make report      # re-simulate everything; rewrites reports/ (CSV, Excel, Markdown, PNG)
make octave      # MATLAB scripts executed in GNU Octave and compared with Python
make app         # dashboard
ngspice -b netlists/frontend_ac.cir     # run a netlist with plain ngspice, no Python
```

Raw outputs of those runs: [`docs/test_results.txt`](docs/test_results.txt), [`docs/mutation_results.txt`](docs/mutation_results.txt),
[`matlab/octave_run_log.txt`](matlab/octave_run_log.txt). Test strategy and its limits: [docs/VERIFICATION.md](docs/VERIFICATION.md).

**MATLAB status (stated explicitly):** the scripts in `matlab/` were **executed in GNU Octave 8.4.0** (locally and in CI), **not in MATLAB**.
They re-implement the same algorithms, so their agreement with Python checks the CSV export and implementation consistency, not the method itself.

## Outputs

* `reports/analogscope_report.xlsx`: README, PASS/FAIL spec report, metrics, fault campaign, fault-metric matrix, raw data sheets
* `reports/data/*.csv`: frequency response, DC transfer, noise spectrum, ADC histogram/DNL/INL, ramp transfer, sine codes and spectrum, sampled transient
* `reports/fault_campaign.csv`, `reports/fault_metrics_matrix.csv`, `reports/technical_report.md`, `reports/provenance.json`, `reports/figures/*.png`

## Repository layout

```
analogscope/    circuits.py (netlists) spice.py (ngspice runner) analog_char.py adc.py (behavioral)
                adc_char.py dsp.py specs.py faults.py pipeline.py report.py plots.py
streamlit_app.py   dashboard           netlists/   standalone .cir files
tests/             40 tests + golden   matlab/      3 analysis scripts + run log (Octave)
reports/           generated results   docs/        architecture, lab procedures, verification, CV, interview, exercises
scripts/           golden, mutation, diagrams, netlist export
```

## Documentation

[ARCHITECTURE](docs/ARCHITECTURE.md) · [SPECIFICATIONS](docs/SPECIFICATIONS.md) · [LAB_PROCEDURES](docs/LAB_PROCEDURES.md) (how each test maps to oscilloscope / generator / DMM / supply) ·
[VERIFICATION](docs/VERIFICATION.md) · [CV_DESCRIPTION](docs/CV_DESCRIPTION.md) · [INTERVIEW_NOTES](docs/INTERVIEW_NOTES.md) · [LEARNING_EXERCISES](docs/LEARNING_EXERCISES.md) · [AI_USAGE](AI_USAGE.md)

## Limitations

* Level-1 MOSFETs: no velocity saturation, no mismatch/process/temperature corners, no layout parasitics. Nominal offset is ≈ 0 only because the circuit is perfectly symmetric (no Monte Carlo); a real op-amp would show mV-level random offset.
* **Noise depends on the ngspice version**: committed numbers use ngspice 42 (output noise 39.7 µVrms); ngspice 44.2 (CI, Streamlit Cloud) gives 32.0 µVrms because it does not apply the level-1 flicker term. See docs/VERIFICATION.md.
* The flicker-noise coefficient is scaled by the author to give a plausible few-kHz 1/f corner (ngspice level-1 flicker scaling differs from typical foundry KF values). Noise numbers are illustrative.
* ngspice `.tran` is noiseless. Analog noise enters the system ENOB by adding Gaussian samples with the rms from the `.noise` analysis (white-noise approximation).
* The ADC is behavioral: capacitor mismatch (1 %), noise (0.25 LSB) and the fault magnitudes are assumptions, not extracted data. No sampling switch, kickback, settling, jitter or comparator metastability.
* Specs are illustrative (see above). No power, temperature, supply-rejection or EMC testing.

## Deployment

Public GitHub repo → Streamlit Community Cloud (new app → this repo → branch `main` → main file `streamlit_app.py`).
`packages.txt` installs ngspice, `requirements.txt` the Python packages (same workflow as PowerLens and ModemLab).

## License

MIT. Educational portfolio project. Not affiliated with or endorsed by SolarEdge.
