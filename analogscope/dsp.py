"""Coherent-sampling spectral analysis (SNR / SINAD / THD / SFDR / ENOB)."""
from __future__ import annotations

import math

import numpy as np


def coherent_cycles(n_samples: int, target_cycles: int) -> int:
    """Nearest odd integer cycle count that is coprime with n_samples."""
    m = target_cycles | 1
    while math.gcd(m, n_samples) != 1:
        m += 2
    return m


def sine_analysis(codes, nbits: int, fs: float, cycles: int, n_harm: int = 9) -> dict:
    x = np.asarray(codes, dtype=float)
    n = len(x)
    x = x - x.mean()
    X = np.fft.rfft(x) / n
    P = np.abs(X) ** 2
    P[1:n // 2 + (0 if n % 2 == 0 else 1)] *= 2.0        # one-sided power
    if n % 2 == 0:
        P[n // 2] = np.abs(X[n // 2]) ** 2
    P[0] = 0.0
    sig_bin = cycles
    p_sig = P[sig_bin]
    harm_bins = []
    for h in range(2, n_harm + 2):
        b = (h * cycles) % n
        if b > n // 2:
            b = n - b
        if b not in (0, sig_bin) and b not in harm_bins:
            harm_bins.append(b)
    p_harm = float(sum(P[b] for b in harm_bins))
    p_tot = float(P.sum())
    p_noise = max(p_tot - p_sig - p_harm, 1e-12 * p_sig)   # guard: float residue of a noise-free sine
    snr = 10 * np.log10(p_sig / p_noise)
    sinad = 10 * np.log10(p_sig / (p_noise + p_harm))
    thd = 10 * np.log10(max(p_harm, 1e-30) / p_sig)
    spur = P.copy(); spur[sig_bin] = 0
    sfdr = 10 * np.log10(p_sig / spur.max())
    full_scale = 2.0 ** nbits
    a_pp = 2 * math.sqrt(2 * p_sig)                      # peak-to-peak amplitude in codes
    enob = (sinad - 1.76 + 20 * np.log10(full_scale / a_pp)) / 6.02
    amp_dbfs = 20 * np.log10(a_pp / full_scale)
    freqs = np.arange(len(P)) * fs / n
    spec_dbfs = 10 * np.log10(np.maximum(P, 1e-30) / (full_scale ** 2 / 8))   # rel. full-scale sine power
    return {"snr_db": float(snr), "sinad_db": float(sinad), "thd_db": float(thd), "sfdr_db": float(sfdr),
            "enob": float(enob), "amp_dbfs": float(amp_dbfs), "fin_hz": cycles * fs / n,
            "freqs": freqs, "spec_dbfs": spec_dbfs, "harm_bins": harm_bins}
