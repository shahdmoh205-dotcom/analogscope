# AnalogScope - generated technical report

> SIMULATION-BASED VALIDATION PROJECT. All numbers come from ngspice transient/AC/DC/noise simulations of a generic level-1 MOSFET circuit and from a NumPy behavioral ADC model. No measured silicon and no laboratory hardware were used. Specifications are project-defined and are not SolarEdge requirements.

Generated 2026-12-21 14:59:04Z with ngspice 42, Python 3.13.18.

## 1. Nominal design - project-defined spec check

| Block | Parameter | Measured | Unit | Limit | Result |
|---|---|---:|---|---|---|
| Analog | Closed-loop gain @1 kHz | 4.999 | V/V | 4.9 … 5.1 | **PASS** |
| Analog | Input-referred offset | 0.008086 | mV | -2 … 2 | **PASS** |
| Analog | -3 dB bandwidth | 1.072e+05 | Hz | 80000 … 120000 | **PASS** |
| Analog | Attenuation @500 kHz (fs/2) | 28.79 | dB | ≥ 25 | **PASS** |
| Analog | Output noise 10 Hz–1 MHz | 39.72 | µVrms | ≤ 150 | **PASS** |
| Analog | Linear output range - low end | 0.02874 | V | ≤ 0.25 | **PASS** |
| Analog | Linear output range - high end | 2.6 | V | ≥ 2.25 | **PASS** |
| Analog | Op-amp phase margin (unity feedback) | 88.19 | deg | ≥ 60 | **PASS** |
| ADC | max |DNL| | 0.2027 | LSB | ≤ 0.5 | **PASS** |
| ADC | max |INL| (end-point) | 0.1819 | LSB | ≤ 0.5 | **PASS** |
| ADC | Missing codes | 0 | count | ≤ 0 | **PASS** |
| ADC | Offset error | 0.09255 | LSB | -1 … 1 | **PASS** |
| ADC | Gain error | -0.09543 | % | -2 … 2 | **PASS** |
| ADC | SNR (coherent sine, harmonics excluded) | 46.95 | dB | ≥ 45 | **PASS** |
| ADC | SINAD | 46.89 | dB | ≥ 43.9 | **PASS** |
| ADC | ENOB | 7.581 | bit | ≥ 7 | **PASS** |
| System | End-to-end ENOB (amp+filter+ADC) | 7.611 | bit | ≥ 6.5 | **PASS** |

Nominal: 17/17 checks PASS.

## 2. Fault campaign (diagnosis uses only measured results)

| Scenario | Injected | Diagnosed | Correct | Failed specs |
|---|---|---|---|---|
| nominal | none | none | yes | - |
| amp_gain | AMP_GAIN | AMP_GAIN | yes | gain_ac_1k_vv |
| amp_offset | AMP_OFFSET | AMP_OFFSET | yes | offset_in_mv |
| analog_noise | ANALOG_NOISE | ANALOG_NOISE | yes | noise_out_uvrms |
| filter_bw | FILTER_BW | FILTER_BW | yes | bw_3db_hz |
| adc_missing | ADC_MISSING_CODES | ADC_MISSING_CODES | yes | dnl_max_lsb,inl_max_lsb,missing_codes,sinad_db,enob |
| adc_ref | ADC_REF_GAIN | ADC_REF_GAIN | yes | adc_gain_error_pct,sinad_db,enob |
| adc_noise | ADC_NOISE | ADC_NOISE | yes | snr_db,sinad_db,enob,chain_enob |
| adc_offset | ADC_OFFSET | ADC_OFFSET | yes | adc_offset_lsb |

Correctly identified: 9/9 scenarios.

## 3. Figures

![freq](figures/frequency_response.png)
![dc](figures/dc_transfer.png)
![noise](figures/noise.png)
![wave](figures/waveforms.png)
![adc](figures/adc_static.png)
![spec](figures/adc_spectrum.png)
![faults](figures/fault_matrix.png)

## 4. Nominal key metrics

| metric | value |
|---|---:|
| gain_ac_1k_vv | 4.999 |
| bw_3db_hz | 1.072e+05 |
| bw_amp_only_3db_hz | 8.357e+05 |
| peaking_db | 0.032 |
| atten_500k_db | 28.79 |
| gain_dc_vv | 4.999 |
| offset_in_mv | 0.008086 |
| offset_out_mv | 0.04042 |
| vout_lin_min_v | 0.02874 |
| vout_lin_max_v | 2.6 |
| vin_lin_min_v | 1.005 |
| vin_lin_max_v | 1.52 |
| vout_clip_low_v | 0.02719 |
| vout_clip_high_v | 3.3 |
| noise_out_uvrms | 39.72 |
| noise_in_1k_nvrthz | 49.4 |
| noise_in_10k_nvrthz | 21.81 |
| opamp_dc_gain_db | 92.65 |
| opamp_ugf_hz | 4.215e+06 |
| opamp_phase_margin_deg | 88.19 |
| buffer_dc_gain_db | 93.88 |
| buffer_ugf_hz | 4.314e+06 |
| buffer_phase_margin_deg | 90.34 |
| gain_error_pct | -0.02011 |
| dnl_max_lsb | 0.2027 |
| dnl_min_lsb | -0.09798 |
| dnl_pos_max_lsb | 0.2027 |
| inl_max_lsb | 0.1819 |
| missing_codes | 0 |
| adc_offset_lsb | 0.09255 |
| adc_gain_error_pct | -0.09543 |
| snr_db | 46.95 |
| sinad_db | 46.89 |
| thd_db | -65.25 |
| sfdr_db | 66.81 |
| enob | 7.581 |
| amp_dbfs | -0.5063 |
| n_samples | 4096 |
| cycles | 127 |
| adc_fin_hz | 3.101e+04 |
| fin_hz | 3.271e+04 |
| chain_snr_db | 45.74 |
| chain_sinad_db | 45.66 |
| chain_enob | 7.611 |
| chain_thd_db | -62.74 |
