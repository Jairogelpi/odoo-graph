"""Oracle-free retrieval and context selection for INV-00.11.03."""

from collections import defaultdict
from dataclasses import dataclass
from time import perf_counter

from compare_public_graphs import Hit, TypedGraph, terms
from inv00_retrieval import LexicalIndex, ResidentGraphify, adaptive, bounded, window
from run_inv00_pilot import canonical_sha


ARMS = "ABCDEFG"
TOKEN_BUDGETS = (360, 720)
CANDIDATE_LIMIT = 96
BYTE_LIMIT = 4800
WINDOW_LIMIT = 9
KINDS = {
    "method": {"method", "function", "calls", "entry", "service"},
    "tool": {"tool", "register", "registry", "binding"},
    "permission": {"permission", "role", "group", "company", "policy", "authorized", "approval"},
    "version": {"version", "revision", "release", "legacy", "stale", "v1", "v2"},
    "effect": {"effect", "commit", "commits", "write", "writes", "ledger", "persist", "cancellation", "delivery"},
    "observation": {"receipt", "observed", "acceptance", "authenticated", "proved", "evidence"},
}


def facets(value):
    vocabulary = terms(value)
    return {name for name, words in KINDS.items() if words & vocabulary}


@dataclass(frozen=True)
class Query:
    text: str
    focus: str

    def input(self):
        return {"query": self.text, "focus": self.focus}


@dataclass(frozen=True)
class Evidence:
    ref: str
    path: str
    start: int
    stop: int
    text: str
    kinds: frozenset

    def locator(self):
        return {"ref": self.ref, "path": self.path, "start": self.start, "stop": self.stop}

    def block(self):
        return f"[{self.ref}] {self.path}:{self.start}-{self.stop}\n{self.text}\n"


class Sources:
    def __init__(self, source, revision):
        self.source = source
        self.revision = revision
        self.index = {}
        self.locations = {}

    def at(self, path, line):
        if not 1 <= line <= len(self.source[path]):
            raise ValueError(f"Invalid source line {path}:{line}")
        location = window(Hit(path, line, "", 0), self.source)
        start, stop = location["start"], location["stop"]
        locator = (path, start, stop)
        if locator not in self.locations:
            lines = self.source[path][start - 1:stop]
            text = "\n".join(lines)
            usable = "\n".join(row for row in lines if not row.lstrip().startswith(("from ", "import ")))
            ref = "E" + canonical_sha([self.revision, locator, text])[:16]
            item = Evidence(ref, path, start, stop, text, frozenset(facets(usable)))
            if self.index.setdefault(ref, item) != item:
                raise ValueError("Evidence ID collision")
            self.locations[locator] = item
        return self.locations[locator]

    def resolve(self, ref, allowed):
        if not isinstance(ref, str) or ref not in allowed or ref not in self.index:
            raise ValueError("Unknown evidence ID for this request")
        return self.index[ref].locator() | {"revision": self.revision}


def merge(*lists, cap=CANDIDATE_LIMIT):
    scores = defaultdict(float)
    for items in lists:
        for rank, item in enumerate(dict.fromkeys(items), 1):
            scores[item] += 1 / (25 + rank)
    return sorted(scores, key=lambda item: (-scores[item], item.path, item.start, item.stop))[:cap]


def overlap(left, right):
    if left.path != right.path:
        return 0
    return max(0, min(left.stop, right.stop) - max(left.start, right.start) + 1)


def render(items):
    return "\n".join(item.block() for item in items)


def costs(items, count):
    text = render(items)
    return count(text), len(text.encode("utf-8"))


def independent(candidates, budget, count):
    selected = []
    for item in candidates:
        if len(selected) == WINDOW_LIMIT:
            break
        token_count, size = costs([*selected, item], count)
        if token_count <= budget and size <= BYTE_LIMIT:
            selected.append(item)
    return selected


class EvidenceLinks:
    def __init__(self, graph, sources):
        self.graph = graph
        self.sources = sources
        self.locations = defaultdict(list)
        self.symbols = {name: sources.at(path, line) for name, (path, line) in graph.symbols.items()}
        for edges in graph.edges.values():
            for target, path, line, relation in edges:
                if relation not in {"calls", "inherits"} or target not in self.symbols:
                    continue
                origin = sources.at(path, line)
                destination = self.symbols[target]
                self.locations[origin.path].append((line, destination))
                target_line = graph.symbols[target][1]
                self.locations[destination.path].append((target_line, origin))

    def neighbors(self, item):
        linked = {destination for line, destination in self.locations.get(item.path, ())
                  if destination != item and item.start <= line <= item.stop}
        return sorted(linked, key=lambda hit: (hit.path, hit.start, hit.stop))

    def connected(self, left, right, links):
        return (left, right) in links or (right, left) in links


def joint(candidates, query, links, budget, count):
    ranks = {item: index for index, item in enumerate(candidates)}
    remaining = set(ranks)
    pairs = {(item, other) for item in candidates for other in links.neighbors(item) if other in ranks}
    requested = facets(query.text)
    selected = []
    selected_kinds = set()
    single_costs = {item: count(item.block()) for item in candidates}

    def utility(group):
        new_kinds = set().union(*(item.kinds for item in group))
        diversity = len({item.path for item in group} - {item.path for item in selected})
        redundancy = sum(overlap(item, prior) for item in group for prior in selected)
        if len(group) > 1:
            redundancy += overlap(*group)
        connected = sum(links.connected(item, prior, pairs) for item in group for prior in selected)
        priority = sum(1 / (1 + ranks[item] / 18) for item in group)
        gain = priority + 0.8*len(requested & new_kinds - selected_kinds) + 0.35*diversity
        gain += 0.9*(len(group) > 1) + 0.15*min(connected, 3) - 0.075*redundancy
        return gain / max(30, sum(single_costs[item] for item in group)) ** 0.65

    while remaining and len(selected) < WINDOW_LIMIT:
        groups = [(item,) for item in remaining]
        if len(selected) + 2 <= WINDOW_LIMIT:
            groups += [tuple(sorted((a, b), key=ranks.get)) for a, b in pairs if a in remaining and b in remaining]
        changed = False
        for group in sorted(set(groups), key=lambda items: (-utility(items), tuple(ranks[item] for item in items))):
            if utility(group) <= 0:
                break
            token_count, size = costs([*selected, *group], count)
            if token_count <= budget and size <= BYTE_LIMIT:
                selected.extend(group)
                remaining.difference_update(group)
                selected_kinds.update(kind for item in group for kind in item.kinds)
                changed = True
                break
        if not changed:
            break
    return selected


def backlog(query, selected):
    seen = {kind for item in selected for kind in item.kinds}
    return sorted(facets(query.text) - seen)


class Retrieval:
    def __init__(self, source, revision, corpus):
        self.sources = Sources(source, revision)
        self.setup = {}
        start = perf_counter()
        self.lexical = LexicalIndex(source)
        self.setup["lexical"] = perf_counter() - start
        start = perf_counter()
        self.generic = ResidentGraphify(corpus / "graphify-out" / "graph.json", corpus)
        self.setup["graphify_load"] = perf_counter() - start
        start = perf_counter()
        self.typed = TypedGraph(source)
        self.links = EvidenceLinks(self.typed, self.sources)
        self.setup["typed_and_navigation"] = perf_counter() - start
        self.setup["graphify_build"] = float((corpus / "graphify-cold-seconds.txt").read_text(encoding="utf-8-sig"))

    def items(self, hits):
        return [self.sources.at(hit.path, hit.line) for hit in bounded(hits, self.sources.source)[:CANDIDATE_LIMIT]]

    def stages(self, query, count):
        prepared = query.input()
        all_arms, elapsed, work = {}, {}, {}
        methods = {
            "A": lambda: self.lexical.retrieve(prepared),
            "B": lambda: self.generic.retrieve(prepared),
            "C": lambda: self.typed.retrieve(prepared),
            "D": lambda: adaptive(self.typed, prepared),
        }
        for arm, retrieve in methods.items():
            start = perf_counter()
            hits, work[arm] = retrieve()
            all_arms[arm] = self.items(hits)
            elapsed[arm] = perf_counter() - start
        start = perf_counter()
        all_arms["E"] = merge(all_arms["A"], all_arms["C"])
        work["E"] = {"fused": ["A", "C"]}
        elapsed["E"] = perf_counter() - start + elapsed["A"] + elapsed["C"]
        start = perf_counter()
        linked = list(dict.fromkeys(neighbor for seed in all_arms["E"][:12]
                                    for neighbor in self.links.neighbors(seed)[:4]))
        all_arms["F"] = merge(all_arms["E"], linked)
        work["F"] = {"linked_candidates": len(linked), "seeds": min(len(all_arms["E"]), 12)}
        elapsed["F"] = perf_counter() - start + elapsed["E"]
        start = perf_counter()
        initial = joint(all_arms["F"], query, self.links, TOKEN_BUDGETS[0], count)
        missing = backlog(query, initial)
        extra, total = [], 0
        if missing:
            follow = query.focus + " " + " ".join(sorted(set().union(*(KINDS[kind] for kind in missing))))
            hits, meta = self.lexical.retrieve(Query(follow, query.focus).input())
            total = meta["queries"]
            extra = [item for item in self.items(hits) if item.kinds.intersection(missing)]
        all_arms["G"] = merge(all_arms["F"], extra)
        work["G"] = {"missing_facets": missing, "new_query_count": total, "gap_candidates": len(extra)}
        elapsed["G"] = perf_counter() - start + elapsed["F"]
        return all_arms, elapsed, work
