"""PROJECT-DEFINED illustrative specifications.

These limits are invented for this portfolio project.  They are NOT SolarEdge requirements,
NOT derived from any real product, and were set with knowledge of the nominal simulation
(so the nominal design passing is by construction; the meaningful test is that injected
faults are caught).  Change them in this one table.
"""
from __future__ import annotations

from dataclasses import dataclass

import pandas as pd


@dataclass(frozen=True)
class Spec:
    key: str
    block: str
    name: str
    unit: str
    lo: float | None
    hi: float | None
    note: str = ""

    def check(self, value: float) -> bool:
        if value is None or value != value:
            return False
        return (self.lo is None or value >= self.lo) and (self.hi is None or value <= self.hi)

    @property
    def limit_text(self) -> str:
        if self.lo is not None and self.hi is not None:
            return f"{self.lo:g} … {self.hi:g}"
        if self.lo is not None:
            return f"≥ {self.lo:g}"
        return f"≤ {self.hi:g}"


SPECS: list[Spec] = [
    # --- analog front-end (SPICE) ---
    Spec("gain_ac_1k_vv", "Analog", "Closed-loop gain @1 kHz", "V/V", 4.90, 5.10, "5.00 ±2 %"),
    Spec("offset_in_mv", "Analog", "Input-referred offset", "mV", -2.0, 2.0, "≈ 1 ADC LSB after the gain of 5"),
    Spec("bw_3db_hz", "Analog", "-3 dB bandwidth", "Hz", 80e3, 120e3, "anti-alias filter, f0 ≈ 100 kHz"),
    Spec("atten_500k_db", "Analog", "Attenuation @500 kHz (fs/2)", "dB", 25.0, None, "anti-aliasing for fs = 1 MS/s"),
    Spec("noise_out_uvrms", "Analog", "Output noise 10 Hz–1 MHz", "µVrms", None, 150.0, "≪ ADC input noise (0.25 LSB ≈ 2.4 mV)"),
    Spec("vout_lin_min_v", "Analog", "Linear output range - low end", "V", None, 0.25, "must reach ADC bottom with margin"),
    Spec("vout_lin_max_v", "Analog", "Linear output range - high end", "V", 2.25, None, "must reach ADC top with margin"),
    Spec("opamp_phase_margin_deg", "Analog", "Op-amp phase margin (unity feedback)", "deg", 60.0, None, "stability margin"),
    # --- ADC (behavioral) ---
    Spec("dnl_max_lsb", "ADC", "max |DNL|", "LSB", None, 0.5, "code-density test"),
    Spec("inl_max_lsb", "ADC", "max |INL| (end-point)", "LSB", None, 0.5, "from DNL accumulation"),
    Spec("missing_codes", "ADC", "Missing codes", "count", None, 0, "must be zero"),
    Spec("adc_offset_lsb", "ADC", "Offset error", "LSB", -1.0, 1.0, "mean-code line fit"),
    Spec("adc_gain_error_pct", "ADC", "Gain error", "%", -2.0, 2.0, "mean-code line fit"),
    Spec("snr_db", "ADC", "SNR (coherent sine, harmonics excluded)", "dB", 45.0, None, "-0.5 dBFS, N=4096"),
    Spec("sinad_db", "ADC", "SINAD", "dB", 43.9, None, "≙ ENOB 7.0"),
    Spec("enob", "ADC", "ENOB", "bit", 7.0, None, "from SINAD, amplitude-corrected"),
    # --- system (SPICE front-end + behavioral ADC) ---
    Spec("chain_enob", "System", "End-to-end ENOB (amp+filter+ADC)", "bit", 6.5, None, "0.2 V input @ 32.7 kHz"),
]
SPEC_BY_KEY = {s.key: s for s in SPECS}


def evaluate(metrics: dict) -> pd.DataFrame:
    rows = []
    for s in SPECS:
        if s.key not in metrics:
            continue
        v = metrics[s.key]
        rows.append({"Block": s.block, "Parameter": s.name, "Key": s.key, "Measured": v, "Unit": s.unit,
                     "Limit": s.limit_text, "Result": "PASS" if s.check(v) else "FAIL", "Note": s.note})
    return pd.DataFrame(rows)
