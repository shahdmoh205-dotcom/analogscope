"""Regression: nominal metrics must stay within tolerance of a committed golden file.

The golden file (tests/golden/nominal_metrics.json) was produced by a real run of this code with
ngspice 42 (see its '_meta').  Regenerate deliberately with `python scripts/update_golden.py`.
"""
import json
import os

import pytest

from conftest import requires_ngspice

GOLDEN = os.path.join(os.path.dirname(__file__), "golden", "nominal_metrics.json")
# tolerances: (relative, absolute) - looser for noise numbers, tight for deterministic numerics
TOL = {"default": (0.02, 1e-6), "noise_out_uvrms": (0.05, 0), "noise_in_1k_nvrthz": (0.05, 0),
       "noise_in_10k_nvrthz": (0.05, 0), "offset_in_mv": (0, 0.01), "offset_out_mv": (0, 0.05),
       "gain_error_pct": (0, 0.02)}


@requires_ngspice
def test_nominal_metrics_match_golden(nominal):
    from analogscope.spice import ngspice_version
    gold = json.load(open(GOLDEN))
    meta = gold.pop("_meta")
    same_version = ngspice_version().split(".")[0] == str(meta["ngspice"]).split(".")[0]
    bad = []
    for k, g in gold.items():
        v = nominal["metrics"][k]
        rel, ab = TOL.get(k, TOL["default"])
        if not same_version and k.startswith("noise_"):
            rel = 0.30      # ngspice >= 43 drops the level-1 flicker term (white floor only): 32 vs 39.7 uVrms
            if k == "noise_in_1k_nvrthz":
                continue    # 1 kHz density is flicker-dominated: 49 (v42) vs 16 nV/rtHz (v44); checked loosely in test_frontend
        if abs(v - g) > max(rel * abs(g), ab):
            bad.append((k, g, v))
    assert not bad, f"regression vs golden ({meta['ngspice']}): {bad}"


def test_behavioral_adc_results_are_bit_exact():
    """The behavioral model is deterministic (seeded) so its results must not drift at all."""
    from analogscope.adc import SarADC
    from analogscope.adc_char import dynamic_test, static_test
    gold = json.load(open(GOLDEN))
    adc = SarADC()
    s, _ = static_test(adc)
    d, _ = dynamic_test(adc)
    for k in ("dnl_max_lsb", "inl_max_lsb", "adc_offset_lsb", "adc_gain_error_pct"):
        assert s[k] == pytest.approx(gold[k], abs=1e-9)
    for k in ("snr_db", "sinad_db", "thd_db", "enob"):
        assert d[k] == pytest.approx(gold[k], abs=1e-9)
