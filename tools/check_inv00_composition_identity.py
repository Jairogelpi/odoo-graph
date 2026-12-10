"""Measure separate semantic and occurrence identities across real ERPNext commits."""

import argparse
from collections import defaultdict
import hashlib
import json
from pathlib import Path
import subprocess
from time import perf_counter

from compare_public_graphs import TypedGraph
from inv00_retrieval import load_source
from migrate_inv00 import relation_id
from run_inv00_pilot import canonical_sha


OLD = "44d16fcf5e11b2a19fcb17a44df782cee697848a"
NEW = "c40c6db67087d1766d1e64bf8e650ee941076f9d"
DIRECTORIES = ("erpnext/stock", "erpnext/buying", "erpnext/controllers")


def git(repo, *args):
    return subprocess.check_output(["git", "-C", str(repo), *args])


def changed_sources(repo, source):
    old_source = dict(source)
    paths = git(repo, "diff", "--name-only", "-z", OLD, NEW, "--", *DIRECTORIES).decode().split("\0")
    changes = []
    for path in filter(None, paths):
        basename = path.rsplit("/", 1)[-1]
        if not path.endswith(".py") or basename.startswith("test_") or "tests" in path.split("/"):
            continue
        info = git(repo, "ls-tree", OLD, "--", path)
        if info:
            old_source[path] = git(repo, "show", f"{OLD}:{path}").decode("utf-8-sig").splitlines()
        else:
            old_source.pop(path, None)
        changes.append(path)
    return old_source, sorted(changes)


def record(source, rev):
    graph = TypedGraph(source)
    rows = defaultdict(list)
    physical = defaultdict(int)
    by_id = {}
    previous = set()
    for origin, edges in graph.edges.items():
        for target, path, line, kind in edges:
            if kind not in {"calls", "inherits"}:
                continue
            semantic = canonical_sha(["erpnext-public", origin, kind, target])
            by_id[semantic] = [origin, kind, target]
            loc = (path, line)
            physical[loc] += 1
            text = source[path][line - 1].strip()
            checksum = hashlib.sha256(text.encode("utf-8")).hexdigest()
            evidence = canonical_sha([rev, loc, physical[loc], checksum])
            rows[semantic].append({"location": loc, "id": evidence, "line_sha256": checksum})
            previous.add(relation_id("semantic", {"from": origin, "to": target,
                                                  "relation": kind, "evidence": f"{path}:L{line}"}))
    return rows, by_id, previous


def compare(old_source, new_source, changed):
    start = perf_counter()
    before, _, legacy_before = record(old_source, OLD)
    old_build = perf_counter() - start
    start = perf_counter()
    after, names, legacy_after = record(new_source, NEW)
    new_build = perf_counter() - start
    start = perf_counter()
    retained = before.keys() & after.keys()
    moves = []
    for key in sorted(retained):
        first = sorted((row["location"], row["line_sha256"]) for row in before[key])
        latest = sorted((row["location"], row["line_sha256"]) for row in after[key])
        if first != latest:
            moves.append({"relation": names[key], "before": before[key], "after": after[key],
                          "same_line_content": sorted(item[1] for item in first) == sorted(item[1] for item in latest)})
    before_ids = {row["id"] for entries in before.values() for row in entries}
    after_ids = {row["id"] for entries in after.values() for row in entries}
    diff_seconds = perf_counter() - start
    return {
        "old": OLD, "new": NEW, "old_files": len(old_source), "new_files": len(new_source),
        "changed_files": changed, "old_build_seconds": old_build, "new_build_seconds": new_build,
        "metadata_diff_seconds": diff_seconds, "full_refresh_seconds": new_build + diff_seconds,
        "semantic_retained": len(retained), "semantic_added": len(after.keys() - before.keys()),
        "semantic_removed": len(before.keys() - after.keys()), "old_evidence": len(before_ids),
        "new_evidence": len(after_ids), "versioned_evidence_retained": len(before_ids & after_ids),
        "legacy_retained": len(legacy_before & legacy_after), "legacy_removed": len(legacy_before - legacy_after),
        "legacy_added": len(legacy_after - legacy_before), "retained_with_evidence_change": moves,
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", required=True, type=Path)
    parser.add_argument("--repo", required=True, type=Path)
    parser.add_argument("--output", required=True, type=Path)
    args = parser.parse_args()
    source = load_source(args.corpus)
    for revision in (OLD, NEW):
        if git(args.repo, "rev-parse", revision).decode().strip() != revision:
            raise ValueError(f"Cannot identify ERPNext revision {revision}")
    old, changed = changed_sources(args.repo, source)
    result = compare(old, source, changed)
    with args.output.open("x", encoding="utf-8") as file:
        file.write(json.dumps(result, indent=2) + "\n")
    print(f"{len(changed)} changed files; {len(result['retained_with_evidence_change'])} retained relations with changed locations or content")


if __name__ == "__main__":
    main()
