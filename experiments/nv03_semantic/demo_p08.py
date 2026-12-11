"""Reproduce pilot P08 against the compiler frozen at fec194f."""

import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "nv03"))
from environment import ROOT
from pilot import verify_baseline
from probe import find_counterexample


def main():
    verify_baseline()
    evidence_path = ROOT / ".nv03-private/run-001/P08-1.json"
    evidence = json.loads(evidence_path.read_text(encoding="utf-8"))
    bad = json.loads(evidence["calls"]["B0"]["envelope"]["source_json"])
    private_corrected = json.loads(evidence["calls"]["A0"]["envelope"]["source_json"])
    corrected = {
        "source_version": "1.1", "nodes": [
            {"id": "contacts", "primitive": "query.records", "primitive_version": "1.0", "bindings": {},
             "parameters": {"model": "res.partner", "company_scope": "explicit_allowed_companies",
                            "company_ids": [2], "fields": ["name"], "domain": {
                                "op": "eq", "field": "active", "value": {"type": "Bool", "value": True}},
                            "limit": 500}},
            {"id": "names", "primitive": "render.table", "primitive_version": "1.0",
             "bindings": {"records": {"node": "contacts", "port": "records"}},
             "parameters": {"title": "Active contacts", "columns": [{"field": "name", "label": "Name"}]}}],
        "outputs": [{"node": "names", "port": "table"}],
    }
    report = {"defective": find_counterexample(corrected, bad),
              "private_corrected": find_counterexample(corrected, private_corrected),
              "reference_self_check": find_counterexample(corrected, corrected)}
    print(json.dumps(report, ensure_ascii=False, indent=2))
    if report["defective"]["status"] != "counterexample":
        raise SystemExit("Expected to detect the P08 defect")
    if report["private_corrected"]["status"] != "equivalent_on_bounded_states":
        raise SystemExit("Expected the private corrected P08 contract to match the explicit reference on bounded states")


if __name__ == "__main__":
    main()
