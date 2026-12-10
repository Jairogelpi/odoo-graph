"""Build a read-only graph projection with stable relation IDs and execution links."""

import argparse
import hashlib
import json
from pathlib import Path

from verify_inv00 import INV, ROOT, json_file, require, unique_ids


VERSION = "inv00.graph_projection.v1"


def relation_id(graph, edge):
    evidence = edge["evidence"]
    if isinstance(evidence, dict):
        source = (evidence["kind"], evidence["at"])
    else:
        source = ("artifact", evidence)
    key = [graph, edge["from"], edge.get("relation", edge.get("type")), edge["to"], source]
    canonical = json.dumps(key, ensure_ascii=False, separators=(",", ":")).encode("utf-8")
    return "rel:" + hashlib.sha256(canonical).hexdigest()


def attach_ids(family, edges):
    result = []
    for edge in edges:
        identity = relation_id(family, edge)
        require("id" not in edge or edge["id"] == identity, f"Unexpected relation ID in {family}")
        result.append(dict(edge, id=identity))
    unique_ids(result, "id", f"{family} relations")
    return result


def validate_crosswalk(semantic, dynamic, crosswalk):
    require(crosswalk.get("schema") == "inv00.cross_graph.v1", "Unsupported cross-graph schema")
    semantic_nodes = {n["id"]: n for n in semantic["nodes"]}
    dynamic_cases = {case["id"]: case for case in dynamic["cases"]}
    require(unique_ids(crosswalk["cases"], "dynamic", "crosswalk") == set(dynamic_cases),
            "Dynamic case is missing or duplicated in crosswalk")
    for row in crosswalk["cases"]:
        linked = row["semantic_execution"]
        if linked is not None:
            require(linked in semantic_nodes and semantic_nodes[linked]["type"] == "execution",
                    f"Invalid semantic execution for {row['dynamic']}")
        concepts = row["semantic_concepts"]
        require(set(concepts) <= semantic_nodes.keys() and len(concepts) == len(set(concepts)),
                f"Invalid or duplicate semantic concepts in {row['dynamic']}")
    return dynamic_cases


def projection(semantic, dynamic, crosswalk):
    dynamic_cases = validate_crosswalk(semantic, dynamic, crosswalk)
    executions = []
    correlations = []
    for row in crosswalk["cases"]:
        case = dynamic_cases[row["dynamic"]]
        execution = row["semantic_execution"] or f"execution:dynamic:{case['id']}"
        origin = "semantic_trace" if row["semantic_execution"] else "dynamic_trace_projection"
        executions.append({
            "id": execution,
            "dynamic_case": case["id"],
            "origin": origin,
            "database": case["database"],
            "family": case["family"],
            "evidence": case["evidence"],
            "evidence_base": "dynamic",
            "steps": case["path"],
        })
        for concept in row["semantic_concepts"]:
            correlations.append({
                "from": execution, "to": concept, "relation": "has_cataloged_concept",
                "evidence": f"closure/cross-graph.json#cases/{case['id']}",
                "status": "concept_reference",
            })
    unique_ids(executions, "id", "execution projection")
    return {
        "schema": VERSION,
        "semantic": {**semantic, "edges": attach_ids("semantic", semantic["edges"])},
        "dynamic": {**dynamic, "edges": attach_ids("dynamic", dynamic["edges"])},
        "executions": executions,
        "concept_relations": attach_ids("cross-graph", correlations),
    }


def summarize(result):
    return {
        "schema": result["schema"],
        "semantic_relations": len(result["semantic"]["edges"]),
        "dynamic_relations": len(result["dynamic"]["edges"]),
        "correlated_cases": len(result["executions"]),
        "concept_relations": len(result["concept_relations"]),
        "existing_semantic_executions": sum(row["origin"] == "semantic_trace" for row in result["executions"]),
        "projected_from_dynamic_trace": sum(
            row["origin"] == "dynamic_trace_projection" for row in result["executions"]
        ),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output", type=Path, help="New projection path outside the repository")
    args = parser.parse_args()
    base = ROOT / INV
    result = projection(json_file(base / "semantic/graph.json"), json_file(base / "dynamic/execution-graph.json"),
                        json_file(base / "closure/cross-graph.json"))
    if args.output:
        target = args.output.resolve()
        require(not target.is_relative_to(ROOT.resolve()), "Write derived snapshots outside the repository")
        with target.open("x", encoding="utf-8") as file:
            json.dump(result, file, ensure_ascii=False, indent=2)
            file.write("\n")
    print(json.dumps(summarize(result), indent=2))


if __name__ == "__main__":
    main()
