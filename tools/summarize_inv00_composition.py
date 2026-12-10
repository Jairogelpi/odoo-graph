"""Publish comparable measurements while retaining private telemetry separately."""

import argparse
from collections import Counter, defaultdict
from decimal import Decimal
import hashlib
import json
from pathlib import Path
from statistics import median

from inv00_composition import ARMS, BYTE_LIMIT, CANDIDATE_LIMIT


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def totals(rows):
    before, after = {}, {}
    for label, totals_by_stage in (("before", before), ("after", after)):
        for key in ("facts", "anchors", "anchors_found", "windows", "relevant_windows",
                    "redundant_lines", "competing", "tokens", "bytes"):
            totals_by_stage[key] = sum(row[label][key] for row in rows)
        totals_by_stage["full_facts"] = sum(sum(row[label]["covered"].values()) for row in rows)
        totals_by_stage["fully_covered_tasks"] = sum(all(row[label]["covered"].values()) for row in rows)
        windows = totals_by_stage["windows"]
        totals_by_stage["precision_on_annotated_anchors"] = (
            round(totals_by_stage["relevant_windows"] / windows, 6) if windows else None
        )
    return {
        "before": before, "after": after,
        "retention": round(after["full_facts"] / before["full_facts"], 6) if before["full_facts"] else None,
        "median_ms": round(1000 * median(row["retrieve_seconds"] + row["pack_seconds"] for row in rows), 3),
    }


def frontier(arms):
    scores = {name: (row["after"]["full_facts"], -row["after"]["tokens"], -row["median_ms"])
              for name, row in arms.items()}
    return [name for name, score in scores.items() if not any(
        values != score and all(right >= left for left, right in zip(score, values))
        for values in scores.values()
    )]


def offline(path):
    raw = json.loads(path.read_bytes())
    groups = defaultdict(list)
    for row in raw["rows"]:
        assert row["after"]["tokens"] <= row["budget"]
        assert row["after"]["bytes"] <= BYTE_LIMIT and row["before"]["windows"] <= CANDIDATE_LIMIT
        assert all(not value or row["before"]["covered"][fact]
                   for fact, value in row["after"]["covered"].items())
        groups[row["budget"], row["phase"], row["arm"]].append(row)
    summaries = {}
    for budget in raw["budgets"]:
        common = {arm: totals(groups[budget, "common", arm]) for arm in ARMS}
        integrated = dict(common)
        for arm in "FG":
            integrated[arm] = totals(groups[budget, "integrated", arm])
        first = {row["task"]: row for row in groups[budget, "common", "E"]}
        alternative = groups[budget, "packing", "E"]
        assert all(row["candidates_digest"] == first[row["task"]]["candidates_digest"] for row in alternative)
        summaries[budget] = {
            "same_candidates_E": {"individual": common["E"], "joint": totals(alternative)},
            "common_packer": common, "integrated": integrated, "local_frontier": frontier(integrated),
        }
    return {key: value for key, value in raw.items() if key != "rows"} | {
        "raw_sha256": digest(path), "summary": summaries,
        "rows": raw["rows"],
    }


def live(path, expected=None):
    manifest, *results = [json.loads(line) for line in path.read_bytes().splitlines()]
    if expected is not None:
        assert manifest["offline_digest"] == expected
    stats = {}
    public = []
    for row in results:
        facts = list(row["scores"].values())
        public.append({
            "task": row["task"], "arm": row["arm"], "status": row["status"],
            "correct": sum(x["correct"] for x in facts), "supported": sum(x["supported"] for x in facts),
            "unsupported_claims": sum(x["unsupported_claim"] for x in facts),
            "abstentions": sum(x["abstained"] for x in facts), "calls": row["calls"], "errors": row["errors"],
            "seconds": row["seconds"], "inferences": len(row["rounds"]),
            "input_tokens": sum(x["usage"]["input_tokens"] for x in row["rounds"]),
            "output_tokens": sum(x["usage"]["output_tokens"] for x in row["rounds"]),
            "cost_usd": str(sum(Decimal(x["cost_usd"]) for x in row["rounds"])),
        })
    for arm in ARMS:
        rows = [row for row in public if row["arm"] == arm]
        stats[arm] = {"trials": len(rows), "statuses": dict(Counter(row["status"] for row in rows)),
                      "complete": sum(row["supported"] == 4 for row in rows),
                      "invalid_references": sum(call["error"] for row in rows for call in row["calls"]),
                      "references_checked": sum(len(row["calls"]) for row in rows)}
        for key in ("correct", "supported", "unsupported_claims", "abstentions", "inferences",
                    "input_tokens", "output_tokens"):
            stats[arm][key] = sum(row[key] for row in rows)
        stats[arm]["usd"] = str(sum(Decimal(row["cost_usd"]) for row in rows))
        stats[arm]["median_seconds"] = round(median(row["seconds"] for row in rows), 4) if rows else None
    return {"raw_sha256": digest(path), "manifest": manifest, "rows": public,
            "completed": len(public), "by_arm": stats,
            "known_usd": results[-1]["cost_to_date_usd"] if results else None}


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--evidence-dir", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    base = args.evidence_dir
    synthetic = offline(base / "synthetic-final.json")
    erp = offline(base / "erpnext-final.json")
    result = {
        "baseline": "95b238c51d87d7435ee8f46ce170421df0849d21", "synthetic": synthetic, "erpnext": erp,
        "reader": live(base / "live-final.jsonl", synthetic["raw_sha256"]),
        "earlier": {"reader": live(base / "live.jsonl"),
                    "erpnext_sha256": digest(base / "erpnext.json"),
                    "synthetic_sha256": digest(base / "synthetic-1.json")},
        "identity": json.loads((base / "identity-final.json").read_bytes()),
        "identity_sha256": digest(base / "identity-final.json"),
    }
    with args.output.open("x", encoding="utf-8") as file:
        file.write(json.dumps(result, indent=2) + "\n")


if __name__ == "__main__":
    main()
