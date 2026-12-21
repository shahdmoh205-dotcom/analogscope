"""ADC characterization: ramp/code-density (static) and coherent sine (dynamic)."""
from __future__ import annotations

import numpy as np

from .adc import SarADC
from .dsp import coherent_cycles, sine_analysis


def static_test(adc: SarADC, hits_per_code: int = 256) -> tuple[dict, dict]:
    """Linear-ramp histogram (code-density) test.

    The ramp spans -16 LSB .. FS+16 LSB (nominal reference) with `hits_per_code` samples per
    nominal LSB.  DNL(k) = H(k)/mean(H[1..2^n-2]) - 1; INL is the end-point-corrected
    running sum of DNL.  Offset / gain error come from a straight-line fit of the *mean* code
    versus input (noise averages out in the mean).
    """
    p = adc.p
    n_codes = 2 ** p.nbits
    lsb = p.lsb_nominal
    over = 16  # LSBs of overrange on each side so offset/gain faults do not clip the measurement window
    npts = int((n_codes + 2 * over) * hits_per_code)
    vin = (np.arange(npts) + 0.5) / hits_per_code * lsb - over * lsb
    codes = adc.convert(vin)
    hist = np.bincount(codes, minlength=n_codes).astype(float)
    inner = hist[1:-1]
    mean_h = inner.mean()
    dnl = np.full(n_codes, np.nan)
    dnl[1:-1] = inner / mean_h - 1.0
    inl_raw = np.cumsum(dnl[1:-1])
    k = np.arange(len(inl_raw))
    inl_end = inl_raw - (inl_raw[0] + (inl_raw[-1] - inl_raw[0]) * k / (len(k) - 1))
    inl = np.full(n_codes, np.nan)
    inl[1:-1] = inl_end
    missing = np.where(hist[1:-1] <= 0.01 * mean_h)[0] + 1
    # offset & gain from mean-code fit (use mid-scale region where nothing clips)
    sel = (codes > 8) & (codes < n_codes - 9)
    slope, icpt = np.polyfit(vin[sel], codes[sel].astype(float), 1)
    gain_err = slope * lsb - 1.0
    offset_lsb = icpt + 0.5     # ideal floor quantizer: mean code = v/LSB - 0.5
    m = {
        "dnl_max_lsb": float(np.nanmax(np.abs(dnl))),
        "dnl_min_lsb": float(np.nanmin(dnl)),
        "dnl_pos_max_lsb": float(np.nanmax(dnl)),
        "inl_max_lsb": float(np.nanmax(np.abs(inl))),
        "missing_codes": int(len(missing)),
        "missing_code_list": ",".join(str(int(c)) for c in missing[:40]),
        "adc_offset_lsb": float(offset_lsb),
        "adc_gain_error_pct": float(gain_err * 100.0),
    }
    # decimated transfer curve for plotting
    step = max(1, hits_per_code // 8)
    curves = {"vin": vin, "codes": codes, "vin_plot": vin[::step], "codes_plot": codes[::step],
              "hist": hist, "dnl": dnl, "inl": inl, "code": np.arange(n_codes)}
    return m, curves


def dynamic_test(adc: SarADC, n_samples: int = 4096, target_cycles: int = 127, fs: float = 1e6,
                 amp_dbfs: float = -0.5) -> tuple[dict, dict]:
    """Coherent sine test with the ADC alone (ideal input generated in Python)."""
    p = adc.p
    cycles = coherent_cycles(n_samples, target_cycles)
    fs_v = p.vref
    a = 0.5 * fs_v * 10 ** (amp_dbfs / 20)
    t = np.arange(n_samples) / fs
    vin = 0.5 * fs_v + a * np.sin(2 * np.pi * cycles * np.arange(n_samples) / n_samples)
    codes = adc.convert(vin)
    r = sine_analysis(codes, p.nbits, fs, cycles)
    m = {k: r[k] for k in ("snr_db", "sinad_db", "thd_db", "sfdr_db", "enob", "amp_dbfs", "fin_hz")}
    m["n_samples"] = n_samples
    m["cycles"] = cycles
    return m, {"t": t, "vin": vin, "codes": codes, "freqs": r["freqs"], "spec_dbfs": r["spec_dbfs"],
               "harm_bins": r["harm_bins"]}
