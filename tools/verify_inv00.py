"""Verify INV-00 artifacts offline. Does not connect to Odoo or modify the checkout."""

import argparse
from collections import Counter
import gzip
import hashlib
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
import tempfile
from urllib.parse import unquote


ROOT = Path(__file__).resolve().parents[1]
INV = Path("specs/001-mapa-agentes-odoo")
MAX_BYTES = 64 * 1024 * 1024
DIMENSIONS = {"observar", "extender", "modificar", "interceptar", "bloquear"}
PRESERVE = "337e38d597d93b6436937ae02c7b0562ced09d8e"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def read(path):
    opener = gzip.open if path.suffix == ".gz" else open
    with opener(path, "rb") as stream:
        raw = stream.read(MAX_BYTES + 1)
    require(len(raw) <= MAX_BYTES, f"Size limit exceeded: {path.name}")
    return raw.decode("utf-8-sig")


def unique_keys(pairs):
    result = {}
    for key, value in pairs:
        require(key not in result, "Duplicate JSON object key")
        result[key] = value
    return result


def json_file(path):
    return json.loads(read(path), object_pairs_hook=unique_keys)


def jsonl_file(path):
    return [json.loads(line, object_pairs_hook=unique_keys) for line in read(path).splitlines()]


def unique_ids(rows, field, context):
    values = [row[field] for row in rows]
    require(len(values) == len(set(values)) and all(values), f"Invalid or duplicate IDs in {context}")
    return set(values)


def slug(heading):
    return re.sub(r"\s", "-", re.sub(r"[^\w -]", "", heading.strip().lower()))


def anchor_exists(path, anchor):
    headings = re.findall(r"^#{1,6}\s+(.+)$", read(path), re.M)
    counts = Counter()
    for heading in headings:
        base = slug(heading)
        suffix = counts[base]
        counts[base] += 1
        if anchor == (f"{base}-{suffix}" if suffix else base):
            return True
    return False


def local_path(root, directory, label):
    path = (directory / unquote(label)).resolve()
    require(path.is_relative_to(root.resolve()) and path.is_file(), f"Unresolved local path: {label}")
    return path


class EvidenceResolver:
    """Resolve the legacy selectors used by the frozen graphs."""

    def __init__(self, base):
        self.base = base
        self.cache = {}

    def load(self, path):
        if path not in self.cache:
            if path.name == "addons.jsonl":
                self.cache[path] = {row["addon"]: row for row in jsonl_file(path)}
            else:
                self.cache[path] = json_file(path)
        return self.cache[path]

    def check(self, directory, reference):
        label, _, fragment = reference.partition("#")
        path = local_path(self.base, directory, label)
        if not fragment:
            return
        if path.suffix == ".md":
            require(anchor_exists(path, unquote(fragment)), f"Invalid Markdown anchor: {label}#{fragment}")
            return
        document = self.load(path)
        try:
            self.select(path.name, document, fragment)
        except (KeyError, StopIteration, IndexError, TypeError, ValueError) as error:
            raise ValueError(f"Unresolved evidence selector {reference}") from error

    @staticmethod
    def select(filename, document, fragment):
        if fragment.startswith("/"):
            result = document
            for segment in fragment[1:].split("/"):
                key = segment.replace("~1", "/").replace("~0", "~")
                result = result[int(key)] if isinstance(result, list) else result[key]
            return result
        if filename == "addons.jsonl":
            addon, separator, field = fragment.partition(".manifest.")
            entry = document[addon]
            return entry["manifest"][field] if separator else entry
        if filename == "registry-contracts.json.gz":
            model, separator, field = fragment.partition(".relations.")
            if separator:
                return document["models"][model]["relations"][field]
            if model in document["models"]:
                return document["models"][model]
            return next(row for row in document["routes"] if row["endpoint"] == fragment)
        if filename == "browser-registry.json":
            _, context, *tail = fragment.split("/", 2)
            entry = document["contexts"][context]
            if not tail:
                return entry
            key = tail[0]
            return next(row for category, records in entry["categories"].items()
                        for row in records if key == f"{category}/{row['key']}")
        if filename == "configuration.json":
            collection, key = fragment.split("/", 1)
            rows = document[collection]
            if collection == "model_access":
                model, identifier = key.rsplit("/", 1)
                return next(row for row in rows[model] if str(row["id"]) == identifier)
            identifier, separator, field = key.partition(".")
            row = rows[identifier] if isinstance(rows, dict) else next(
                item for item in rows if str(item["id"]) == identifier
            )
            return row[field] if separator else row
        if filename == "cross-graph.json" and fragment.startswith("cases/"):
            return next(row for row in document["cases"] if row["dynamic"] == fragment.removeprefix("cases/"))
        if fragment.startswith(("tools/", "cases/")):
            collection, key = fragment.split("/", 1)
            identifier, separator, field = key.partition(".")
            id_field = "case" if collection == "cases" else "id"
            row = next(item for item in document[collection] if str(item[id_field]) == identifier)
            return row[field] if separator else row
        return document[fragment]


def check_graph(base, family, filename, resolver):
    directory = base / family
    graph = json_file(directory / filename)
    node_ids = unique_ids(graph["nodes"], "id", family)
    nodes = {node["id"]: node for node in graph["nodes"]}
    dynamic = family == "dynamic"
    relation_keys = set()
    references = set()
    for node in graph["nodes"]:
        evidence = node["evidence"]
        refs = [evidence] if dynamic else [fact["at"] for fact in evidence]
        require(refs and all(refs), f"No usable evidence for node {node['id']}")
        references.update(refs)
        require(dynamic or node.get("version"), f"Missing node version: {node['id']}")
    for edge in graph["edges"]:
        source, target = edge["from"], edge["to"]
        require(source in node_ids and target in node_ids, f"Dangling edge in {family}")
        fact = edge["evidence"]
        reference = fact if dynamic else fact["at"]
        references.add(reference)
        provenance = None if dynamic else fact["kind"]
        identity = (source, edge.get("relation", edge.get("type")), target, provenance, reference)
        require(identity not in relation_keys, f"Duplicate provenance-aware relation in {family}: {source}")
        relation_keys.add(identity)
        if edge.get("type") == "same_tool_call":
            call_id = nodes[source]["observed"].get("call_id")
            require(call_id is not None and call_id == nodes[target]["observed"].get("call_id"),
                    "Inconsistent call correlation")
    if dynamic:
        unique_ids(graph["cases"], "id", "execution cases")
        steps = set()
        sequence = {(edge["from"], edge["to"]) for edge in graph["edges"] if edge["type"] == "followed_by"}
        for case in graph["cases"]:
            references.add(case["evidence"])
            path = case["path"]
            require(path and set(path) <= node_ids and not set(path) & steps, f"Invalid path: {case['id']}")
            steps.update(path)
            for order, step in enumerate(path, 1):
                require(nodes[step]["case"] == case["id"] and nodes[step]["order"] == order,
                        f"Incorrect order or case: {step}")
            require(all(pair in sequence for pair in zip(path, path[1:])), f"Discontinuous path: {case['id']}")
        require(steps == node_ids, "Unassigned dynamic nodes")
    for reference in sorted(references):
        resolver.check(directory, reference)
    return graph, len(references)


def check_catalog(base):
    research = read(base / "research.md")
    evidence = re.findall(r"^\| (E\d+) \|", research, re.M)
    require(len(evidence) == len(set(evidence)), "Duplicate evidence IDs")
    require({f"E{i}" for i in range(1, 35)} <= set(evidence), "Frozen evidence ID removed")
    catalog = json_file(base / "integration/catalog.json")["points"]
    audited = json_file(base / "audit/capacities.json")
    points = unique_ids(catalog, "id", "integration catalog")
    require({f"PI-{i:02}" for i in range(1, 25)} <= points, "Frozen integration point removed")
    require(points == unique_ids(audited["points"], "point", "audited catalog"), "Catalog and audit differ")
    counts = Counter()
    for row in catalog:
        require(set(row["capabilities"]) == DIMENSIONS, f"Invalid catalog dimensions in {row['id']}")
    for row in audited["points"]:
        require(set(row["dimensions"]) == DIMENSIONS, f"Invalid audit dimensions in {row['point']}")
        for assessment in row["dimensions"].values():
            require(assessment["references"] and set(assessment["references"]) <= set(evidence),
                    f"Missing or unknown evidence in {row['point']}")
            require(assessment["assessment"], f"Missing assessment in {row['point']}")
            if assessment["evidence_type"] in {"sin_prueba", "inferencia"}:
                require(assessment["evidence_role"] == "contexto_o_limite", "Unsupported capacity promoted")
            counts[assessment["evidence_type"]] += 1
    require(counts == audited["counts"], "Capability count drift")
    tasks = re.findall(r"^- \[[ x]\] (T\d+) ", read(base / "tasks.md"), re.M)
    require(len(tasks) == len(set(tasks)), "Duplicate task IDs")
    require({f"T{i:03}" for i in range(1, 48)} <= set(tasks), "Frozen task ID removed")
    return len(points), sum(counts.values()), len(evidence)


def check_closure(base, semantic, dynamic):
    cross = json_file(base / "closure/cross-graph.json")["cases"]
    require(unique_ids(cross, "dynamic", "cross-graph index") == {case["id"] for case in dynamic["cases"]},
            "Cross-graph case coverage drift")
    nodes = {node["id"]: node for node in semantic["nodes"]}
    for row in cross:
        require(set(row["semantic_concepts"]) <= nodes.keys(), f"Unknown semantic concept in {row['dynamic']}")
        if row["semantic_execution"]:
            require(nodes[row["semantic_execution"]]["type"] == "execution", "Invalid semantic execution link")
    decisions = json_file(base / "closure/viability.json")
    audited = json_file(base / "audit/capacities.json")["points"]
    require(unique_ids(decisions["points"], "point", "viability") == {row["point"] for row in audited},
            "Viability case coverage drift")
    counts = Counter()
    assessments = {row["point"]: row["dimensions"] for row in audited}
    for row in decisions["points"]:
        require(set(row["dimensions"]) == DIMENSIONS, f"Missing viability dimensions: {row['point']}")
        for dimension, decision in row["dimensions"].items():
            assessment = assessments[row["point"]][dimension]
            require(decision["basis"] == assessment["evidence_type"] and decision["evidence"] == assessment["references"],
                    f"Decision and audit differ: {row['point']} {dimension}")
            if decision["decision"] == "GO":
                require(dimension == "observar" and decision["basis"] == "dinamica",
                        "GO exceeds verified scope")
            require(decision["decision"] in {"GO", "CONDITIONAL GO", "NO-GO"},
                    f"Unknown decision: {row['point']} {dimension}")
            counts[decision["decision"]] += 1
    require(counts == decisions["counts"], "Viability count drift")
    experiment = json_file(base / "closure/preview-conflict.json")
    unguarded, guarded = experiment["observations"]
    require(unguarded["approval_result"] == "Success" and unguarded["after"] != unguarded["intervening_value"],
            "ID-only preview case lost evidence of the intervening overwrite")
    require(guarded["approval_result"] == "no matching records" and guarded["after"] == guarded["intervening_value"],
            "Value-guarded preview case lost evidence of preservation")
    require(experiment["fixture_records_remaining"] == 0 and experiment["provider_calls"] == 0 and
            all(item["verified_query_in_separate_connection"] for item in (unguarded, guarded)),
            "Preview experiment lost its isolation or cleanup evidence")
    return counts


def check_report_links(base):
    for folder in ("audit", "closure", "pilot"):
        for document in (base / folder).glob("*.md"):
            for link in re.findall(r"\[[^\]\n]+\]\(([^)]+)\)", read(document)):
                if re.match(r"\w+:", link):
                    continue
                label, _, fragment = link.partition("#")
                path = local_path(ROOT, document.parent, label) if label else document
                if fragment and path.suffix == ".md":
                    require(anchor_exists(path, unquote(fragment)), f"Invalid report anchor: {link}")


def check_public_files():
    files = subprocess.check_output(
        ["git", "ls-files", "-c", "-o", "--exclude-standard", "-z"], cwd=ROOT,
    ).decode("utf-8").split("\0")
    rules = {
        "common-secret": re.compile(
            r"(?:sk-ant-(?:api|usr)[A-Za-z0-9_-]{18,}|gh[pousr]_[A-Za-z0-9_]{20,}|"
            r"github_pat_[A-Za-z0-9_]{20,}|AKIA[A-Z0-9]{16}|-----BEGIN [^\n]{0,40}"
            r"PRIVATE KEY-----)"
        ),
        "temporary-access": re.compile("temp_access_token" + r"=[^\s \"<>]+"),
        "private-build-host": re.compile(r"[a-zA-Z0-9.-]+\.dev\.odoo\.com"),
        "credential-url": re.compile(r"(?:postgres(?:ql)?|https?)://[^/\s:]+:[^@/\s]+@"),
    }
    checked = 0
    for name in sorted(set(files) - {""}):
        path = local_path(ROOT, ROOT, name)
        require(path.suffix.lower() not in {".dump", ".bak", ".zip", ".7z", ".tar", ".exe"},
                f"Unreviewed archive or binary: {name}")
        data = read(path)
        for label, rule in rules.items():
            require(not rule.search(data), f"Publication scanner: {label} in {name}")
        if path.name.endswith((".json", ".json.gz")):
            json_file(path)
        elif path.name.endswith((".jsonl", ".jsonl.gz")):
            jsonl_file(path)
        checked += 1
    return checked


def rebuild(base, expected):
    with tempfile.TemporaryDirectory(prefix="inv00-check-") as directory:
        copy = Path(directory) / "inv00"
        shutil.copytree(base, copy)
        for family, script, filename, graph in expected:
            subprocess.run([sys.executable, str(copy / family / script), "build"],
                           capture_output=True, check=True, timeout=60)
            rebuilt_path = copy / family / filename
            require(json_file(rebuilt_path) == graph, f"JSON reproduction drift in {family}")
            yield family, hashlib.sha256(rebuilt_path.read_bytes()).hexdigest()


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--publication", action="store_true", help="Enforce recorded redistribution clearance")
    args = parser.parse_args()
    base = ROOT / INV
    if args.publication:
        manifest = json_file(base / "closure/publication-review.json")
        outstanding = [row["id"] for row in manifest["groups"]
                       if row["status"] != "cleared" or not row.get("authorization_reference")]
        require(not outstanding, "Redistribution clearance pending for " + ", ".join(outstanding))
        return
    scanned = check_public_files()
    resolver = EvidenceResolver(base)
    semantic, count_s = check_graph(base, "semantic", "graph.json", resolver)
    dynamic, count_d = check_graph(base, "dynamic", "execution-graph.json", resolver)
    points, dimensions, evidence = check_catalog(base)
    decisions = check_closure(base, semantic, dynamic)
    check_report_links(base)
    outputs = dict(rebuild(base, [
        ("semantic", "graph.py", "graph.json", semantic),
        ("dynamic", "execution_graph.py", "execution-graph.json", dynamic),
    ]))
    print(json.dumps({"reference": PRESERVE, "python": sys.version.split()[0], "scanned_files": scanned,
                      "integration_points": points, "dimensions": dimensions, "evidence_ids": evidence,
                      "checked_selectors": count_s + count_d, "viability": decisions,
                      "rebuilt_sha256": outputs}, indent=2))


if __name__ == "__main__":
    try:
        main()
    except (ValueError, KeyError, OSError, subprocess.SubprocessError) as error:
        sys.exit(f"INV-00 integrity: {error}")
