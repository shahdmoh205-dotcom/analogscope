"""Validate the ngspice runner and the measurement methods against analytic circuits."""
import numpy as np
import pytest

from analogscope.analog_char import _integrate_rms
from analogscope.spice import run_ngspice
from conftest import requires_ngspice

pytestmark = requires_ngspice


def test_rc_lowpass_ac_matches_analytic():
    r, c = 1e3, 159.1549e-9                       # fc = 1 kHz
    net = f"""rc
V1 in 0 dc 0 ac 1
R1 in out {r}
C1 out 0 {c}
.control
ac dec 200 10 100k
wrdata ac.dat v(out)
.endc
.end
"""
    d = run_ngspice(net).data["ac"]
    f, H = d[:, 0], d[:, 1] + 1j * d[:, 2]
    analytic = 1 / (1 + 1j * f / 1e3)
    assert np.max(np.abs(H - analytic)) < 1e-4
    i = np.argmax(20 * np.log10(np.abs(H)) < -3.0103)
    assert f[i] == pytest.approx(1e3, rel=0.03)


def test_resistor_divider_dc():
    net = """div
V1 in 0 dc 3.3
R1 in out 10k
R2 out 0 20k
.control
dc V1 0 3.3 0.3
wrdata dc.dat v(out)
.endc
.end
"""
    d = run_ngspice(net).data["dc"]
    assert np.allclose(d[:, 1], d[:, 0] * 2 / 3, atol=1e-9)


def test_resistor_thermal_noise_matches_4kTR():
    k, T, R = 1.380649e-23, 300.15, 10e3        # ngspice default TEMP = 27 C
    net = f"""noise
V1 in 0 dc 0 ac 1
R1 in out {R}
R2 out 0 {R}
.control
noise v(out) V1 dec 10 100 100k
setplot noise1
wrdata n.dat onoise_spectrum
.endc
.end
"""
    d = run_ngspice(net).data["n"]
    expected = np.sqrt(4 * k * T * (R / 2))     # R1 || R2 = 5 kOhm seen at 'out'
    assert d[:, 1].mean() == pytest.approx(expected, rel=0.02)


def test_noise_integration_of_flat_density():
    f = np.logspace(0, 7, 400)
    s = np.full_like(f, 10e-9)                  # 10 nV/rtHz flat
    assert _integrate_rms(f, s, 10, 1e6) == pytest.approx(10e-9 * np.sqrt(1e6 - 10), rel=2e-3)


def test_runner_reports_ngspice_errors():
    from analogscope.spice import NgspiceError
    with pytest.raises(NgspiceError):
        run_ngspice("broken\nR1 a\n.control\nop\n.endc\n.end\n")


def test_noise_band_includes_low_frequency_flicker_analytically():
    """Pink+white density a*sqrt(1+fc/f): the 10 Hz-1 MHz rms must include the 1/f part (analytic, ngspice-free)."""
    import numpy as np
    from analogscope.analog_char import measure_noise
    from analogscope.circuits import AnalogParams
    a, fc = 10e-9, 1e5
    f = np.logspace(0, 7, 400)
    s = a * np.sqrt(1 + fc / f)
    m, _ = measure_noise(AnalogParams(), ns={"f": f, "onoise": s, "inoise": s})
    expected = a * np.sqrt((1e6 - 10) + fc * np.log(1e6 / 10)) * 1e6   # uVrms
    assert m["noise_out_uvrms"] == pytest.approx(expected, rel=0.02)
