# CV text (only claims backed by verified results)

Every number below comes from `make test`, `make mutation`, `make report` and `make octave` on the published commit (`reports/`, `docs/test_results.txt`, `docs/mutation_results.txt`). Re-run them before sending the CV and edit anything that no longer matches.

## One-line project entry

**AnalogScope: Automated Analog & Mixed-Signal Characterization Lab** (Python, ngspice, Streamlit, MATLAB/Octave) | GitHub: https://github.com/shahdmoh205-dotcom/analogscope | Live demo: https://signal-scope-lab.streamlit.app

## Bullets (pick 3-4)

* Designed and simulated a transistor-level CMOS sense amplifier (two-stage Miller op-amp, gain 5.00 V/V) with a 2nd-order Sallen-Key anti-alias filter in ngspice using generic level-1 models: −3 dB bandwidth 107 kHz, 28.8 dB attenuation at fs/2, 39.7 µVrms output noise, 88° phase margin. Simulation only; no silicon or lab data.
* Automated analog characterization (gain, offset, bandwidth, frequency response, clipping/linear range, noise) and ADC characterization of a behavioral 8-bit SAR model (ramp code-density DNL/INL, missing codes, offset/gain, coherent-sine SNR/SINAD/ENOB), with PASS/FAIL against project-defined specs; nominal ENOB 7.58 bit, ideal model reproduces the 6.02N+1.76 dB theory within 0.1 dB.
* Built a fault-injection campaign (amplifier gain/offset, excess noise, filter drift, ADC missing codes, reference error, ADC noise/offset): 9/9 scenarios diagnosed correctly by rules that use only simulated measurement results.
* Wrote 41 automated tests (theory checks, analytic RC/noise circuits through ngspice, golden regression) and verified test strength by seeding 10 deliberate bugs, all caught; cross-checked DNL/INL/ENOB/bandwidth with MATLAB scripts executed in GNU Octave.
* Exported CSV/Excel/Markdown reports and a mobile-friendly Streamlit dashboard; documented how each test maps to an oscilloscope/generator/DMM/supply bench setup (plan only, not executed).
* Developed with AI assistance (Claude); all results above were re-run and verified. See AI_USAGE.md in the repository.

## Interview-safe wording

* "It is a simulation project: ngspice for the analog front-end with generic level-1 transistor models, and a behavioral ADC in Python. I did not measure silicon or use a lab."
* "The specs are my own illustrative limits, not any company's requirements."
* "The nominal design passes by construction, since I chose the limits after seeing it. The interesting part is that each injected fault is detected from the measurements, and that I tested the tests with seeded bugs."
* "Offsets in a real op-amp come from random mismatch, which I did not model; my 0.008 mV nominal offset is an artefact of a perfectly symmetric circuit."
* "I used an AI assistant to build it. I can explain the design and every metric." (Only say the last sentence once it is true: work through `docs/INTERVIEW_NOTES.md` and `docs/LEARNING_EXERCISES.md`.)

## Do not claim

Measured silicon or bench results; SolarEdge specifications or products; foundry-PDK accuracy; production quality; statistical fault coverage; that the MATLAB scripts ran in MATLAB (they ran in GNU Octave).
