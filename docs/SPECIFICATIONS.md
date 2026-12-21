# Project-defined specifications

> **These limits are illustrative and were invented for this project. They are NOT SolarEdge requirements and are not derived from any real product.**
> They were set with knowledge of the nominal simulation (leaving margin), so "nominal passes" is by construction. The informative outcome is which injected faults violate them. Edit them in `analogscope/specs.py`, the single source of truth.

| Parameter | Limit | Rationale (author's, illustrative) |
|---|---|---|
| Gain @1 kHz | 4.90 … 5.10 V/V | 5.00 ± 2 % |
| Input-referred offset | ±2 mV | ≈ 1 ADC LSB (9.77 mV) after gain 5 |
| −3 dB bandwidth | 80 … 120 kHz | anti-alias filter around 100 kHz for fs = 1 MS/s |
| Attenuation @500 kHz | ≥ 25 dB | alias protection at fs/2 |
| Output noise 10 Hz … 1 MHz | ≤ 150 µVrms | ≪ the ADC's own 0.25 LSB (2.4 mV) input noise |
| Linear output range | low ≤ 0.25 V, high ≥ 2.25 V | must cover the ADC window with margin |
| Op-amp phase margin (unity feedback) | ≥ 60° | ordinary stability margin |
| max \|DNL\| / max \|INL\| | ≤ 0.5 / ≤ 0.5 LSB | typical 8-bit class |
| Missing codes | 0 | monotonic, complete code set |
| ADC offset / gain error | ±1 LSB / ±2 % | |
| SNR / SINAD / ENOB | ≥ 45 dB / ≥ 43.9 dB / ≥ 7.0 bit | 6.02·7 + 1.76 = 43.9 dB |
| System ENOB | ≥ 6.5 bit | end-to-end, 0.2 V input |

Not covered: power, temperature, supply rejection, start-up time, input leakage, EMC, reliability.
