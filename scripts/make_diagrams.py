"""Draw the circuit / block diagrams with schemdraw + matplotlib (free tools)."""
import os
import sys

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import schemdraw
import schemdraw.elements as elm
from matplotlib.patches import FancyBboxPatch

OUT = os.path.join(os.path.dirname(__file__), "..", "docs", "figures")
os.makedirs(OUT, exist_ok=True)


def block_diagram():
    fig, ax = plt.subplots(figsize=(11, 3.4)); ax.axis("off"); ax.set_xlim(0, 11); ax.set_ylim(0, 3.4)
    def box(x, y, w, h, t, fc, sub=""):
        ax.add_patch(FancyBboxPatch((x, y), w, h, boxstyle="round,pad=0.05", fc=fc, ec="#333", lw=1.2))
        ax.text(x + w / 2, y + h / 2 + (0.18 if sub else 0), t, ha="center", va="center", fontsize=9, weight="bold")
        if sub: ax.text(x + w / 2, y + h / 2 - 0.3, sub, ha="center", va="center", fontsize=7.5)
    def arr(x1, x2, y=1.7, t=""):
        ax.annotate("", xy=(x2, y), xytext=(x1, y), arrowprops=dict(arrowstyle="->", lw=1.4))
        if t: ax.text((x1 + x2) / 2, y + 0.15, t, ha="center", fontsize=7)
    box(0.1, 1.2, 1.5, 1.0, "Sense\nsource", "#eeeeee", "Vmid ± 0.2 V")
    box(2.2, 1.2, 2.0, 1.0, "CMOS 2-stage\nop-amp, G = 5", "#cfe3ff", "SPICE, transistor level")
    box(4.8, 1.2, 2.0, 1.0, "Sallen-Key LPF\nf0 ≈ 100 kHz", "#cfe3ff", "SPICE, PMOS-input buffer")
    box(7.4, 1.2, 1.6, 1.0, "8-bit SAR ADC", "#ffe3b8", "BEHAVIORAL (Python)")
    box(9.5, 1.2, 1.4, 1.0, "Codes →\nDNL/INL/ENOB", "#d9f2e3")
    arr(1.6, 2.2); arr(4.2, 4.8); arr(6.8, 7.4, t="0…2.5 V"); arr(9.0, 9.5)
    ax.add_patch(FancyBboxPatch((2.1, 0.95), 4.8, 1.6, boxstyle="round,pad=0.02", fc="none", ec="#1f5fbf", ls="--", lw=1.2))
    ax.text(4.5, 0.62, "transistor-level ngspice simulation (generic level-1 MOSFET models)", ha="center", fontsize=8, color="#1f5fbf")
    ax.add_patch(FancyBboxPatch((7.3, 0.95), 1.8, 1.6, boxstyle="round,pad=0.02", fc="none", ec="#e07b00", ls="--", lw=1.2))
    ax.text(8.2, 0.62, "NumPy behavioral model", ha="center", fontsize=8, color="#e07b00")
    ax.text(5.5, 3.1, "AnalogScope signal chain  -  simulation only (no silicon, no lab hardware)", ha="center", fontsize=10, weight="bold")
    fig.savefig(os.path.join(OUT, "block_diagram.png"), bbox_inches="tight", dpi=160); plt.close(fig)


def frontend():
    d = schemdraw.Drawing()
    d.config(fontsize=10, unit=2.5)
    op1 = d.add(elm.Opamp(leads=True))
    # non-inverting input: Rsrc from the sense source
    d += elm.Line().at(op1.in2).left().length(0.4)
    d += elm.Resistor().left().label("Rsrc\n(≈0 Ω)", loc="bottom")
    d += elm.Line().left().length(0.3)
    d += elm.SourceSin().down().label("Vsense = Vmid + vsig", loc="bottom")
    d += elm.Ground()
    # inverting input node
    d += elm.Line().at(op1.in1).left().length(0.6)
    d += elm.Dot()
    inn = d.here
    d.push()
    d += elm.Resistor().left().label("R1 10k", loc="top")
    d += elm.Line().left().length(0.3)
    d += elm.Vdd().label("Vmid = 1.25 V")
    d.pop()
    d += elm.Line().up().length(1.3)
    d += elm.Resistor().right().length(3.0).label("R2 40k", loc="top")
    d += elm.Line().right().tox(op1.out.x + 0.7)
    d += elm.Line().down().toy(op1.out.y)
    d += elm.Dot().label("amp_out", loc="top")
    amp_out = d.here
    d.push()
    d += elm.Line().at(op1.out).right().length(0.7)
    d.pop()
    # Sallen-Key low-pass
    d += elm.Resistor().right().label("Rk1 47k", loc="top")
    d += elm.Dot()
    n1 = d.here
    d += elm.Resistor().right().label("Rk2 47k", loc="top")
    d += elm.Dot()
    n2 = d.here
    d.push()
    d += elm.Capacitor().down().label("Ck2 22p", loc="bottom")
    d += elm.Ground()
    d.pop()
    op2 = d.add(elm.Opamp(leads=True).anchor("in2"))
    d += elm.Line().at(op2.out).right().length(0.7)
    d += elm.Dot().label("out → ADC", loc="top")
    out = d.here
    d.push()
    d += elm.Capacitor().down().label("Cload 5p", loc="bottom")
    d += elm.Ground()
    d.pop()
    # buffer feedback (unity gain)
    d += elm.Line().at(op2.in1).left().length(0.4)
    d += elm.Line().up().length(0.9)
    d += elm.Line().right().tox(out.x)
    d += elm.Line().down().toy(out.y)
    # Ck1: from n1 over the top to the output
    d += elm.Line().at(n1).up().length(2.3)
    d += elm.Capacitor().right().tox(out.x - 0.5).label("Ck1 47p", loc="top")
    d += elm.Line().right().tox(out.x)
    d += elm.Line().down().toy(out.y + 0.9)
    d += elm.Label().at((op1.out.x - 1.2, op1.out.y - 4.2)).label("X1: NMOS-input two-stage op-amp, G = 1 + R2/R1 = 5", fontsize=9, halign="left")
    d += elm.Label().at((op2.in2.x - 0.5, op2.out.y - 4.2)).label("X2: PMOS-input two-stage op-amp, unity-gain buffer", fontsize=9, halign="left")
    d.save(os.path.join(OUT, "frontend_schematic.png"), dpi=150)


def _mos(ax, x, y, kind, name, wl, flip=False, gate_label=None):
    """Hand-drawn MOSFET symbol; returns pin coordinates. NMOS: drain top / source bottom;
    PMOS: source top / drain bottom.  `flip` mirrors left-right."""
    sg = -1 if flip else 1
    k = dict(color="#222", lw=1.6, solid_capstyle="round")
    ax.plot([x, x], [y - 0.5, y + 0.5], **k)                       # channel
    ax.plot([x - 0.14 * sg] * 2, [y - 0.38, y + 0.38], **k)        # gate plate
    gx = x - 0.14 * sg
    if kind == "p":
        ax.add_patch(plt.Circle((gx - 0.09 * sg, y), 0.07, fc="white", ec="#222", lw=1.3, zorder=3))
        ax.plot([gx - 0.16 * sg, x - 0.7 * sg], [y, y], **k)
    else:
        ax.plot([gx, x - 0.7 * sg], [y, y], **k)
    for yy in (y + 0.4, y - 0.4):                                    # drain/source stubs
        ax.plot([x, x + 0.5 * sg], [yy, yy], **k)
    ax.plot([x + 0.5 * sg] * 2, [y + 0.4, y + 1.0], **k)
    ax.plot([x + 0.5 * sg] * 2, [y - 0.4, y - 1.0], **k)
    ax.text(x + 0.62 * sg, y, f"{name}\n{wl}", ha="left" if sg > 0 else "right", va="center", fontsize=7.5, weight="bold",
            color="#1f5fbf")
    if gate_label:
        ax.text(x - 0.78 * sg, y, gate_label, ha="right" if sg > 0 else "left", va="center", fontsize=8)
    return {"top": (x + 0.5 * sg, y + 1.0), "bot": (x + 0.5 * sg, y - 1.0), "gate": (x - 0.7 * sg, y)}


def opamp_transistor():
    fig, ax = plt.subplots(figsize=(10, 6.6)); ax.axis("off"); ax.set_xlim(-4.2, 12.2); ax.set_ylim(-1.2, 10)
    L = lambda xs, ys, **kw: ax.plot(xs, ys, **{"color": "#222", "lw": 1.4, **kw})
    dot = lambda x, y: ax.plot([x], [y], "o", color="#222", ms=4)
    VDD, GND = 9.0, 0.0
    L([-3, 11.5], [VDD, VDD], lw=2); L([-3, 11.5], [GND, GND], lw=2)
    ax.text(-3.0, VDD + 0.25, "VDD = 3.3 V", fontsize=9, weight="bold"); ax.text(-3.0, GND - 0.55, "GND", fontsize=9, weight="bold")
    M3 = _mos(ax, 2.0, 6.5, "p", "M3", "20/1", flip=True)
    M4 = _mos(ax, 5.0, 6.5, "p", "M4", "20/1")
    M1 = _mos(ax, 1.0, 3.5, "n", "M1", "40/1", gate_label="inn")
    M2 = _mos(ax, 6.0, 3.5, "n", "M2", "40/1", flip=True, gate_label="inp")
    M5 = _mos(ax, 3.0, 1.0, "n", "M5", "20/1", gate_label="nb")
    M6 = _mos(ax, 9.0, 6.5, "p", "M6", "300/1")
    M7 = _mos(ax, 9.0, 2.5, "n", "M7", "150/1", gate_label="nb")
    M8 = _mos(ax, -1.0, 1.0, "n", "M8", "10/1")
    # supply connections
    for m in (M3, M4, M6):
        L([m["top"][0]] * 2, [m["top"][1], VDD]); dot(m["top"][0], VDD)
    for m in (M5, M7, M8):
        L([m["bot"][0]] * 2, [m["bot"][1], GND]); dot(m["bot"][0], GND)
    # mirror gates + diode connection of M3
    L([M3["gate"][0], M4["gate"][0]], [6.5, 6.5])
    gx = (M3["gate"][0] + M4["gate"][0]) / 2
    L([gx, gx], [6.5, 5.2]); L([gx, M3["bot"][0]], [5.2, 5.2]); dot(gx, 6.5); dot(M3["bot"][0], 5.2)
    # M3 drain -> M1 drain, M4 drain -> M2 drain (n3, n4)
    L([M3["bot"][0]] * 2, [M3["bot"][1], M1["top"][1]]); L([M4["bot"][0]] * 2, [M4["bot"][1], M2["top"][1]])
    ax.text(M3["bot"][0] - 0.15, 4.85, "n3", fontsize=8, ha="right")
    n4 = (M4["bot"][0], 5.0); dot(*n4); ax.text(n4[0] + 0.15, 5.12, "n4", fontsize=8)
    # tail node
    L([M1["bot"][0], M1["bot"][0]], [M1["bot"][1], 2.0]); L([M2["bot"][0]] * 2, [M2["bot"][1], 2.0])
    L([M1["bot"][0], M2["bot"][0]], [2.0, 2.0]); L([M5["top"][0]] * 2, [M5["top"][1], 2.0]); dot(M5["top"][0], 2.0)
    ax.text(M5["top"][0] + 0.12, 2.12, "tail", fontsize=8)
    # first stage out n4 -> M6 gate
    L([n4[0], 7.2], [5.6, 5.6]) if False else None
    L([n4[0], 7.4], [5.0, 5.0]); L([7.4, 7.4], [5.0, 6.5]); L([7.4, M6["gate"][0]], [6.5, 6.5]); dot(7.4, 5.0)
    # second stage output
    L([M6["bot"][0]] * 2, [M6["bot"][1], M7["top"][1]]); out = (M6["bot"][0], 4.3); dot(*out)
    L([out[0], 11.0], [4.3, 4.3]); ax.text(11.1, 4.3, "out", fontsize=9, va="center", weight="bold")
    # Miller compensation: n4 -> Rz -> Cc -> out
    L([7.4, 7.4], [5.0, 4.3]); L([7.4, 7.7], [4.3, 4.3])
    ax.add_patch(plt.Rectangle((7.7, 4.18), 0.5, 0.24, fc="white", ec="#222", lw=1.3)); ax.text(7.95, 4.62, "Rz 330", ha="center", fontsize=7.5)
    L([8.2, 8.45], [4.3, 4.3]); L([8.45, 8.45], [4.1, 4.5]); L([8.6, 8.6], [4.1, 4.5]); L([8.6, out[0]], [4.3, 4.3])
    ax.text(8.52, 3.78, "Cc 20p", ha="center", fontsize=7.5)
    # bias: Ib -> M8 diode -> mirrors
    L([M8["top"][0]] * 2, [M8["top"][1], 2.6]); dot(M8["top"][0], 2.6)
    L([M8["top"][0], M8["gate"][0]], [2.6, 2.6]); L([M8["gate"][0]] * 2, [2.6, M8["gate"][1]])
    ax.text(M8["gate"][0] - 0.15, 2.0, "nb", fontsize=8, ha="right")
    ax.add_patch(plt.Circle((M8["top"][0], 5.8), 0.5, fc="white", ec="#222", lw=1.4))
    ax.annotate("", xy=(M8["top"][0], 6.05), xytext=(M8["top"][0], 5.5), arrowprops=dict(arrowstyle="-|>", color="#222"))
    L([M8["top"][0]] * 2, [2.6, 5.3]); L([M8["top"][0]] * 2, [6.3, VDD]); dot(M8["top"][0], VDD)
    ax.text(M8["top"][0] + 0.62, 5.8, "Ib\n20 µA", fontsize=8, va="center")
    ax.text(5.0, -0.95, "Two-stage Miller op-amp (NMOS input). Sizes W/L in µm. nb: gate bias net (M8 mirrors to M5 and M7).",
            ha="center", fontsize=8)
    ax.text(5.0, 9.6, "Transistor-level op-amp X1 (as simulated in ngspice; generic level-1 models)", ha="center", fontsize=10, weight="bold")
    fig.savefig(os.path.join(OUT, "opamp_transistor_level.png"), bbox_inches="tight", dpi=150); plt.close(fig)


if __name__ == "__main__":
    block_diagram()
    for fn in (frontend, opamp_transistor):
        try:
            fn()
        except Exception as e:  # pragma: no cover
            import traceback; traceback.print_exc()
    print("done")
