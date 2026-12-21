import pytest

from analogscope.pipeline import run_scenario
from analogscope.spice import ngspice_available

requires_ngspice = pytest.mark.skipif(not ngspice_available(), reason="ngspice not installed")


@pytest.fixture(scope="session")
def nominal():
    return run_scenario("nominal")
