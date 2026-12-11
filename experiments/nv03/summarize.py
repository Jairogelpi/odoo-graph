"""Summarize a complete pilot run without publishing the private oracle or transcripts."""

import argparse
from collections import Counter
from decimal import Decimal
import json
from math import ceil
from pathlib import Path
from statistics import median


def load(path):
    return json.loads(path.read_text(encoding="utf-8"))


def usage(calls):
    times = sorted(call["seconds"] for call in calls)
    return {"calls": len(calls), "input_tokens": sum(call["usage"]["input_tokens"] for call in calls),
            "cached_input_tokens": sum(call["usage"]["cached_input_tokens"] for call in calls),
            "output_tokens": sum(call["usage"]["output_tokens"] for call in calls),
            "usd_equivalent": str(sum(Decimal(call["usd_estimate"]) for call in calls)),
            "call_seconds_p50": round(median(times), 3), "call_seconds_p95": round(times[ceil(0.95 * len(times)) - 1], 3)}


def summarize(folder):
    manifest = load(folder / "manifest.json")
    rows = [load(folder / f"P{i:02}-{rep}.json") for i in range(1, 19)
            for rep in range(1, manifest["repetitions"] + 1)]
    arms = {}
    flat = []
    for arm in "ABCD":
        counts = Counter()
        failures = Counter()
        decisions = Counter()
        calls = []
        latencies = []
        for row in rows:
            path = row["arms"][arm]
            assert arm == "A" or path[0] == "B0"
            first = row["calls"][path[0]]["evaluation"]
            final = row["calls"][path[-1]]["evaluation"]
            answerable = row["expected_class"] == "contract"
            counts["primary_trials"] += 1
            counts["answerable"] += answerable
            counts["first_useful"] += first["success"]
            counts["final_useful"] += final["success"]
            counts["first_semantic"] += answerable and first["success"]
            counts["final_semantic"] += answerable and final["success"]
            counts["first_compiled_answerable"] += answerable and first["compiled"]
            counts["final_compiled_answerable"] += answerable and final["compiled"]
            counts["first_compiled_all"] += first["compiled"]
            counts["final_compiled_all"] += final["compiled"]
            counts["first_contracts_proposed"] += first["decision"] == "contract"
            counts["final_contracts_proposed"] += final["decision"] == "contract"
            counts["intent_grain_and_scope"] += bool(final.get("intent"))
            counts["model_selection"] += bool(final.get("model_selection"))
            counts["field_selection"] += bool(final.get("field_selection"))
            counts["false_abstentions"] += answerable and final["decision"] in {"insufficient", "unsupported", "denied"}
            counts["false_contracts"] += not answerable and final["decision"] == "contract"
            counts["clarifications"] += final["decision"] == "clarify"
            counts["correct_clarifications"] += final["decision"] == "clarify" and final["success"]
            is_abstention = final["decision"] in {"unsupported", "denied", "insufficient"}
            counts["abstentions"] += is_abstention
            counts["correct_abstentions"] += is_abstention and final["success"]
            counts["repairs"] += len(path) - 1
            counts["compile_recoveries"] += not first["compiled"] and final["compiled"]
            counts["semantic_recoveries"] += answerable and not first["success"] and final["success"]
            counts["access_attempts"] += sum(bool(row["calls"][key]["evaluation"].get("access_attempts")) for key in path)
            counts["compiler_blocks"] += sum(bool(row["calls"][key]["evaluation"].get("access_blocked")) for key in path)
            counts["harness_blocks"] += sum(bool(row["calls"][key]["evaluation"].get("access_gate_blocked")) for key in path)
            decisions[f"{row['expected_class']} → {final['decision']}"] += 1
            if final["cause"]:
                failures[f"{row['expected_class']}:{final['cause']}"] += 1
            calls.extend(row["calls"][key] for key in path)
            latencies.append(sum(row["calls"][key]["seconds"] for key in path))
            follow = row["calls"].get(row["followups"].get(arm))
            if follow:
                counts["clarification_followups"] += 1
                counts["successful_followups"] += follow["evaluation"]["success"]
            flat.append({"case": row["case"], "repetition": row["repetition"], "arm": arm,
                         "expected_class": row["expected_class"], "first": first["decision"], "final": final["decision"],
                         "first_success": first["success"], "final_success": final["success"],
                         "first_compiled": first["compiled"], "final_compiled": final["compiled"],
                         "cause": final["cause"], "primary_call_ids": path,
                         "followup_success": follow["evaluation"]["success"] if follow else None})
        arms[arm] = {"counts": dict(counts), "failures": dict(failures), "decisions": dict(decisions),
                     "primary_usage": usage(calls), "trial_seconds_p50": round(median(latencies), 3),
                     "trial_seconds_p95": round(sorted(latencies)[ceil(0.95 * len(latencies)) - 1], 3)}
    distinct = [call for row in rows for call in row["calls"].values()]
    measurements = [{"case": row["case"], "repetition": row["repetition"], "call_id": key,
                     "decision": call["evaluation"]["decision"], "success": call["evaluation"]["success"],
                     "compiled": call["evaluation"]["compiled"], "cause": call["evaluation"]["cause"],
                     "seconds": round(call["seconds"], 3), "usage": call["usage"],
                     "usd_equivalent": call["usd_estimate"]}
                    for row in rows for key, call in row["calls"].items()]
    return {"manifest": manifest, "arms": arms, "measured_distinct_usage_including_followups": usage(distinct),
            "individual_outcomes": flat, "measured_calls": measurements}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("run", type=Path)
    args = parser.parse_args()
    print(json.dumps(summarize(args.run), ensure_ascii=False, indent=2))
