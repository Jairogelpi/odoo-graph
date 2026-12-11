"""Measure bounded P08 probing time and state count."""

import json
from pathlib import Path
import statistics
import sys
from time import perf_counter

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nv03"))
from environment import ROOT
from probe import find_counterexample, p08_states


def main():
    evidence = json.loads((ROOT / ".nv03-private/run-001/P08-1.json").read_text(encoding="utf-8"))
    bad = json.loads(evidence["calls"]["B0"]["envelope"]["source_json"])
    good = json.loads(evidence["calls"]["A0"]["envelope"]["source_json"])
    samples = {"defective": [], "private_corrected": []}
    for _ in range(31):
        for label, candidate in (("defective", bad), ("private_corrected", good)):
            start = perf_counter()
            result = find_counterexample(good, candidate, p08_states())
            samples[label].append({"elapsed_ms": (perf_counter() - start) * 1000,
                                   "states": result["states_explored"], "status": result["status"]})
    print(json.dumps({label: {"maximum_states": 16, "runs": len(values),
                             "median_states_explored": statistics.median(row["states"] for row in values),
                             "median_ms": round(statistics.median(row["elapsed_ms"] for row in values), 3),
                             "p95_ms": round(sorted(row["elapsed_ms"] for row in values)[29], 3)}
                      for label, values in samples.items()}, indent=2))


if __name__ == "__main__":
    main()
