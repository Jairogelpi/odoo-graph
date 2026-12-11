# NV-03.1 pilot harness

The harness exercises Capability Compiler v0.4 at `fec194fbe8ff173d081ee1fd533ea0c880b0f362`. Every invocation checks the frozen addon tree against that commit. The pilot uses 18 public development requests and a local, hand-authored oracle. The oracle contains reference contracts, scripted clarification turns, distinguishable synthetic states and expected outputs. No future cases are used.

## Run

```text
python experiments/nv03/pilot.py
python -m unittest discover -s experiments/nv03 -v
python experiments/nv03/pilot.py --oracle .nv03-private/oracle.py
python experiments/nv03/pilot.py --oracle .nv03-private/oracle.py --run-dir .nv03-private/run-001 --workers 4
python experiments/nv03/summarize.py .nv03-private/run-001
```

The first two commands also run in CI, without a model or private files. The third validates each reference execution against independently specified expected results. The fourth calls the real Codex CLI and requires a logged-in session. An identical manifest and run directory resume at the case boundary. Use a fresh directory for a new run. The oracle SHA-256, data, harness, environment and CLI versions are recorded in the manifest. Reproducing the measured pilot requires the private oracle and access to the same exposed model identifier. Provider sampling parameters and the internal build behind that identifier are unavailable through the CLI.

## Experimental control

- A receives the common instructions and the case. B receives the same material plus a snapshot of the caller-authorized synthetic types and operations. The snapshot derives field capabilities from the frozen compiler. This isolates access to typed evidence. It does not measure candidate retrieval from an installed Odoo registry.
- C and D reuse the exact first B answer. Both receive the rejected candidate and can retry twice. C also receives the compiler diagnostic. Repair stops on a concrete authorization failure. The first A/B order and the C/D repair order are seeded. A and B have one initial candidate. The same two scripted clarification cases are used across arms, and follow-up calls are logged separately.
- Each model invocation runs in an isolated temporary directory with only the response schema. User configuration, shell, plugins, apps and web search are disabled. The runner rejects unexpected item types and requires the provider's end-of-turn usage event. It sends the case, admitted synthetic metadata and permitted diagnostics. The local evaluator keeps expected outputs, private rows and reference contracts to itself.
- Admissibility uses the frozen compiler. Semantics uses independent expected values, row multiplicity, output shape, requested ordering and effective company scope across multiple synthetic states. Intent has a narrower, separate grain-and-scope check. Clarification scoring includes a manual inspection of the question in this pilot. The adapter exposes no write operation. Negative controls in CI exercise denied company and field requests and a compile-valid predicate omission.

Per-case files record the full prompt, candidate, usage, latency, request thread ID, compiler outcome, retries, and result on each state. In the aggregate, shared calls are charged to each arm for comparative resource accounting, and counted once in distinct resource use. USD equivalent is calculated at the published short-context standard API rates using CLI-reported token counts. The signed-in Codex session exposes usage, rather than a per-call USD invoice. Latency includes CLI startup and provider time in a four-worker run. [GPT-6.2 Sol pricing](https://developers.openai.com/api/docs/models/gpt-6.2-sol)

The public [pilot report](../../reports/NV-03.1-piloto.md) and its individual outcome table are separate from the local transcripts and oracle. The public dataset contains only development prompts. Results from the direct Odoo agent comparator would require a separately controlled run with the same identity and independent oracle.
