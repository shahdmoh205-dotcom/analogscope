"""Fault injection -> real simulation -> diagnosis from measurements only."""
import pytest

from analogscope.faults import SCENARIOS, diagnose
from analogscope.pipeline import run_campaign, run_scenario
from conftest import requires_ngspice

pytestmark = requires_ngspice


@pytest.fixture(scope="module")
def campaign():
    return run_campaign()


@pytest.mark.parametrize("key", [k for k in SCENARIOS])
def test_each_scenario_is_diagnosed_correctly(campaign, key):
    df, _ = campaign
    row = df[df.scenario == key].iloc[0]
    assert bool(row["correct"]), f"{key}: injected {row.injected_fault_id}, diagnosed {row.diagnosed}"


def test_fault_effects_have_expected_direction_and_size(campaign):
    _, res = campaign
    n = res["nominal"]["metrics"]
    assert res["amp_gain"]["metrics"]["gain_ac_1k_vv"] == pytest.approx(5.4, rel=0.01)
    assert res["amp_offset"]["metrics"]["offset_in_mv"] == pytest.approx(10.0, abs=1.0)
    assert res["analog_noise"]["metrics"]["noise_out_uvrms"] > 5 * n["noise_out_uvrms"]
    assert res["filter_bw"]["metrics"]["bw_3db_hz"] < 0.7 * n["bw_3db_hz"]
    assert res["adc_missing"]["metrics"]["missing_codes"] == 2
    assert res["adc_ref"]["metrics"]["adc_gain_error_pct"] == pytest.approx(100 * (1 / 0.94 - 1), abs=0.3)
    assert res["adc_noise"]["metrics"]["enob"] < n["enob"] - 1.0
    assert res["adc_offset"]["metrics"]["adc_offset_lsb"] == pytest.approx(4.0, abs=0.2)


def test_diagnosis_does_not_depend_on_scenario_labels(campaign):
    """diagnose() must work from the metric dict alone (no access to the injected fault)."""
    _, res = campaign
    for k, r in res.items():
        assert [f["fault_id"] for f in diagnose(dict(r["metrics"]))] == [f["fault_id"] for f in r["findings"]]


def test_diagnosis_has_no_false_positives_on_nominal(campaign):
    _, res = campaign
    assert res["nominal"]["findings"] == []
