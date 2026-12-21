"""Netlist generators for the AnalogScope analog front-end (transistor level).

Signal chain (all in ngspice):
    Vsense --> [CMOS two-stage op-amp, non-inverting, G = 1 + R2/R1 = 5]
           --> [unity-gain Sallen-Key 2nd-order low-pass, f0 ~ 100 kHz, same op-amp]
           --> ADC input (modelled here only as a 5 pF load)

Transistor models are GENERIC level-1 MOSFET cards written for this project
(0.35 um-class numbers).  They are NOT a foundry PDK and NOT SolarEdge technology.
"""
from __future__ import annotations

from dataclasses import dataclass, replace

MODEL_CARDS = """* Generic level-1 models (project-defined, illustrative; NOT a foundry PDK).
* KF values are scaled so the 1/f corner of the input pair is a few kHz (ngspice level-1 flicker scaling
* differs from typical foundry KF numbers); this is a project choice, not extracted data.
.model nmos_g nmos level=1 vto=0.60 kp=170u gamma=0.45 phi=0.80 lambda=0.04 tox=7.5n cgso=2e-10 cgdo=2e-10 cj=9e-4 kf=1e-29 af=1
.model pmos_g pmos level=1 vto=-0.70 kp=58u gamma=0.40 phi=0.80 lambda=0.05 tox=7.5n cgso=2e-10 cgdo=2e-10 cj=9e-4 kf=1e-30 af=1
"""


@dataclass(frozen=True)
class AnalogParams:
    vdd: float = 3.3          # supply [V]
    vmid: float = 1.25        # signal reference / mid-scale of 0..2.5 V ADC range [V]
    r1: float = 10e3          # feedback resistor to Vmid [ohm]
    r2: float = 40e3          # feedback resistor out->inn [ohm]  (gain = 1 + r2/r1 = 5)
    r_src: float = 0.0        # extra series resistance in the sense path [ohm] (fault knob)
    dvt_m1: float = 0.0       # threshold shift of input device M1 [V] (offset fault knob)
    sk_r: float = 47e3        # Sallen-Key resistors [ohm]
    sk_c1: float = 47e-12     # SK feedback capacitor [F]
    sk_c2: float = 22e-12     # SK shunt capacitor [F]
    cload: float = 5e-12      # ADC input capacitance [F]
    ibias: float = 20e-6      # op-amp reference current [A]

    @property
    def nominal_gain(self) -> float:
        return 1.0 + self.r2 / self.r1

    def with_(self, **kw) -> "AnalogParams":
        return replace(self, **kw)


OPAMP_SUBCKT = """* Two-stage Miller-compensated CMOS op-amp. nodes: inp inn out vdd (vss = 0)
.subckt opamp inp inn out vdd
Ib   vdd nb   {ibias}
M8   nb  nb   0   0   nmos_g W=10u  L=1u
M5   nt  nb   0   0   nmos_g W=20u  L=1u
M1   n3  inn  nt  0   nmos_m1 W=40u L=1u
M2   n4  inp  nt  0   nmos_g W=40u  L=1u
M3   n3  n3   vdd vdd pmos_g W=20u  L=1u
M4   n4  n3   vdd vdd pmos_g W=20u  L=1u
M6   out n4   vdd vdd pmos_g W=300u L=1u
M7   out nb   0   0   nmos_g W=150u L=1u
Rz   n4  nz   330
Cc   nz  out  20p
.ends opamp

* Complementary PMOS-input version (same two-stage topology) -> input range reaches down to 0 V.
.subckt opamp_p inp inn out vdd
Ib   nb  0    {ibias}
M8   nb  nb   vdd vdd pmos_g W=30u  L=1u
M5   nt  nb   vdd vdd pmos_g W=60u  L=1u
M1   n3  inn  nt  vdd pmos_g W=120u L=1u
M2   n4  inp  nt  vdd pmos_g W=120u L=1u
M3   n3  n3   0   0   nmos_g W=10u  L=1u
M4   n4  n3   0   0   nmos_g W=10u  L=1u
M6   out n4   0   0   nmos_g W=150u L=1u
M7   out nb   vdd vdd pmos_g W=450u L=1u
Rz   n4  nz   330
Cc   nz  out  20p
.ends opamp_p
"""


def _models(p: AnalogParams) -> str:
    m1 = (f".model nmos_m1 nmos level=1 vto={0.60 + p.dvt_m1:.6f} kp=170u gamma=0.45 phi=0.80 "
          "lambda=0.04 tox=7.5n cgso=2e-10 cgdo=2e-10 cj=9e-4 kf=1e-29 af=1\n")
    return MODEL_CARDS + m1 + OPAMP_SUBCKT.format(ibias=f"dc {p.ibias:.6g}")


def frontend_core(p: AnalogParams, source_line: str) -> str:
    """Circuit body shared by all analyses. `source_line` defines Vsig (node sig)."""
    rsrc = (f"Rsrc sig inp {p.r_src:.6g}\n" if p.r_src > 0 else "Rsrc sig inp 1m\n")
    return f"""{_models(p)}
Vdd  vdd  0 dc {p.vdd}
Vmid vmid 0 dc {p.vmid}
{source_line}
{rsrc}Xamp inp inn amp_out vdd opamp
R1   inn  vmid {p.r1:.6g}
R2   amp_out inn {p.r2:.6g}
* unity-gain Sallen-Key low-pass (Q~0.73) built around the complementary PMOS-input op-amp
Rk1  amp_out n1 {p.sk_r:.6g}
Rk2  n1 n2 {p.sk_r:.6g}
Ck1  n1 out {p.sk_c1:.6g}
Ck2  n2 0 {p.sk_c2:.6g}
Xbuf n2 out out vdd opamp_p
Cld  out 0 {p.cload:.6g}
"""


def netlist_ac(p: AnalogParams, fstart=10.0, fstop=100e6, ppd=40) -> str:
    return f"""AnalogScope AC frequency response
{frontend_core(p, f"Vsig sig 0 dc {p.vmid} ac 1")}
.options reltol=1e-4 gmin=1e-14
.control
op
ac dec {ppd} {fstart} {fstop}
wrdata ac_out.dat v(amp_out) v(out)
.endc
.end
"""


def netlist_noise(p: AnalogParams, fstart=1.0, fstop=10e6, ppd=40) -> str:
    return f"""AnalogScope noise analysis
{frontend_core(p, f"Vsig sig 0 dc {p.vmid} ac 1")}
.options reltol=1e-4 gmin=1e-14 TEMP=27
.control
noise v(out) Vsig dec {ppd} {fstart} {fstop}
setplot noise1
wrdata noise_out.dat onoise_spectrum inoise_spectrum
.endc
.end
"""


def netlist_dc(p: AnalogParams, vstart=0.0, vstop=None, step=0.01) -> str:
    vstop = p.vdd if vstop is None else vstop
    return f"""AnalogScope DC transfer sweep
{frontend_core(p, f"Vsig sig 0 dc {p.vmid}")}
.options reltol=1e-5 gmin=1e-14
.control
dc Vsig {vstart} {vstop} {step}
wrdata dc_out.dat v(amp_out) v(out)
.endc
.end
"""


def netlist_tran(p: AnalogParams, fin: float, amp: float, tstop: float, tstep: float,
                 tmax: float | None = None) -> str:
    tmax = tstep if tmax is None else tmax
    src = f"Vsig sig 0 dc {p.vmid} sin({p.vmid} {amp} {fin} 0 0 0)"
    return f"""AnalogScope transient
{frontend_core(p, src)}
.options reltol=1e-4 gmin=1e-14 interp
.control
tran {tstep:.6g} {tstop:.6g} 0 {tmax:.6g}
wrdata tran_out.dat v(sig) v(amp_out) v(out)
.endc
.end
"""


def netlist_opamp_openloop(p: AnalogParams, cell: str = "opamp") -> str:
    """Open-loop op-amp testbench (DC loop closed with a huge inductor, AC opened with a
    huge capacitor).  inp biased at Vmid; ac stimulus injected at inn."""
    return f"""AnalogScope op-amp open-loop gain / phase margin
{_models(p)}
Vdd  vdd  0 dc {p.vdd}
Vcm  inp  0 dc {p.vmid}
Xamp inp inn out vdd {cell}
Lfb  out inn 1G
Cac  inn  ac_in 1G
Vac  ac_in 0 dc 0 ac 1
Cld  out 0 {p.cload:.6g}
.options reltol=1e-4 gmin=1e-14
.control
op
ac dec 40 1 1G
wrdata ol_out.dat v(out)
.endc
.end
"""
