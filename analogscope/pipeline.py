"""End-to-end orchestration: SPICE analog tests + behavioral ADC tests + specs + diagnosis."""
from __future__ import annotations

import time

import numpy as np
import pandas as pd

from . import analog_char as AC
from .adc import ADCParams, SarADC
from .adc_char import dynamic_test, static_test
from .circuits import AnalogParams
from .dsp import coherent_cycles, sine_analysis
from .faults import SCENARIOS, Scenario, diagnose
from .specs import evaluate

FS = 1e6
CHAIN_N = 2048
CHAIN_FIN_TARGET_CYCLES = 67
CHAIN_AMP_IN = 0.2          # V, input amplitude around Vmid
CHAIN_SETTLE = 100e-6


def chain_test(p: AnalogParams, adc: SarADC, noise_out_uvrms: float = 0.0, seed: int = 11):
    """Sine -> SPICE amp+filter (transient) -> sample at fs -> behavioral ADC -> spectrum.

    The SPICE transient is noiseless (ngspice .tran has no device noise).  To reflect the analog
    noise in the system metric, Gaussian noise with the rms taken from the ngspice .noise analysis is
    added to the sampled analog output (documented approximation).
    """
    cyc = coherent_cycles(CHAIN_N, CHAIN_FIN_TARGET_CYCLES)
    fin = cyc * FS / CHAIN_N
    ts = 1.0 / FS
    tstep = ts / 10
    tstop = CHAIN_SETTLE + CHAIN_N * ts + ts
    tr = AC.transient(p, fin, CHAIN_AMP_IN, tstop, tstep)
    idx = np.round((CHAIN_SETTLE + np.arange(CHAIN_N) * ts) / tstep).astype(int)
    t_s = tr["t"][idx]
    assert np.max(np.abs(t_s - (CHAIN_SETTLE + np.arange(CHAIN_N) * ts))) < tstep * 0.01, "sample grid mismatch"
    vout = tr["vout"][idx]
    vnoisy = vout + np.random.default_rng(seed).standard_normal(CHAIN_N) * noise_out_uvrms * 1e-6
    codes = adc.convert(vnoisy)
    r = sine_analysis(codes, adc.p.nbits, FS, cyc)
    return {"fin_hz": fin, "chain_snr_db": r["snr_db"], "chain_sinad_db": r["sinad_db"],
            "chain_enob": r["enob"], "chain_thd_db": r["thd_db"]}, {
        "tran": tr, "idx": idx, "vout_s": vout, "codes": codes, "freqs": r["freqs"], "spec_dbfs": r["spec_dbfs"],
        "cycles": cyc}


def run_scenario(sc: Scenario | str, do_chain: bool = True) -> dict:
    sc = SCENARIOS[sc] if isinstance(sc, str) else sc
    t0 = time.time()
    ap, dp = sc.analog_params(), sc.adc_params()
    m_analog, a_curves = AC.characterize_analog(ap)
    adc = SarADC(dp)
    m_static, s_curves = static_test(adc)
    m_dyn, d_curves = dynamic_test(adc)
    metrics = {**m_analog, **m_static, **m_dyn}
    metrics.pop("fin_hz", None)
    metrics["adc_fin_hz"] = m_dyn["fin_hz"]
    chain_curves = None
    if do_chain:
        m_ch, chain_curves = chain_test(ap, adc, metrics["noise_out_uvrms"])
        metrics.update(m_ch)
    specs = evaluate(metrics)
    findings = diagnose(metrics)
    return {"scenario": sc, "metrics": metrics, "specs": specs, "findings": findings,
            "analog_curves": a_curves, "adc_static": s_curves, "adc_dynamic": d_curves, "chain": chain_curves,
            "runtime_s": time.time() - t0}


def run_campaign(keys=None, do_chain: bool = True) -> tuple[pd.DataFrame, dict]:
    keys = keys or list(SCENARIOS)
    results = {k: run_scenario(k, do_chain) for k in keys}
    rows = []
    for k, r in results.items():
        sc = r["scenario"]
        found = [f["fault_id"] for f in r["findings"]]
        exp = sc.expected
        ok = (found == [exp]) if exp else (found == [])
        rows.append({"scenario": k, "title": sc.title, "injected_fault_id": exp or "none",
                     "diagnosed": ",".join(found) or "none", "correct": ok,
                     "spec_fails": int((r["specs"]["Result"] == "FAIL").sum()),
                     "failed_specs": ",".join(r["specs"].loc[r["specs"]["Result"] == "FAIL", "Key"]),
                     "evidence": " | ".join(f["evidence"] for f in r["findings"])})
    return pd.DataFrame(rows), results
