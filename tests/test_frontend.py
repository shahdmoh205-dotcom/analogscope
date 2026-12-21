"""Nominal analog front-end meets its project-defined specs; sanity of SPICE results."""
import numpy as np
import pytest

from analogscope.specs import SPEC_BY_KEY
from conftest import requires_ngspice

pytestmark = requires_ngspice


def test_gain_ac_and_dc_agree_and_hit_target(nominal):
    m = nominal["metrics"]
    assert m["gain_ac_1k_vv"] == pytest.approx(5.0, rel=0.005)          # 1 + R2/R1 with ~92 dB open-loop gain
    assert m["gain_dc_vv"] == pytest.approx(m["gain_ac_1k_vv"], rel=0.002)


def test_filter_is_second_order_butterworth_like(nominal):
    ac = nominal["analog_curves"]["ac"]
    f, H = ac["f"], np.abs(ac["H_out"])
    db = 20 * np.log10(H / H[0])
    att_1m = -np.interp(np.log10(1e6), np.log10(f), db)
    # 2nd-order low-pass, f0 ~ 100 kHz: about 39 dB down one decade above f0 (ideal: ~ -38.9 dB for Q = 0.73)
    assert 34 < att_1m < 45
    m = nominal["metrics"]
    assert m["peaking_db"] < 0.5                                        # no significant peaking
    assert 90e3 < m["bw_3db_hz"] < 115e3
    # analytic f0 of the SK section (ideal op-amp): 1/(2*pi*R*sqrt(C1*C2))
    f0 = 1 / (2 * np.pi * 47e3 * np.sqrt(47e-12 * 22e-12))
    assert m["bw_3db_hz"] == pytest.approx(f0, rel=0.08)


def test_op_amps_are_stable(nominal):
    m = nominal["metrics"]
    assert m["opamp_phase_margin_deg"] > 60 and m["buffer_phase_margin_deg"] > 60
    assert m["opamp_dc_gain_db"] > 80


def test_linear_range_reaches_adc_window(nominal):
    m = nominal["metrics"]
    assert m["vout_lin_min_v"] < 0.25 and m["vout_lin_max_v"] > 2.25
    assert m["vout_clip_high_v"] == pytest.approx(3.3, abs=0.05)      # clips at the supply


def test_transient_amplitude_matches_ac_gain(nominal):
    ch = nominal["chain"]
    vout = ch["vout_s"]
    pp = (vout.max() - vout.min()) / 2
    ac = nominal["analog_curves"]["ac"]
    g = np.abs(np.interp(np.log10(32.7e3), np.log10(ac["f"]), np.abs(ac["H_out"])))
    assert pp == pytest.approx(0.2 * g, rel=0.02)                      # transient vs AC cross-check


def test_noise_is_dominated_by_expected_sources(nominal):
    m = nominal["metrics"]
    assert 5 < m["noise_in_10k_nvrthz"] < 60                           # thermal floor of a ~10-40k feedback network + pair
    # 1/f: ngspice 42 applies the level-1 KF flicker term; ngspice 44.2 (seen in CI) shows the white floor only,
    # so only require "not lower at 1 kHz" (see docs/VERIFICATION.md, version dependence of noise).
    assert m["noise_in_1k_nvrthz"] >= 0.99 * m["noise_in_10k_nvrthz"]
    assert 25 < m["noise_out_uvrms"] < 50


def test_nominal_passes_every_project_spec(nominal):
    assert (nominal["specs"]["Result"] == "PASS").all(), nominal["specs"][nominal["specs"]["Result"] == "FAIL"]
    assert nominal["findings"] == []
