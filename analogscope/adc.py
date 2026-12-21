"""BEHAVIORAL 8-bit SAR ADC model (pure Python/NumPy).

IMPORTANT: this is NOT a transistor-level SPICE simulation.  It is a mathematical
model of a charge-redistribution SAR converter: a binary-weighted DAC with capacitor
mismatch, a comparator decision per bit, input-referred Gaussian noise, an offset and
a reference-voltage error.  Non-idealities are parameters, not extracted from silicon.
"""
from __future__ import annotations

from dataclasses import dataclass, field, replace

import numpy as np


@dataclass(frozen=True)
class ADCParams:
    nbits: int = 8
    vref: float = 2.5               # nominal reference [V]; input range 0..vref
    vref_err: float = 0.0           # fractional error of the *actual* reference
    offset_lsb: float = 0.0         # input-referred offset [LSB]
    noise_lsb: float = 0.25         # input-referred rms noise [LSB]
    cap_sigma: float = 0.010        # unit-capacitor relative sigma (mismatch)
    bit_err_lsb: tuple = ()         # explicit DAC bit-weight errors: ((bit, err_in_LSB), ...)
    seed: int = 7                   # seeds mismatch AND noise (deterministic)

    def with_(self, **kw) -> "ADCParams":
        return replace(self, **kw)

    @property
    def lsb_nominal(self) -> float:
        return self.vref / 2 ** self.nbits

    @property
    def lsb_actual(self) -> float:
        return self.vref * (1.0 + self.vref_err) / 2 ** self.nbits


class SarADC:
    def __init__(self, params: ADCParams | None = None):
        self.p = params or ADCParams()
        n = self.p.nbits
        rng = np.random.default_rng(self.p.seed)
        bits = np.arange(n)
        eps = rng.standard_normal(n) * self.p.cap_sigma / np.sqrt(2.0 ** bits)  # relative weight error
        self.weights = (2.0 ** bits) * (1.0 + eps)                               # in LSB
        for b, e in self.p.bit_err_lsb:
            self.weights[b] += e
        codes = np.arange(2 ** n)
        bitmat = (codes[:, None] >> bits[None, :]) & 1
        self.dac_levels = bitmat @ self.weights    # DAC output [LSB] for each trial code

    def convert(self, v, noise: bool = True) -> np.ndarray:
        """Vectorized successive-approximation conversion of input voltages `v` [V]."""
        v = np.asarray(v, dtype=float)
        x = v / self.p.lsb_actual + self.p.offset_lsb
        if noise and self.p.noise_lsb > 0:
            rng = np.random.default_rng(self.p.seed + 1000)
            x = x + rng.standard_normal(x.shape) * self.p.noise_lsb
        code = np.zeros(x.shape, dtype=np.int64)
        for b in range(self.p.nbits - 1, -1, -1):
            trial = code | (1 << b)
            keep = x >= self.dac_levels[trial]
            code = np.where(keep, trial, code)
        return code
