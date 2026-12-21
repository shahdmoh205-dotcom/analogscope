"""Regenerate tests/golden/nominal_metrics.json from a fresh real run (use deliberately)."""
import json
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(__file__), ".."))
from analogscope.pipeline import run_scenario
from analogscope.report import provenance

r = run_scenario("nominal")
g = {k: float(v) for k, v in r["metrics"].items() if isinstance(v, (int, float))}
p = provenance()
g["_meta"] = {"ngspice": p["ngspice"], "python": p["python"], "generated_utc": p["generated_utc"]}
path = os.path.join(os.path.dirname(__file__), "..", "tests", "golden", "nominal_metrics.json")
json.dump(g, open(path, "w"), indent=1, sort_keys=True)
print("wrote", path, "with", len(g) - 1, "metrics")
