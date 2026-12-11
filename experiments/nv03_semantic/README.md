# NV-03.2 Semantic Probe

This probe compares two already compiled read-only contracts over explicit synthetic states. It uses the Capability Compiler v0.4 interpreter, shares the pilot's synthetic read adapter and never calls a model. It compares returned values, requested table columns, metric values and units, while ignoring presentation titles and labels. It preserves row multiplicity and order. `find_counterexample` returns the first state where outputs differ, `equivalent_on_bounded_states` when all supplied states agree, or `inconclusive` when either contract fails to compile or execute.

The P08 domain contains four company values, both active states and both contact kinds. That yields 16 one-row worlds. The smallest discovered difference is a contact in company 2 whose `is_company` flag is true. The reference returns the contact by name. The model's candidate excludes it with an unrequested `is_company = false` predicate. Tests also cover date boundaries, nullable dates, enum values, aggregate counts, duplicate rows, query limits and company scope.

Run the nine tests with:

```text
python -m unittest discover -s experiments/nv03_semantic -v
```

Run the P08 integration with the original private pilot evidence in `.nv03-private/run-001/P08-1.json`:

```text
python experiments/nv03_semantic/demo_p08.py
```

The demo verifies that the local addon matches frozen commit `fec194f` before compiling either candidate. It reads the private original P08 candidate and the private corrected candidate locally, then checks each against an explicit active-contact reference without printing their source or traces. `python experiments/nv03_semantic/benchmark.py` measures 31 runs per candidate. The defective candidate usually stops after its eighth state. The corrected candidate checks all sixteen. The original attachment named NV-03.2 Semantic Probe ZIP was not available in the workspace, so this is an implementation of its described interface using the existing pilot adapter. The frozen v0.4 addon itself is unmodified.
