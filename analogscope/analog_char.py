"""Automated characterization of the SPICE analog front-end (amp + anti-alias filter)."""
from __future__ import annotations

import numpy as np

from . import circuits as C

_trapz = getattr(np, "trapezoid", None) or np.trapz   # numpy 1.x / 2.x compatible
from .spice import run_ngspice

ADC_LSB_V = 2.5 / 256.0   # used to express linearity tolerance in ADC LSBs


def _interp_logf(f, y, f0):
    return float(np.interp(np.log10(f0), np.log10(f), y))


def ac_response(p: C.AnalogParams):
    """Returns dict with f, H_amp (complex), H_out (complex) from a real ngspice AC run."""
    d = run_ngspice(C.netlist_ac(p)).data["ac_out"]
    return {"f": d[:, 0], "H_amp": d[:, 1] + 1j * d[:, 2], "H_out": d[:, 4] + 1j * d[:, 5]}


def measure_ac(p: C.AnalogParams, ac=None) -> tuple[dict, dict]:
    ac = ac or ac_response(p)
    f, H = ac["f"], ac["H_out"]
    mag_db = 20 * np.log10(np.abs(H))
    g1k_db = _interp_logf(f, mag_db, 1e3)
    ref = g1k_db
    below = np.where(mag_db < ref - 3.0)[0]
    below = below[f[below] > 1e3]
    i = below[0]
    # log-linear interpolation of the -3 dB crossing
    f3 = 10 ** np.interp(ref - 3.0, [mag_db[i], mag_db[i - 1]], [np.log10(f[i]), np.log10(f[i - 1])])
    att500 = ref - _interp_logf(f, mag_db, 500e3)
    # amplifier-only (before filter) bandwidth
    mag_a = 20 * np.log10(np.abs(ac["H_amp"]))
    refa = _interp_logf(f, mag_a, 1e3)
    ia = np.where((mag_a < refa - 3.0) & (f > 1e3))[0][0]
    f3a = 10 ** np.interp(refa - 3.0, [mag_a[ia], mag_a[ia - 1]], [np.log10(f[ia]), np.log10(f[ia - 1])])
    m = {
        "gain_ac_1k_vv": 10 ** (g1k_db / 20),
        "bw_3db_hz": float(f3),
        "bw_amp_only_3db_hz": float(f3a),
        "peaking_db": float(max(0.0, mag_db.max() - ref)),
        "atten_500k_db": float(att500),
    }
    return m, ac


def dc_transfer(p: C.AnalogParams):
    d = run_ngspice(C.netlist_dc(p, step=0.005)).data["dc_out"]
    return {"vin": d[:, 0], "vamp": d[:, 1], "vout": d[:, 3]}


def measure_dc(p: C.AnalogParams, dc=None, lin_tol_v: float = ADC_LSB_V) -> tuple[dict, dict]:
    dc = dc or dc_transfer(p)
    vin, vout = dc["vin"], dc["vout"]
    w = (np.abs(vin - p.vmid) <= 0.1)
    slope, icpt = np.polyfit(vin[w], vout[w], 1)
    vout_mid = float(np.interp(p.vmid, vin, vout))
    offset_in = (vout_mid - p.vmid) / slope          # input-referred offset [V]
    ideal = slope * vin + icpt
    err = vout - ideal
    imid = int(np.argmin(np.abs(vin - p.vmid)))
    lo = imid
    while lo > 0 and abs(err[lo - 1]) <= lin_tol_v:
        lo -= 1
    hi = imid
    while hi < len(vin) - 1 and abs(err[hi + 1]) <= lin_tol_v:
        hi += 1
    m = {
        "gain_dc_vv": float(slope),
        "offset_in_mv": float(offset_in * 1e3),
        "offset_out_mv": float((vout_mid - p.vmid) * 1e3),
        "vout_lin_min_v": float(vout[lo]),
        "vout_lin_max_v": float(vout[hi]),
        "vin_lin_min_v": float(vin[lo]),
        "vin_lin_max_v": float(vin[hi]),
        "vout_clip_low_v": float(vout.min()),
        "vout_clip_high_v": float(vout.max()),
    }
    dc = dict(dc, ideal=ideal, err=err)
    return m, dc


def noise_spectrum(p: C.AnalogParams):
    d = run_ngspice(C.netlist_noise(p)).data["noise_out"]
    return {"f": d[:, 0], "onoise": d[:, 1], "inoise": d[:, 3]}


def _integrate_rms(f, s, f1, f2):
    """RMS of a noise density s [V/rtHz] between f1 and f2, integrated in log-frequency."""
    grid = np.logspace(np.log10(f1), np.log10(f2), 2000)
    si = np.interp(np.log10(grid), np.log10(f), s)
    return float(np.sqrt(_trapz(si ** 2 * grid, np.log(grid))))


def measure_noise(p: C.AnalogParams, ns=None, band=(10.0, 1e6)) -> tuple[dict, dict]:
    ns = ns or noise_spectrum(p)
    f = ns["f"]
    m = {
        "noise_out_uvrms": _integrate_rms(f, ns["onoise"], *band) * 1e6,
        "noise_in_1k_nvrthz": _interp_logf(f, ns["inoise"], 1e3) * 1e9,
        "noise_in_10k_nvrthz": _interp_logf(f, ns["inoise"], 1e4) * 1e9,
    }
    return m, ns


def opamp_openloop(p: C.AnalogParams, cell: str = "opamp"):
    d = run_ngspice(C.netlist_opamp_openloop(p, cell)).data["ol_out"]
    f = d[:, 0]
    A = d[:, 1] + 1j * d[:, 2]
    mag = 20 * np.log10(np.abs(A))
    ph = np.degrees(np.unwrap(np.angle(A)))
    iu = int(np.argmax(mag < 0))
    fu = 10 ** np.interp(0.0, [mag[iu], mag[iu - 1]], [np.log10(f[iu]), np.log10(f[iu - 1])])
    ph_u = float(np.interp(np.log10(fu), np.log10(f), ph))
    pm = 180.0 - (ph[0] - ph_u)
    tag = "opamp" if cell == "opamp" else "buffer"
    m = {f"{tag}_dc_gain_db": float(mag[0]), f"{tag}_ugf_hz": float(fu), f"{tag}_phase_margin_deg": float(pm)}
    return m, {"f": f, "A": A}


def transient(p: C.AnalogParams, fin: float, amp: float, tstop: float, tstep: float):
    d = run_ngspice(C.netlist_tran(p, fin, amp, tstop, tstep)).data["tran_out"]
    # wrdata for 3 real vectors: t, v1, t, v2, t, v3
    return {"t": d[:, 0], "vin": d[:, 1], "vamp": d[:, 3], "vout": d[:, 5]}


def characterize_analog(p: C.AnalogParams) -> tuple[dict, dict]:
    """All analog metrics + raw curves for plotting."""
    m_ac, ac = measure_ac(p)
    m_dc, dc = measure_dc(p)
    m_n, ns = measure_noise(p)
    m_ol, ol = opamp_openloop(p, "opamp")
    m_olp, olp = opamp_openloop(p, "opamp_p")
    metrics = {**m_ac, **m_dc, **m_n, **m_ol, **m_olp}
    metrics["gain_error_pct"] = (metrics["gain_ac_1k_vv"] / p.nominal_gain - 1.0) * 100.0
    return metrics, {"ac": ac, "dc": dc, "noise": ns, "openloop": ol, "openloop_buffer": olp}
