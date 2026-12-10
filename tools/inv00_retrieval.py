"""Compare read-only ERPNext retrieval and test relation identity in isolation."""

import argparse
from collections import Counter, defaultdict
from heapq import heappop, heappush
import hashlib
from importlib.metadata import version
import json
from math import log
from pathlib import Path
from random import Random
import re
from time import perf_counter

from compare_public_graphs import TASKS, Hit, TypedGraph, includes, pack, terms
from migrate_inv00 import relation_id
from run_inv00_pilot import canonical_sha


SOURCE_SHA = "5d9f1b5f1c55644912dcf911b31b4f515e05f48238edd9e732a08dcb232b54be"
CANDIDATES = 120
QUERIES = 3
GRAPHIFY_VERSION = "0.9.129"
STOP = {"a", "an", "and", "for", "from", "in", "is", "of", "on", "the", "to", "with"}
LOCATOR = re.compile(r"(?:NODE (.+?) \[src=(.+?\.py) loc=L(\d+)|EDGE (.+?) at=(.+?\.py):L(\d+))\b")


def tokens(text):
    text = re.sub(r"(?<=[a-z0-9])(?=[A-Z])", " ", text)
    return re.findall(r"[a-z0-9]+", text.lower())


class LexicalIndex:
    """BM25 over overlapping source windows, with iterative identifier expansion."""

    def __init__(self, source):
        self.source = source
        self.windows = []
        self.postings = defaultdict(list)
        for path, lines in source.items():
            path_tokens = tokens(Path(path).stem)
            for start in range(0, len(lines), 8):
                counts = Counter(path_tokens * 2 + tokens("\n".join(lines[start:start + 17])))
                if not counts:
                    continue
                index = len(self.windows)
                self.windows.append((path, start + 6 if start + 6 <= len(lines) else len(lines), sum(counts.values())))
                for term, freq in counts.items():
                    self.postings[term].append((index, freq))
        self.average = sum(item[2] for item in self.windows) / len(self.windows)

    def rank(self, weights):
        scores = defaultdict(float)
        count = len(self.windows)
        for term, weight in sorted(weights.items()):
            posting = self.postings.get(term, [])
            inverse = log(1 + (count - len(posting) + 0.5) / (len(posting) + 0.5))
            for index, freq in posting:
                length = self.windows[index][2]
                scores[index] += weight * inverse * 2.2 * freq / (freq + 1.2 * (0.25 + 0.75 * length / self.average))
        return sorted(scores.items(), key=lambda pair: (-pair[1], pair[0]))

    def retrieve(self, task):
        query = terms(task["query"] + " " + task["focus"]) - STOP
        weights = dict.fromkeys(query, 1.0)
        ranked, read = {}, set()
        searches = 0
        for step in range(QUERIES):
            ranking = self.rank(weights)
            searches += 1
            if not ranking:
                break
            peak = ranking[0][1]
            for index, score in ranking[:CANDIDATES]:
                path, line, _ = self.windows[index]
                hit = Hit(path, line, "lexical window", score / peak - 0.05 * step)
                ranked[index] = max(ranked.get(index, hit), hit, key=lambda row: row.score)
            # Inspect the top windows that this query adds, then follow discriminative
            # identifier tokens from those source reads in the next search.
            if step + 1 == QUERIES:
                break
            new = [idx for idx, _ in ranking if idx not in read][:4]
            additions = Counter()
            for index in new:
                read.add(index)
                path, line, _ = self.windows[index]
                excerpt = "\n".join(self.source[path][max(0, line - 6):line + 11])
                ids = re.findall(r"\b([A-Za-z_]\w*)\s*\(", excerpt)
                additions.update(term for name in ids for term in terms(name) if term not in weights and term not in STOP)
            selected = sorted(additions, key=lambda term: (
                -additions[term] / max(1, len(self.postings.get(term, []))) ** 0.5, term,
            ))[:8]
            if not selected:
                break
            weights.update(dict.fromkeys(selected, 0.35))
        return list(ranked.values()), {"queries": searches, "feedback_reads": len(read)}


class ResidentGraphify:
    def __init__(self, path, corpus):
        if version("graphifyy") != GRAPHIFY_VERSION:
            raise ValueError(f"Expected graphifyy {GRAPHIFY_VERSION}")
        from graphify.serve import _query_graph_text, _read_graph

        self.graph = _read_graph(str(path))
        self.query = _query_graph_text
        self.corpus = corpus

    def retrieve(self, task):
        hits = []
        query = terms(task["query"]) - STOP
        for depth in range(1, QUERIES + 1):
            result = self.query(self.graph, task["query"], depth=depth, token_budget=2400,
                                seeds=[task["focus"]], seed_root=self.corpus)
            if "Start (given):" not in result.splitlines()[0]:
                raise ValueError(f"Graphify could not resolve the common starting symbol {task['focus']}")
            for match in LOCATOR.finditer(result):
                first, second = match.groups()[:3], match.groups()[3:]
                label, path, line = first if first[0] is not None else second
                score = 2 * len(query & terms(label)) + len(query & terms(path)) - 0.25 * depth
                hits.append(Hit(path.replace("\\", "/"), int(line), label, score))
        return hits, {"queries": QUERIES, "internal_token_budget_per_query": 2400}


def adaptive(graph, task, max_visits=CANDIDATES):
    query = terms(task["query"]) - STOP
    names = [name for name in graph.symbols if name.endswith("." + task["focus"])]
    if len(names) != 1:
        raise ValueError(f"Expected a single typed graph seed: {task['focus']}")
    focus = names[0]
    heap, hits = [(0.0, 0, focus)], []
    seen = set()
    files = Counter()
    max_depth = 0
    while heap and len(seen) < max_visits:
        _, depth, name = heappop(heap)
        if name in seen:
            continue
        seen.add(name)
        path, line = graph.symbols[name]
        files[path] += 1
        max_depth = max(depth, max_depth)
        score = 14 * (depth == 0) + 2 * len(terms(name) & query) - 0.35 * depth - 0.25 * files[path]
        hits.append(Hit(path, line, name, score))
        for target, path, line, relation in graph.edges[name]:
            matched = len(terms(target.rsplit(".", 1)[-1]) & query)
            score = 3 * matched + 0.65 * len(terms(path) & query) - 0.35 * depth
            score += (relation == "calls") - 0.25 * files[path]
            hits.append(Hit(path, line, target, score))
            if target not in seen and target in graph.symbols:
                target_path, _ = graph.symbols[target]
                priority = score + 1.25 * (target_path not in files) - 0.25 * depth
                heappush(heap, (-priority, depth + 1, target))
    return hits, {"queries": 1, "visited": len(seen), "deepest": max_depth,
                  "stop": "work_limit" if heap else "frontier_empty"}


def window(hit, source):
    return {"path": hit.path, "start": max(1, hit.line - 5), "stop": min(len(source[hit.path]), hit.line + 11)}


def bounded(hits, source):
    unique = {}
    for hit in sorted(hits, key=lambda row: (-row.score, row.path, row.line, row.label)):
        if hit.path in source and 1 <= hit.line <= len(source[hit.path]):
            excerpt = window(hit, source)
            unique.setdefault(tuple(excerpt.values()), hit)
        if len(unique) == CANDIDATES:
            break
    return list(unique.values())


def retrieval_score(excerpts, facts):
    anchors = sorted({tuple(anchor) for _, refs in facts.values() for anchor in refs})
    return {
        "windows": len(excerpts),
        "relevant_windows": sum(any(includes([item], [anchor]) for anchor in anchors) for item in excerpts),
        "anchors": len(anchors), "anchors_found": sum(includes(excerpts, [anchor]) for anchor in anchors),
        "facts_found": {name: includes(excerpts, refs) for name, (_, refs) in facts.items()},
    }


def load_source(corpus):
    files = sorted((corpus / "erpnext").rglob("*.py"))
    hashes, source = {}, {}
    for path in files:
        key = path.relative_to(corpus).as_posix()
        hashes[key] = hashlib.sha256(path.read_bytes()).hexdigest()
        source[key] = path.read_text(encoding="utf-8-sig").splitlines()
    if canonical_sha(hashes) != SOURCE_SHA:
        raise ValueError("ERPNext files do not match the fixed c1504d1 corpus")
    return source


def compare(corpus, cold_seconds):
    fixture = json.loads(TASKS.read_text(encoding="utf-8"))
    source = load_source(corpus)
    start = perf_counter()
    baseline = LexicalIndex(source)
    lexical_seconds = perf_counter() - start
    start = perf_counter()
    graphify = ResidentGraphify(corpus / "graphify-out" / "graph.json", corpus)
    graphify_seconds = perf_counter() - start
    start = perf_counter()
    typed = TypedGraph(source)
    typed_seconds = perf_counter() - start

    def fixed(task):
        hits, visits = typed.retrieve(task)
        return hits, {"queries": 1, "visited": visits, "max_depth": 3}

    arms = {"lexical": baseline.retrieve, "graphify": graphify.retrieve,
            "fixed": fixed, "adaptive": lambda task: adaptive(typed, task)}
    rng = Random(122001)
    rows = []
    for repeat in range(3):
        tasks = fixture["tasks"].copy()
        rng.shuffle(tasks)
        for task in tasks:
            order = list(arms)
            rng.shuffle(order)
            for name in order:
                start = perf_counter()
                hits, meta = arms[name](task)
                candidates = bounded(hits, source)
                excerpts = pack(candidates, source)
                elapsed = perf_counter() - start
                rows.append({
                    "task": task["id"], "arm": name, "repeat": repeat, "resident_seconds": round(elapsed, 6),
                    "before": retrieval_score([window(hit, source) for hit in candidates], task["facts"]),
                    "after": retrieval_score(excerpts, task["facts"]), "query": meta,
                    "context_bytes": sum(len(item["block"].encode("utf-8")) for item in excerpts),
                    "excerpts": [{key: value for key, value in item.items() if key != "block"} for item in excerpts],
                })
    return {
        "source_sha256": SOURCE_SHA, "fixture_sha256": canonical_sha(fixture), "revision": fixture["revision"],
        "graphify_version": GRAPHIFY_VERSION, "files": len(source), "resident_repeats": 3,
        "initialization_seconds": {"lexical": lexical_seconds, "graphify_extract": cold_seconds,
                                   "graphify_resident_load_and_import": graphify_seconds, "typed": typed_seconds},
        "candidate_cap": CANDIDATES, "query_cap": QUERIES, "trials": rows,
    }


def snapshot(source, revision):
    graph = TypedGraph(source)
    relations = defaultdict(list)
    physical_occurrences = Counter()
    previous = set()
    for origin, edges in graph.edges.items():
        for target, path, line, kind in edges:
            if kind != "calls":
                continue
            locator = f"{path}:L{line}"
            key = canonical_sha(["public-fixture", origin, kind, target])
            physical_occurrences[locator] += 1
            ordinal = physical_occurrences[locator]
            evidence = canonical_sha([revision, locator, ordinal, source[path][line - 1].strip()])
            relations[key].append(evidence)
            previous.add(relation_id("semantic", {"from": origin, "to": target,
                                                  "relation": kind, "evidence": locator}))
    return dict(relations), previous


def identity_experiment():
    actions = "fixture/actions.py"
    route = "fixture/entry.py"
    base = {
        actions: ["def post():", "    return None", "", "def queue():", "    return None"],
        route: ["from fixture.actions import post, queue", "def confirm():", "    return post()"],
    }
    original, legacy = snapshot(base, "r0")
    variants = [
        ("line_shift", ["", "# moved", *base[route]], 1, 0, 0, 1),
        ("different_destination", [*base[route][:2], "    return queue()"], 0, 1, 1, 1),
        ("duplicate_call", [*base[route][:2], "    post()", "    return post()"], 1, 0, 0, 2),
        ("duplicate_same_line", [*base[route][:2], "    return (post(), post())"], 1, 0, 0, 2),
        ("different_calls_same_line", [*base[route][:2], "    return (post(), queue())"], 1, 1, 0, 2),
        ("removed", [*base[route][:2], "    return None"], 0, 0, 1, 0),
        ("renamed_origin", [base[route][0], "def verify():", "    return post()"], 0, 1, 1, 1),
    ]
    results = []
    for mode, lines, shared, new, removed, occurrences in variants:
        fresh, old_ids = snapshot(base | {route: lines}, mode)
        row = {
            "change": mode, "retained": len(fresh.keys() & original.keys()),
            "added": len(fresh.keys() - original.keys()), "removed": len(original.keys() - fresh.keys()),
            "evidence_occurrences": sum(map(len, fresh.values())),
            "unique_evidence_ids": len({item for items in fresh.values() for item in items}),
            "prior_formula_retained": len(old_ids & legacy),
            "evidence_ids_retained": len({item for items in fresh.values() for item in items}
                                         & {item for items in original.values() for item in items}),
        }
        assert (row["retained"], row["added"], row["removed"], row["evidence_occurrences"]) == (
            shared, new, removed, occurrences,
        )
        assert row["unique_evidence_ids"] == occurrences
        results.append(row)
    assert results[0]["prior_formula_retained"] == 0
    return results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--corpus", type=Path)
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    result = {"identity": identity_experiment()}
    if args.corpus:
        corpus = args.corpus.resolve()
        cold = float((corpus / "graphify-cold-seconds.txt").read_text(encoding="utf-8-sig"))
        result["retrieval"] = compare(corpus, cold)
    output = json.dumps(result, indent=2) + "\n"
    if args.output:
        with args.output.open("x", encoding="utf-8") as file:
            file.write(output)
    else:
        print(output, end="")


if __name__ == "__main__":
    main()
