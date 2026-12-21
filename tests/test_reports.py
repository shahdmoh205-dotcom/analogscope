import os

import pandas as pd
import pytest

from analogscope.report import export_all
from conftest import requires_ngspice

pytestmark = requires_ngspice


@pytest.fixture(scope="module")
def out(tmp_path_factory):
    d = tmp_path_factory.mktemp("rep")
    r = export_all(str(d))
    return d, r


def test_files_exist(out):
    d, _ = out
    for f in ["analogscope_report.xlsx", "fault_campaign.csv", "spec_report_nominal.csv", "technical_report.md",
              "provenance.json", "data/adc_static_histogram.csv", "data/analog_frequency_response.csv",
              "data/reference_metrics.json", "figures/fault_matrix.png"]:
        assert os.path.getsize(d / f) > 0, f


def test_excel_sheets_and_consistency(out):
    d, r = out
    xl = pd.ExcelFile(d / "analogscope_report.xlsx")
    for s in ("README", "Spec_Report", "Fault_Campaign", "Fault_Metrics", "adc_static_histogram"):
        assert s in xl.sheet_names
    spec_x = xl.parse("Spec_Report")
    spec_c = pd.read_csv(d / "spec_report_nominal.csv")
    assert list(spec_x["Result"]) == list(spec_c["Result"])
    assert "SIMULATION-BASED" in xl.parse("README").iloc[0, 0]


def test_csv_roundtrip_matches_memory(out):
    d, r = out
    n = r["results"]["nominal"]["metrics"]
    ref = pd.read_json(d / "data" / "reference_metrics.json", typ="series")
    assert ref["gain_ac_1k_vv"] == pytest.approx(n["gain_ac_1k_vv"])
    hist = pd.read_csv(d / "data" / "adc_static_histogram.csv")
    assert hist["hits"].sum() > 0 and len(hist) == 256
