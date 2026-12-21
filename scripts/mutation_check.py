"""Seed deliberate bugs into a temporary copy of the code and confirm the test-suite fails.

Usage: python scripts/mutation_check.py     (takes about 1-2 minutes; needs ngspice)
A mutant is 'killed' if pytest fails, 'SURVIVED' if all tests still pass (a test gap or equivalent mutant).
"""
import os
import shutil
import subprocess
import sys
import tempfile

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
MUTANTS = [
    ("adc.py", "keep = x >= self.dac_levels[trial]", "keep = x >= self.dac_levels[trial] + 0.5", "SAR comparator threshold shifted by 0.5 LSB"),
    ("adc_char.py", "dnl[1:-1] = inner / mean_h - 1.0", "dnl[1:-1] = inner / inner.max() - 1.0", "DNL normalised to max instead of mean"),
    ("adc_char.py", "inl_end = inl_raw - (inl_raw[0] + (inl_raw[-1] - inl_raw[0]) * k / (len(k) - 1))", "inl_end = inl_raw", "INL end-point correction removed"),
    ("adc_char.py", "missing = np.where(hist[1:-1] <= 0.01 * mean_h)[0] + 1", "missing = np.where(hist[1:-1] <= 0.0)[0][:0] + 1", "missing-code detector disabled"),
    ("dsp.py", "enob = (sinad - 1.76 + 20 * np.log10(full_scale / a_pp)) / 6.02", "enob = (sinad - 1.76) / 6.02", "ENOB amplitude correction dropped"),
    ("dsp.py", "p_harm = float(sum(P[b] for b in harm_bins))", "p_harm = 0.0", "harmonics not separated from noise"),
    ("analog_char.py", "below = np.where(mag_db < ref - 3.0)[0]", "below = np.where(mag_db < ref - 6.0)[0]", "-3 dB search uses -6 dB"),
    ("analog_char.py", "offset_in = (vout_mid - p.vmid) / slope", "offset_in = (vout_mid - p.vmid)", "offset not input-referred (divide by gain removed)"),
    ("analog_char.py", "band=(10.0, 1e6)", "band=(10e3, 1e6)", "noise integration band lower edge 10 Hz -> 10 kHz"),
    ("faults.py", 'if _fails(m, "noise_out_uvrms"):', "if False:", "analog-noise diagnosis rule disabled"),
]


def run(tmp):
    r = subprocess.run([sys.executable, "-m", "pytest", "-x", "-q", "-p", "no:cacheprovider", "tests"], cwd=tmp,
                       capture_output=True, text=True)
    lines = r.stdout.strip().splitlines()
    failed = [l.split(" - ")[0].replace("FAILED ", "") for l in lines if l.startswith("FAILED")]
    return r.returncode, (failed[0] if failed else (lines[-1] if lines else ""))


def main():
    results = []
    for fn, old, new, desc in MUTANTS:
        with tempfile.TemporaryDirectory() as d:
            tmp = os.path.join(d, "p")
            shutil.copytree(ROOT, tmp, ignore=shutil.ignore_patterns(".git", "__pycache__", "reports", ".pytest_cache"))
            path = os.path.join(tmp, "analogscope", fn)
            src = open(path).read()
            assert old in src, f"pattern not found in {fn}: {old}"
            open(path, "w").write(src.replace(old, new, 1))
            code, last = run(tmp)
            results.append((desc, "killed" if code != 0 else "SURVIVED", last))
            print(f"[{'killed' if code != 0 else 'SURVIVED':8s}] {desc}  -> {last}", flush=True)
    k = sum(r[1] == "killed" for r in results)
    print(f"\n{k}/{len(results)} mutants killed")
    return 0 if k == len(results) else 1


if __name__ == "__main__":
    sys.exit(main())
