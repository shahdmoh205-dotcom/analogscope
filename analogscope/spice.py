"""Thin, dependency-free ngspice runner.

Netlists are written to a temporary directory, run in batch mode (`ngspice -b`),
and results are read back from `wrdata` text files.  Nothing here is mocked: every
analog number in this project comes from an actual ngspice process.
"""
from __future__ import annotations

import os
import re
import shutil
import subprocess
import tempfile
from dataclasses import dataclass

import numpy as np


class NgspiceError(RuntimeError):
    pass


def ngspice_path() -> str | None:
    return shutil.which("ngspice")


def ngspice_available() -> bool:
    return ngspice_path() is not None


def ngspice_version() -> str:
    exe = ngspice_path()
    if not exe:
        return "not installed"
    try:
        out = subprocess.run([exe, "--version"], capture_output=True, text=True, timeout=20).stdout
        m = re.search(r"ngspice-(\d+(?:\.\d+)*)", out)
        return m.group(1) if m else out.strip().splitlines()[0]
    except Exception:  # pragma: no cover
        return "unknown"


@dataclass
class SpiceResult:
    data: dict[str, np.ndarray]
    log: str


_FATAL = re.compile(r"(?im)^(error|fatal|.*singular matrix|.*no convergence|.*timestep too small|.*doAnalyses:.*)")


def run_ngspice(netlist: str, timeout: int = 180) -> SpiceResult:
    """Run `netlist` (which must contain its own .control block writing *.dat files
    with `wrdata`) and return every produced .dat file as a float array."""
    exe = ngspice_path()
    if not exe:
        raise NgspiceError("ngspice executable not found on PATH")
    with tempfile.TemporaryDirectory(prefix="analogscope_") as d:
        with open(os.path.join(d, "run.cir"), "w") as fh:
            fh.write(netlist)
        proc = subprocess.run([exe, "-b", "-o", "run.log", "run.cir"], cwd=d,
                              capture_output=True, text=True, timeout=timeout)
        log = ""
        lp = os.path.join(d, "run.log")
        if os.path.exists(lp):
            with open(lp, errors="replace") as fh:
                log = fh.read()
        log += proc.stdout + proc.stderr
        data: dict[str, np.ndarray] = {}
        for fn in sorted(os.listdir(d)):
            if fn.endswith(".dat"):
                try:
                    data[fn[:-4]] = np.loadtxt(os.path.join(d, fn), ndmin=2)
                except Exception as exc:  # pragma: no cover
                    raise NgspiceError(f"could not parse {fn}: {exc}\n{log[-1500:]}")
        if not data or _FATAL.search(log):
            raise NgspiceError("ngspice failed:\n" + log[-2500:])
        return SpiceResult(data, log)
