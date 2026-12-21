"""AnalogScope - Streamlit dashboard (simulation-based; mobile friendly)."""
from __future__ import annotations

import io
import os
import tempfile
import zipfile

import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import streamlit as st

from analogscope import plots as P
from analogscope.adc import ADCParams, SarADC
from analogscope.adc_char import dynamic_test, static_test
from analogscope.analog_char import transient
from analogscope.circuits import AnalogParams
from analogscope.faults import FAULT_TITLES, SCENARIOS, Scenario
from analogscope.pipeline import run_campaign, run_scenario
from analogscope.report import DISCLAIMER, export_all
from analogscope.specs import evaluate
from analogscope.spice import ngspice_available, ngspice_version

ROOT = os.path.dirname(os.path.abspath(__file__))
REPO_URL = "https://github.com/shahdmoh205-dotcom/analogscope"

st.set_page_config(page_title="AnalogScope", page_icon="📟", layout="centered", initial_sidebar_state="collapsed")
st.markdown("""
<style>
.block-container {padding-top: 1.2rem; padding-bottom: 3rem; max-width: 820px;}
[data-testid="stMetricValue"] {font-size: 1.25rem;}
[data-testid="stMetricLabel"] p {font-size: 0.78rem;}
.banner {background:#fff4e5;border-left:4px solid #e07b00;padding:.55rem .8rem;border-radius:4px;font-size:.85rem;margin:.4rem 0 .8rem 0;color:#3b2a10}
.pass {color:#1b7f46;font-weight:700} .fail {color:#c62828;font-weight:700}
.stTabs [data-baseweb="tab-list"] {gap: 2px; overflow-x: auto;}
.stTabs [data-baseweb="tab"] {padding: 0.35rem 0.6rem; white-space: nowrap;}
</style>""", unsafe_allow_html=True)


def show(fig):
    st.pyplot(fig, width="stretch")
    plt.close(fig)


@st.cache_data(show_spinner=False)
def cached_scenario(key: str):
    return run_scenario(key)


@st.cache_data(show_spinner=False)
def cached_campaign():
    return run_campaign()[0]


@st.cache_data(show_spinner=False)
def cached_overdrive(fin_hz: float, amp_v: float):
    p = AnalogParams()
    per = 1.0 / fin_hz
    return transient(p, fin_hz, amp_v, 4 * per, per / 400)


def color_result(v):
    return "background-color:#d9f2e3" if v == "PASS" else ("background-color:#f8d7da" if v == "FAIL" else "")


def spec_table(df: pd.DataFrame):
    d = df.drop(columns=["Key"]).copy()
    d["Measured"] = d["Measured"].map(lambda v: f"{v:.4g}")
    st.dataframe(d.style.map(color_result, subset=["Result"]), width="stretch", hide_index=True)


# ------------------------------------------------------------------ header
st.title("📟 AnalogScope")
st.caption("Automated analog & mixed-signal characterization lab - sense amplifier + filter (ngspice) and 8-bit SAR ADC (behavioral)")
st.markdown(f'<div class="banner"><b>Simulation-based validation project.</b> Not measured silicon, not lab hardware. '
            f'Specifications are <b>project-defined</b>, not SolarEdge requirements. ngspice {ngspice_version()}.</div>',
            unsafe_allow_html=True)

if not ngspice_available():
    st.error("ngspice is not installed in this environment, so live SPICE simulation is unavailable. "
             "Install it (`apt install ngspice`) or see the committed results in the repository `reports/` folder.")
    st.stop()

options = {k: v.title for k, v in SCENARIOS.items()}
scenario_key = st.selectbox("Scenario (fault injection)", list(options), format_func=lambda k: options[k],
                            help="Applies to every tab. 'Nominal' = healthy design.")
sc: Scenario = SCENARIOS[scenario_key]
with st.spinner("Running ngspice + behavioral ADC tests ..."):
    R = cached_scenario(scenario_key)
M, SP = R["metrics"], R["specs"]
n_fail = int((SP["Result"] == "FAIL").sum())

tabs = st.tabs(["⚡ Quick Demo", "〰 Waveforms", "📈 Frequency", "🎚 ADC", "🩺 Faults", "📄 Reports"])

# ------------------------------------------------------------------ Quick demo
with tabs[0]:
    st.subheader("30-second demo")
    st.write(f"**Scenario:** {sc.title}")
    st.caption(sc.description)
    c1, c2 = st.columns(2)
    c1.metric("Specs", f"{len(SP) - n_fail} / {len(SP)} PASS", delta=None if n_fail == 0 else f"{n_fail} FAIL", delta_color="inverse")
    found = [f["fault_id"] for f in R["findings"]]
    c2.metric("Diagnosis (from measurements)", ", ".join(found) if found else "No fault found")
    k1, k2, k3, k4 = st.columns(4)
    k1.metric("Gain", f"{M['gain_ac_1k_vv']:.3f} V/V")
    k2.metric("-3 dB BW", f"{M['bw_3db_hz']/1e3:.1f} kHz")
    k3.metric("Out noise", f"{M['noise_out_uvrms']:.0f} µVrms")
    k4.metric("Offset", f"{M['offset_in_mv']:.2f} mV")
    k5, k6, k7, k8 = st.columns(4)
    k5.metric("max |DNL|", f"{M['dnl_max_lsb']:.2f} LSB")
    k6.metric("max |INL|", f"{M['inl_max_lsb']:.2f} LSB")
    k7.metric("ENOB (ADC)", f"{M['enob']:.2f} bit")
    k8.metric("Missing codes", f"{M['missing_codes']}")
    if sc.expected:
        ok = found == [sc.expected]
        st.success(f"Injected **{sc.expected}** → diagnosed **{', '.join(found) or 'nothing'}** ✔ correct" if ok else
                   f"Injected {sc.expected} but diagnosed {found} ✘")
    elif not found:
        st.success("Healthy design: all project-defined specs pass, no fault diagnosed.")
    for f in R["findings"]:
        st.warning(f"**{f['diagnosis']}** - {f['evidence']}")
    with st.expander("Full PASS/FAIL table (project-defined specs)", expanded=False):
        spec_table(SP)
    st.caption("Tip: pick another scenario in the selector above - every number is re-simulated, nothing is hard-coded.")

# ------------------------------------------------------------------ Waveforms
with tabs[1]:
    st.subheader("Signal waveforms")
    st.write("Sine → CMOS amplifier (G=5) → Sallen-Key filter → sampled at 1 MS/s → 8-bit behavioral ADC.")
    show(P.fig_waveforms(R["chain"]))
    st.caption(f"Input 0.2 V amplitude at {R['chain']['tran']['t'].size and M['fin_hz']/1e3:.1f} kHz (coherent with 2048 samples). "
               "The transient is noiseless; analog noise enters the system ENOB via the .noise analysis (see docs).")
    st.markdown("**Clipping / overdrive experiment (live ngspice transient, nominal circuit)**")
    a, b = st.columns(2)
    amp = a.slider("Input amplitude [V]", 0.05, 0.60, 0.50, 0.05)
    fin = b.select_slider("Frequency [kHz]", options=[5, 10, 20, 50], value=10)
    tr = cached_overdrive(fin * 1e3, amp)
    show(P.fig_overdrive(tr))
    lin_lo, lin_hi = M["vout_lin_min_v"], M["vout_lin_max_v"]
    peak = tr["vout"].max()
    st.info(f"Output peak {peak:.2f} V; the linear output range of this circuit is {lin_lo:.2f}…{lin_hi:.2f} V "
            f"→ {'clipping / compression expected' if peak > lin_hi - 0.05 or tr['vout'].min() < lin_lo + 0.02 else 'inside the linear range'}.")

# ------------------------------------------------------------------ Frequency response
with tabs[2]:
    st.subheader("Frequency response, DC transfer, noise")
    A = R["analog_curves"]
    show(P.fig_frequency_response(A["ac"], M))
    c1, c2, c3 = st.columns(3)
    c1.metric("Gain @1 kHz", f"{M['gain_ac_1k_vv']:.3f} V/V", f"{M['gain_error_pct']:+.2f} % vs 5.0")
    c2.metric("-3 dB bandwidth", f"{M['bw_3db_hz']/1e3:.1f} kHz")
    c3.metric("Atten @500 kHz", f"{M['atten_500k_db']:.1f} dB")
    show(P.fig_dc_transfer(A["dc"], M))
    d1, d2, d3 = st.columns(3)
    d1.metric("Input offset", f"{M['offset_in_mv']:.3f} mV")
    d2.metric("Linear out range", f"{M['vout_lin_min_v']:.2f}–{M['vout_lin_max_v']:.2f} V")
    d3.metric("Op-amp PM", f"{M['opamp_phase_margin_deg']:.0f}°")
    show(P.fig_noise(A["noise"], M))
    st.caption(f"Input-referred noise: {M['noise_in_1k_nvrthz']:.0f} nV/√Hz @1 kHz, {M['noise_in_10k_nvrthz']:.0f} nV/√Hz @10 kHz. "
               "Generic level-1 models with project-scaled flicker coefficient - illustrative, not a foundry PDK.")

# ------------------------------------------------------------------ ADC
with tabs[3]:
    st.subheader("ADC characterization (behavioral SAR model)")
    st.markdown('<div class="banner">Behavioral model (NumPy), <b>not</b> a transistor-level SPICE simulation: binary-weighted DAC '
                'with capacitor mismatch, comparator, Gaussian noise, offset and reference error.</div>', unsafe_allow_html=True)
    sandbox = st.checkbox("Sandbox: override ADC parameters", value=False)
    if sandbox:
        s1, s2 = st.columns(2)
        noise = s1.slider("Input noise [LSB rms]", 0.0, 2.0, float(sc.adc.get("noise_lsb", 0.25)), 0.05)
        sig = s2.slider("Unit-cap mismatch σ [%]", 0.0, 5.0, 1.0, 0.1)
        s3, s4 = st.columns(2)
        off = s3.slider("Offset [LSB]", -6.0, 6.0, float(sc.adc.get("offset_lsb", 0.0)), 0.5)
        vre = s4.slider("Reference error [%]", -10.0, 10.0, float(sc.adc.get("vref_err", 0.0) * 100), 0.5)
        msb = st.slider("MSB weight error [LSB]", -4.0, 4.0, 0.0, 0.2)
        ap = ADCParams(noise_lsb=noise, cap_sigma=sig / 100, offset_lsb=off, vref_err=vre / 100,
                       bit_err_lsb=((7, msb),) if msb else ())
        adc = SarADC(ap)
        ms, sc_curves = static_test(adc)
        md, dc_curves = dynamic_test(adc)
        M_adc = {**ms, **md}
        st.dataframe(evaluate(M_adc).drop(columns=["Key"]).assign(Measured=lambda d: d["Measured"].map(lambda v: f"{v:.4g}")),
                     width="stretch", hide_index=True)
    else:
        sc_curves, dc_curves, M_adc = R["adc_static"], R["adc_dynamic"], M
    show(P.fig_adc_transfer(sc_curves))
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("max |DNL|", f"{M_adc['dnl_max_lsb']:.2f} LSB")
    c2.metric("max |INL|", f"{M_adc['inl_max_lsb']:.2f} LSB")
    c3.metric("Missing codes", f"{M_adc['missing_codes']}")
    c4.metric("Offset / gain", f"{M_adc['adc_offset_lsb']:.2f} LSB / {M_adc['adc_gain_error_pct']:.2f} %")
    if M_adc["missing_codes"]:
        st.warning(f"Missing codes: {M_adc['missing_code_list']}")
    show(P.fig_spectrum(dc_curves["freqs"], dc_curves["spec_dbfs"], M_adc, "Coherent-sine FFT (N=4096, 127 cycles, -0.5 dBFS)"))
    e1, e2, e3, e4 = st.columns(4)
    e1.metric("SNR", f"{M_adc['snr_db']:.1f} dB")
    e2.metric("SINAD", f"{M_adc['sinad_db']:.1f} dB")
    e3.metric("THD", f"{M_adc['thd_db']:.1f} dB")
    e4.metric("ENOB", f"{M_adc['enob']:.2f} bit")
    st.caption("Ideal 8-bit reference: ENOB 8.0, SNR ≈ 49.4 dB at -0.5 dBFS (verified by the test-suite).")

# ------------------------------------------------------------------ Faults
with tabs[4]:
    st.subheader("Fault diagnosis")
    st.write("Each fault is injected into the circuit/ADC parameters, the full test-suite is re-run, and a rule-based "
             "diagnosis looks **only at the measured metrics** (never at the injected label).")
    st.markdown(f"**Selected scenario:** {sc.title}")
    if R["findings"]:
        for f in R["findings"]:
            st.error(f"**{f['fault_id']}** - {f['diagnosis']}\n\n{f['evidence']}")
    else:
        st.success("No fault diagnosed.")
    failed = SP[SP["Result"] == "FAIL"]
    if len(failed):
        st.write("Failing specs:")
        spec_table(failed)
    st.divider()
    st.markdown("**Full campaign** (all scenarios, live)")
    if st.button("Run all scenarios now"):
        st.session_state["campaign"] = cached_campaign()
    camp = st.session_state.get("campaign")
    src = "live run just now"
    if camp is None:
        path = os.path.join(ROOT, "reports", "fault_campaign.csv")
        if os.path.exists(path):
            camp, src = pd.read_csv(path), "committed run in reports/ (press the button to re-simulate)"
    if camp is not None:
        st.caption(f"Source: {src}")
        view = camp[["scenario", "injected_fault_id", "diagnosed", "correct", "spec_fails"]]
        st.dataframe(view, width="stretch", hide_index=True)
        st.metric("Correctly identified", f"{int(camp['correct'].sum())} / {len(camp)}")
        show(P.fig_fault_matrix(camp))
        st.caption("Limits of this result: 9 hand-chosen scenarios, single-fault injections, rules written by the author - "
                   "a demonstration of the method, not a statistical fault-coverage claim.")

# ------------------------------------------------------------------ Reports
with tabs[5]:
    st.subheader("Downloadable reports")
    st.write("Generate a fresh report set (re-simulates all scenarios, about 5 seconds):")
    if st.button("Generate Excel + CSV + Markdown report"):
        with tempfile.TemporaryDirectory() as d:
            export_all(d)
            buf = io.BytesIO()
            with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
                for dp, _, fns in os.walk(d):
                    for fn in fns:
                        full = os.path.join(dp, fn)
                        z.write(full, os.path.relpath(full, d))
            st.session_state["zip"] = buf.getvalue()
            st.session_state["xlsx"] = open(os.path.join(d, "analogscope_report.xlsx"), "rb").read()
            st.session_state["md"] = open(os.path.join(d, "technical_report.md"), "rb").read()
    if "xlsx" in st.session_state:
        st.download_button("⬇ Excel report (.xlsx)", st.session_state["xlsx"], "analogscope_report.xlsx",
                           "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.download_button("⬇ Technical report (.md)", st.session_state["md"], "technical_report.md", "text/markdown")
        st.download_button("⬇ Everything (CSV + figures + Excel, .zip)", st.session_state["zip"], "analogscope_reports.zip", "application/zip")
    st.download_button("⬇ Current scenario PASS/FAIL (.csv)", SP.to_csv(index=False).encode(), f"spec_report_{scenario_key}.csv", "text/csv")
    st.divider()
    st.markdown(f"**Source code, circuit diagrams, lab procedures, tests:** [{REPO_URL}]({REPO_URL})")
    st.caption(DISCLAIMER)
