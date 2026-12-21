"""Behavioral ADC + DSP tests against closed-form theory (no ngspice needed)."""
import numpy as np
import pytest

from analogscope.adc import ADCParams, SarADC
from analogscope.adc_char import dynamic_test, static_test
from analogscope.dsp import coherent_cycles, sine_analysis

IDEAL = ADCParams(noise_lsb=0.0, cap_sigma=0.0)


def test_ideal_adc_is_a_floor_quantizer():
    adc = SarADC(IDEAL)
    v = np.linspace(0, 2.5 - 1e-9, 5000)
    expected = np.clip(np.floor(v / (2.5 / 256)), 0, 255).astype(int)
    assert np.array_equal(adc.convert(v), expected)
    assert adc.convert(np.array([-1.0, 5.0])).tolist() == [0, 255]     # clips at both ends


def test_ideal_static_metrics_are_zero():
    m, _ = static_test(SarADC(IDEAL))
    assert m["dnl_max_lsb"] < 0.02 and m["inl_max_lsb"] < 0.02
    assert m["missing_codes"] == 0
    assert abs(m["adc_offset_lsb"]) < 0.02 and abs(m["adc_gain_error_pct"]) < 0.05


def test_ideal_dynamic_matches_quantization_theory():
    m, _ = dynamic_test(SarADC(IDEAL), amp_dbfs=-0.5)
    theory = 6.02 * 8 + 1.76 - 0.5            # SQNR of an N-bit ADC for a -0.5 dBFS sine
    assert abs(m["snr_db"] - theory) < 0.7
    assert abs(m["enob"] - 8.0) < 0.1


def test_dsp_known_noise_and_harmonic():
    n, cyc = 4096, coherent_cycles(4096, 127)
    t = np.arange(n)
    rng = np.random.default_rng(3)
    # SNR check: sine amplitude 100 codes, white noise sigma chosen for 40 dB SNR
    sig = 100 * np.sin(2 * np.pi * cyc * t / n)
    sigma = np.sqrt((100 ** 2 / 2) / 10 ** 4)
    r = sine_analysis(sig + rng.normal(0, sigma, n) + 128, 8, 1e6, cyc)
    assert abs(r["snr_db"] - 40.0) < 0.6
    # THD check: add a 3rd harmonic 40 dB below the fundamental
    h = 100 * np.sin(2 * np.pi * cyc * t / n) + 1.0 * np.sin(2 * np.pi * 3 * cyc * t / n)
    r2 = sine_analysis(h + 128, 8, 1e6, cyc)
    assert abs(r2["thd_db"] - (-40.0)) < 0.05
    assert r2["sinad_db"] < 40.1 and r2["snr_db"] > 100       # harmonic excluded from SNR, included in SINAD


def test_coherent_cycles_are_coprime():
    import math
    for n, tgt in [(4096, 127), (2048, 67), (1024, 100)]:
        m = coherent_cycles(n, tgt)
        assert math.gcd(m, n) == 1 and m % 2 == 1


def test_missing_codes_counted_equal_to_unseen_codes():
    adc = SarADC(ADCParams(noise_lsb=0.0, cap_sigma=0.0, bit_err_lsb=((7, -2.6),)))
    m, _ = static_test(adc)
    v = np.linspace(-0.05, 2.55, 400000)
    seen = set(np.unique(adc.convert(v)).tolist())
    unseen_inner = [c for c in range(1, 255) if c not in seen]
    assert m["missing_codes"] == len(unseen_inner) == 2
    assert m["missing_code_list"] == "126,127"
    assert m["dnl_min_lsb"] == pytest.approx(-1.0, abs=1e-6)


def test_reference_error_appears_as_gain_error():
    m, _ = static_test(SarADC(ADCParams(noise_lsb=0.0, cap_sigma=0.0, vref_err=-0.05)))
    assert m["adc_gain_error_pct"] == pytest.approx(5 / 0.95, abs=0.1)   # 1/0.95 - 1 = 5.26 %


def test_offset_is_measured_in_lsb():
    m, _ = static_test(SarADC(ADCParams(noise_lsb=0.0, cap_sigma=0.0, offset_lsb=3.0)))
    assert m["adc_offset_lsb"] == pytest.approx(3.0, abs=0.05)
    assert m["dnl_max_lsb"] < 0.02            # ramp over-range must keep DNL clean with an offset


def test_noise_lowers_snr_by_expected_amount():
    clean, _ = dynamic_test(SarADC(IDEAL))
    noisy, _ = dynamic_test(SarADC(ADCParams(noise_lsb=1.0, cap_sigma=0.0)))
    # quantization (1/12 LSB^2) + noise (1 LSB^2): expected SNR drop = 10log10(1.0833/0.0833) = 11.1 dB
    assert (clean["snr_db"] - noisy["snr_db"]) == pytest.approx(11.1, abs=0.8)


def test_known_dnl_profile_is_recovered_analytically():
    """MSB weight +0.5 LSB (no noise/mismatch): code 127 is 1.5 LSB wide -> DNL(127) = +0.5, all others 0.
    Normalising by the mean code width (254.5/254) spreads -0.002 LSB over the other codes, so INL peaks at about
    +0.25 (code 127) and -0.25 (code 126): 0.5 - 0.5*127/254 by hand, independent of the implementation.
    (For histogram-derived DNL, sum(DNL) = 0, so the INL end-point correction is nearly a no-op.)"""
    adc = SarADC(ADCParams(noise_lsb=0.0, cap_sigma=0.0, bit_err_lsb=((7, 0.5),)))
    m, c = static_test(adc)
    dnl = c["dnl"]
    assert dnl[127] == pytest.approx(0.5, abs=0.01)
    others = np.delete(dnl[1:-1], 126)          # index 126 of dnl[1:-1] is code 127
    assert np.max(np.abs(others)) < 0.01
    assert c["inl"][127] == pytest.approx(0.5 - 0.5 * 126 / 253, abs=0.01)
    assert c["inl"][126] == pytest.approx(-0.5 * 125 / 253, abs=0.01)
    assert m["dnl_max_lsb"] == pytest.approx(0.5, abs=0.01) and m["inl_max_lsb"] == pytest.approx(0.251, abs=0.01)
    assert m["missing_codes"] == 0


def test_enob_is_amplitude_corrected():
    """A -6 dBFS sine has ~6 dB less SNR but the same ENOB (8.0) once the full-scale term is applied."""
    full, _ = dynamic_test(SarADC(IDEAL), amp_dbfs=-0.5)
    half, _ = dynamic_test(SarADC(IDEAL), amp_dbfs=-6.0)
    assert full["snr_db"] - half["snr_db"] == pytest.approx(5.5, abs=0.8)
    assert half["enob"] == pytest.approx(8.0, abs=0.15)
