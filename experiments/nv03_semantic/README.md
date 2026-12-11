# NV-03.2.2 — Semantic Requirement Extraction

This remains a read-only experiment. It uses the v0.4 compiler and interpreter as frozen dependencies. It does not import writes, call an LLM, or use the reserved 72 cases.

## Versioned obligations

`obligations.schema.json` defines schema `1.0.0`. Each atomic claim is marked `mandatory`, `preference`, `ambiguous`, or `unknown`. Mandatory and preference claims need at least one evidence reference. Ambiguous and unknown claims need a clarification question and force an inconclusive result until resolved.

Evidence points to a source ID and exact excerpt. User requests and clarifications can be checked against a caller supplied source registry. Approved definitions and security policies additionally require an authoritative registry record, approver, and matching SHA-256 digest. Text written by an extractor or its explanation is not an authoritative registry record.

`extractor.py` is intentionally narrow. It recognizes a small Spanish contact-list pattern, quotes the matched text, and requires an approved mapping from “contactos” to a technical model. Unmapped entities, missing scope, unstated ordering, and exhaustiveness remain unknown. It is an experiment, not a general language parser.

## Structural verification

`requirements.py` compares entity, grain, scope, predicate set, output fields, aggregation, ordering, and row limits against the compiled source. It identifies omitted conditions and unjustified filters. Unresolved claims, invalid provenance, compile or permission failures, and missing evidence return `inconclusive`. If a bounded state set runs successfully, the status is `consistent_on_bounded_states`, never a universal proof.

The probe compares every declared output and supports several query models. Ordering can be ignored when the request leaves it unspecified. Empty states are explicit. Greedy row deletion minimizes returned counterexamples while retaining a distinguishing result. Permission denials are inconclusive. The state generator uses field types, enum members, explicit predicate literals, and numeric/date neighbors, then adds an empty state. Its Cartesian product is capped at 128 records per model.

## Validation and measurements

```text
python -m unittest discover -s experiments/nv03_semantic -v
python experiments/nv03_semantic/evaluate.py
python experiments/nv03_semantic/demo_p08.py
```

The public test suite has 45 unit and negative-control cases. The hand-adjudicated structural evaluation uses 10 curated cases. `evaluation_public.json` records exact status accuracy, structural precision and recall, false positives and negatives, inconclusive outcomes, latency, and model cost. The evaluation makes zero model calls, so estimated model cost is zero. Its measurements do not estimate general natural-language extraction accuracy.

The experiment follows VeriSpecGen's design ideas of atomic requirement decomposition and requirement-linked tests, while keeping evidence admissibility separate from a model's generated rationale: [paper](https://arxiv.org/abs/2604.10392), [project description](https://spec.verina.io/).

P08 remains the original 16-state bounded demonstration: the flawed candidate is distinguished by an active contact in company 2 with `is_company = true`; the corrected candidate matched the explicit reference over those 16 states. That result remains bounded to those states. The private evidence stays local and is not included in the public evaluation.
