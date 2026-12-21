# Architecture and modelling notes

## 1. Signal chain

```
Vsense = Vmid + vsig ─► X1 NMOS-input op-amp, G = 1+R2/R1 = 5 ─► Sallen-Key LPF around X2 (PMOS-input) ─► Cload 5 pF = ADC input
                         [ngspice, transistor level]              [ngspice, transistor level]            └► 8-bit SAR ADC [NumPy behavioral]
```

Supply 3.3 V, Vmid = 1.25 V (mid-scale of the 0 … 2.5 V ADC range), expected input ±0.2 V → output 1.25 ± 1.0 V.

| Element | Value | Note |
|---|---|---|
| R1 / R2 | 10 kΩ / 40 kΩ | gain = 1 + R2/R1 = 5 (non-inverting, reference node Vmid) |
| Sallen-Key | R = 47 kΩ ×2, C1 = 47 pF (feedback), C2 = 22 pF (shunt) | f0 = 1/(2π R √(C1C2)) = 105 kHz, Q = √(C1C2)/(2C2) ≈ 0.73 |
| Cload | 5 pF | stand-in for the ADC sampling capacitance |

## 2. Op-amp (both instances)

Two-stage Miller-compensated CMOS op-amp (`circuits.OPAMP_SUBCKT`): differential pair + current-mirror load, common-source second stage, Rz = 330 Ω in series with Cc = 20 pF.
Bias: 20 µA reference into diode M8; M5 (×2) gives a 40 µA tail, M7 (×15) a 300 µA second stage.
Sizing rule for **zero systematic offset**: (W/L)6 / (W/L)4 = I6 / (Itail/2) = 15, so Vsg6 = Vsg4 and the first-stage output sits where the second stage wants it.
Simulated (open loop, 5 pF load): DC gain 92.6 dB, unity-gain frequency 4.2 MHz, phase margin 88° (NMOS) / 90° (PMOS version, 4.3 MHz).

Models (`circuits.MODEL_CARDS`): level-1 NMOS `VTO = 0.6 V, KP = 170 µA/V²`, PMOS `VTO = −0.7 V, KP = 58 µA/V²`, `λ = 0.04 / 0.05`, `tox = 7.5 nm`, overlap caps. **Generic numbers written for this project.**
KF is scaled to give a few-kHz 1/f corner (author's choice).

### Design lessons found by simulating (not by hand calculation)

1. **First draft had the op-amp inputs swapped** (output pinned at 0 V). In a mirror-loaded pair the gate on the *output-side* transistor is the non-inverting input. Found from the DC operating point.
2. **NMOS-input buffer limited the swing to ≥ 0.6 V.** An NMOS pair needs Vcm ≳ Vgs + Vdsat(tail) ≈ 0.85 V. The filter buffer therefore uses the complementary PMOS-input version; linear range went from 0.60 … 3.24 V to 0.03 … 2.60 V (upper limit now set by the PMOS pair's Vcm ceiling).
3. **Flicker noise was ~30× too strong in amplitude** with KF = 1e-26 (1.4 µV/√Hz at 1 kHz input-referred, against ~16 nV/√Hz white); KF was rescaled (1e-29 NMOS / 1e-30 PMOS) to give a few-kHz corner. This is the author's choice, not extracted data.
4. A column-index slip in my first parser read the frequency column as the response (a bogus "20 dB gain" equal to the 10 Hz start frequency); caught because it contradicted the design equation. `wrdata` writes `freq, re, im` per complex vector, which is now handled in one place (`analog_char.ac_response`).

## 3. Behavioral vs. transistor-level: the boundary

| | Analog front-end | ADC |
|---|---|---|
| Model | ngspice netlists, MOSFET device equations, solved numerically | Python function: SAR search with binary-weighted DAC levels |
| Non-idealities | emerge from device models (finite gain, bandwidth, clipping, thermal & flicker noise) | **parameters**: cap-mismatch σ = 1 %, noise 0.25 LSB rms, offset, reference error, explicit bit-weight errors |
| Interface | ngspice transient sampled at 1 MS/s (grid-aligned, asserted) | takes those samples as input voltages |

The behavioral ADC: `code` is built bit by bit (MSB first); a bit is kept if `Vin/LSB_actual + offset + noise ≥ DAC(trial code)`, where `DAC = Σ bit_i · w_i`, `w_i = 2^i (1 + ε_i)`, `ε_i ~ N(0, σ_u/√(2^i))`, optionally plus explicit weight errors. Missing codes occur naturally when a weight error exceeds ~1 LSB (e.g. MSB −2.6 LSB → codes 126, 127 never produced). Reference error scales `LSB_actual`. Everything is seeded and deterministic.

## 4. Measurement definitions

* **Gain**: |H(1 kHz)| from `.ac`, log-frequency interpolation. DC slope from the `.dc` sweep agrees to < 0.01 %.
* **−3 dB bandwidth**: first crossing below (gain@1 kHz − 3 dB), interpolated in log f.
* **Input-referred offset**: (Vout at Vin = Vmid − Vmid) / gain.
* **Linear output range**: contiguous region around Vmid where |Vout − best-fit line| ≤ 1 ADC LSB (9.77 mV).
* **Output noise**: √∫ S²(f) df over 10 Hz … 1 MHz from `onoise_spectrum`, trapezoid in ln f.
* **DNL**: H(k) / mean(H[1…254]) − 1 (code-density, ramp over-ranged by 16 LSB each side, 256 hits/code). **INL**: cumulative sum of DNL, end-point corrected. **Missing code**: H(k) ≤ 1 % of the mean.
* **ADC offset / gain**: slope and intercept of mean code vs. input (noise averages out). Ideal floor quantizer: mean code = Vin/LSB − 0.5.
* **SNR / SINAD / ENOB**: coherent sine, N = 4096, 127 cycles (odd, coprime with N → no leakage, no window), −0.5 dBFS. Harmonics 2 … 10 folded into 0 … fs/2. `ENOB = (SINAD − 1.76 + 20 log10(FS/A_pp)) / 6.02`. SNR excludes harmonics, SINAD includes them.
* **System ENOB**: 0.2 V sine at 32.7 kHz (67 cycles in 2048 samples) through the SPICE chain, then the ADC. The transient has no device noise; Gaussian noise with the `.noise` rms is added to the sampled output.

## 5. Why the specs look the way they do

See [SPECIFICATIONS.md](SPECIFICATIONS.md).
