"""Controlled fault scenarios and a rule-based diagnosis driven ONLY by measured results."""
from __future__ import annotations

from dataclasses import dataclass, field

from .adc import ADCParams
from .circuits import AnalogParams
from .specs import SPEC_BY_KEY


@dataclass(frozen=True)
class Scenario:
    key: str
    title: str
    description: str
    analog: dict = field(default_factory=dict)
    adc: dict = field(default_factory=dict)
    expected: str = ""            # fault id that SHOULD be diagnosed ("" = healthy)

    def analog_params(self) -> AnalogParams:
        return AnalogParams(**self.analog)

    def adc_params(self) -> ADCParams:
        return ADCParams(**self.adc)


SCENARIOS: dict[str, Scenario] = {s.key: s for s in [
    Scenario("nominal", "Nominal (healthy)", "No fault injected.", expected=""),
    Scenario("amp_gain", "Amplifier gain error",
             "Feedback resistor R2 40 kΩ → 44 kΩ (+10 %): gain 5.0 → 5.4 V/V.",
             analog={"r2": 44e3}, expected="AMP_GAIN"),
    Scenario("amp_offset", "Amplifier input offset",
             "Threshold mismatch of the input pair: ΔVT(M1) = +10 mV.",
             analog={"dvt_m1": 0.010}, expected="AMP_OFFSET"),
    Scenario("analog_noise", "Excess analog noise",
             "2 MΩ source/leakage resistance in series with the sense input (thermal noise).",
             analog={"r_src": 2e6}, expected="ANALOG_NOISE"),
    Scenario("filter_bw", "Filter bandwidth drift",
             "Sallen-Key capacitors +60 % (e.g. wrong dielectric / tolerance): f0 100 → ~63 kHz.",
             analog={"sk_c1": 47e-12 * 1.6, "sk_c2": 22e-12 * 1.6}, expected="FILTER_BW"),
    Scenario("adc_missing", "ADC missing codes",
             "MSB DAC weight error of -2.6 LSB (capacitor mismatch) → codes 126,127 never appear.",
             adc={"bit_err_lsb": ((7, -2.6),)}, expected="ADC_MISSING_CODES"),
    Scenario("adc_ref", "ADC reference-voltage error",
             "Actual reference 6 % below nominal → ADC gain error +6 %, input clips at 0.94·FS.",
             adc={"vref_err": -0.06}, expected="ADC_REF_GAIN"),
    Scenario("adc_noise", "Excessive ADC noise",
             "Input-referred ADC noise 0.25 → 1.2 LSB rms.",
             adc={"noise_lsb": 1.2}, expected="ADC_NOISE"),
    Scenario("adc_offset", "ADC offset error",
             "Comparator/sample offset of +4 LSB.",
             adc={"offset_lsb": 4.0}, expected="ADC_OFFSET"),
]}

FAULT_TITLES = {
    "AMP_GAIN": "Amplifier gain error",
    "AMP_OFFSET": "Amplifier input offset",
    "ANALOG_NOISE": "Excess analog noise",
    "FILTER_BW": "Filter bandwidth out of range",
    "ADC_MISSING_CODES": "ADC missing codes",
    "ADC_REF_GAIN": "ADC reference / gain error",
    "ADC_NOISE": "Excessive ADC noise",
    "ADC_OFFSET": "ADC offset error",
}


def _fails(m: dict, key: str) -> bool:
    return not SPEC_BY_KEY[key].check(m[key])


def _ev(m: dict, key: str) -> str:
    s = SPEC_BY_KEY[key]
    return f"{s.name} = {m[key]:.4g} {s.unit} (limit {s.limit_text})"


def diagnose(m: dict) -> list[dict]:
    """Rule-based diagnosis.  Input: measured metrics ONLY (never the injected scenario).

    Isolation logic: analog metrics come from SPICE tests of the front-end alone; ADC metrics
    come from ramp/sine tests of the ADC alone, so an analog fault cannot masquerade as an
    ADC fault or vice-versa.
    """
    f: list[dict] = []
    add = lambda fid, keys: f.append({"fault_id": fid, "diagnosis": FAULT_TITLES[fid],
                                      "evidence": "; ".join(_ev(m, k) for k in keys)})
    if _fails(m, "gain_ac_1k_vv"):
        add("AMP_GAIN", ["gain_ac_1k_vv"])
    if _fails(m, "offset_in_mv"):
        add("AMP_OFFSET", ["offset_in_mv"])
    if _fails(m, "noise_out_uvrms"):
        add("ANALOG_NOISE", ["noise_out_uvrms"])
    if _fails(m, "bw_3db_hz") and not _fails(m, "gain_ac_1k_vv"):
        add("FILTER_BW", ["bw_3db_hz"] + (["atten_500k_db"] if _fails(m, "atten_500k_db") else []))
    missing = m["missing_codes"] > 0
    if missing:
        add("ADC_MISSING_CODES", ["missing_codes", "dnl_max_lsb"])
    if _fails(m, "adc_gain_error_pct") and not missing:
        add("ADC_REF_GAIN", ["adc_gain_error_pct"])
    if _fails(m, "adc_offset_lsb") and not missing:
        add("ADC_OFFSET", ["adc_offset_lsb"])
    if _fails(m, "snr_db") and not missing and not _fails(m, "adc_gain_error_pct"):
        add("ADC_NOISE", ["snr_db", "enob"])
    return f
