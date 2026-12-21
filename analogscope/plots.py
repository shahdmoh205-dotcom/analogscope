"""Matplotlib figures shared by the dashboard and the static report (mobile-friendly sizes)."""
from __future__ import annotations

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np

BLUE, ORANGE, GREEN, RED, GREY = "#1f5fbf", "#e07b00", "#2a9d5c", "#c62828", "#6b7280"
plt.rcParams.update({"font.size": 9, "axes.grid": True, "grid.alpha": 0.3, "axes.spines.top": False,
                     "axes.spines.right": False, "figure.dpi": 130, "lines.linewidth": 1.5})


def fig_frequency_response(ac, metrics, spec_lo=80e3, spec_hi=120e3):
    f = ac["f"]
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 5.0), sharex=True, gridspec_kw={"height_ratios": [2, 1]})
    a1.semilogx(f, 20 * np.log10(np.abs(ac["H_amp"])), color=GREY, ls="--", label="after amplifier")
    a1.semilogx(f, 20 * np.log10(np.abs(ac["H_out"])), color=BLUE, label="after filter (ADC input)")
    a1.axvspan(spec_lo, spec_hi, color=GREEN, alpha=0.12, label="project -3 dB window")
    a1.axvline(metrics["bw_3db_hz"], color=RED, lw=1, ls=":")
    a1.set_ylabel("Gain [dB]"); a1.set_ylim(-40, 20)
    a1.set_title(f"ngspice AC: gain {metrics['gain_ac_1k_vv']:.3f} V/V, f-3dB = {metrics['bw_3db_hz']/1e3:.1f} kHz")
    a1.legend(loc="lower left", fontsize=7)
    a2.semilogx(f, np.degrees(np.unwrap(np.angle(ac["H_out"]))), color=BLUE)
    a2.set_ylabel("Phase [deg]"); a2.set_xlabel("Frequency [Hz]")
    fig.tight_layout()
    return fig


def fig_dc_transfer(dc, metrics):
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 5.0), gridspec_kw={"height_ratios": [2, 1]})
    a1.plot(dc["vin"], dc["vout"], color=BLUE, label="simulated Vout")
    a1.plot(dc["vin"], dc["ideal"], color=GREY, ls="--", label="best-fit line (gain)")
    a1.axhspan(0.25, 2.25, color=GREEN, alpha=0.10, label="required 0.25–2.25 V window")
    a1.set_xlim(0.8, 1.8); a1.set_ylim(-0.2, 3.6)
    a1.set_xlabel("Vin [V]"); a1.set_ylabel("Vout [V]"); a1.legend(fontsize=7, loc="upper left")
    a1.set_title(f"DC transfer: linear output {metrics['vout_lin_min_v']:.2f}…{metrics['vout_lin_max_v']:.2f} V, clips at {metrics['vout_clip_high_v']:.2f} V")
    a2.plot(dc["vin"], dc["err"] * 1e3, color=ORANGE)
    a2.axhline(2.5 / 256 * 1e3, color=RED, lw=0.8, ls=":"); a2.axhline(-2.5 / 256 * 1e3, color=RED, lw=0.8, ls=":")
    a2.set_xlim(0.8, 1.8); a2.set_ylim(-60, 60); a2.set_xlabel("Vin [V]"); a2.set_ylabel("Error vs line [mV]")
    fig.tight_layout()
    return fig


def fig_noise(ns, metrics):
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.loglog(ns["f"], ns["onoise"] * 1e9, color=BLUE, label="output-referred")
    ax.loglog(ns["f"], ns["inoise"] * 1e9, color=ORANGE, label="input-referred")
    ax.set_xlabel("Frequency [Hz]"); ax.set_ylabel("Noise density [nV/√Hz]"); ax.legend(fontsize=7)
    ax.set_title(f"ngspice .noise: output {metrics['noise_out_uvrms']:.1f} µVrms (10 Hz–1 MHz)")
    fig.tight_layout()
    return fig


def fig_waveforms(chain, n_periods=3):
    tr, idx, codes = chain["tran"], chain["idx"], chain["codes"]
    t = tr["t"]
    cyc = chain["cycles"]
    per = 2048 / cyc
    i0 = idx[0]
    i1 = int(i0 + n_periods * per * 10)
    sl = slice(i0, i1)
    tt = (t[sl] - t[i0]) * 1e6
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 5.0), sharex=True)
    a1.plot(tt, tr["vin"][sl], color=GREY, label="sense input")
    a1.plot(tt, tr["vamp"][sl], color=ORANGE, label="amplifier out")
    a1.plot(tt, tr["vout"][sl], color=BLUE, label="filter out (ADC in)")
    a1.set_ylabel("Voltage [V]"); a1.legend(fontsize=7, ncol=3, loc="upper center"); a1.set_title("Transient (ngspice): amp + filter")
    k = np.arange(len(codes))
    n_show = int(n_periods * per) + 1
    a2.step((idx[:n_show] - i0) * 0.1, codes[:n_show], where="post", color=GREEN, label="ADC code")
    a2.set_xlabel("Time [µs]"); a2.set_ylabel("ADC code"); a2.legend(fontsize=7)
    fig.tight_layout()
    return fig


def fig_overdrive(tr, vmax=3.3):
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.plot(tr["t"] * 1e6, tr["vin"], color=GREY, label="sense input")
    ax.plot(tr["t"] * 1e6, tr["vout"], color=BLUE, label="filter out (clipped)")
    ax.axhline(vmax, color=RED, ls=":", lw=1); ax.axhline(0, color=RED, ls=":", lw=1)
    ax.set_xlabel("Time [µs]"); ax.set_ylabel("Voltage [V]"); ax.legend(fontsize=7)
    ax.set_title("Overdrive: output clips at the supply rails (ngspice transient)")
    fig.tight_layout()
    return fig


def fig_adc_transfer(st):
    fig, (a1, a2) = plt.subplots(2, 1, figsize=(6.4, 5.0))
    a1.plot(st["vin_plot"], st["codes_plot"], color=BLUE, lw=0.8)
    a1.set_xlabel("Vin [V]"); a1.set_ylabel("Code"); a1.set_title("Ramp transfer curve (behavioral ADC)")
    a2.bar(st["code"], st["dnl"], color=ORANGE, width=1.0, label="DNL")
    a2.plot(st["code"], st["inl"], color=BLUE, label="INL")
    a2.set_ylim(-1.2, 1.2); a2.set_xlabel("Code"); a2.set_ylabel("[LSB]"); a2.legend(fontsize=7, loc="upper right")
    a2.set_title("DNL (bars) and INL (line) from code-density histogram")
    fig.tight_layout()
    return fig


def fig_spectrum(freqs, spec_dbfs, m, title="Coherent-sine FFT"):
    fig, ax = plt.subplots(figsize=(6.4, 3.4))
    ax.plot(freqs / 1e3, spec_dbfs, color=BLUE, lw=0.8)
    ax.set_ylim(-110, 5); ax.set_xlabel("Frequency [kHz]"); ax.set_ylabel("Power [dBFS]")
    txt = f"SNR {m['snr_db']:.1f} dB\nSINAD {m['sinad_db']:.1f} dB\nENOB {m['enob']:.2f} bit"
    ax.text(0.98, 0.95, txt, transform=ax.transAxes, ha="right", va="top", fontsize=8,
            bbox=dict(boxstyle="round", fc="white", ec=GREY))
    ax.set_title(title)
    fig.tight_layout()
    return fig


def fig_fault_matrix(df):
    """Heat-map style table: scenario x spec results from a campaign."""
    fig, ax = plt.subplots(figsize=(6.4, 3.6))
    scen = list(df["scenario"]); fails = df["failed_specs"].fillna("")
    keys = sorted({k for s in fails for k in s.split(",") if k})
    mat = np.array([[1 if k in s.split(",") else 0 for k in keys] for s in fails])
    ax.imshow(mat, cmap="Reds", aspect="auto", vmin=0, vmax=1.4)
    ax.set_xticks(range(len(keys))); ax.set_xticklabels(keys, rotation=75, ha="right", fontsize=6)
    ax.set_yticks(range(len(scen))); ax.set_yticklabels(scen, fontsize=7); ax.grid(False)
    ax.set_title("Failed specs per scenario (red = FAIL)")
    fig.tight_layout()
    return fig
