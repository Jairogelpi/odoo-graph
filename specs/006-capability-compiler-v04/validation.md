# Capability Compiler v0.4 validation

## Offline conformance

On 11 December 2026, 30 tests passed with `jsonschema==4.24.0` and zero failures, errors or skips. Coverage includes legacy Source 1.0 contracts, the Source and IR 1.1 schemas, typed membership and null semantics, and explicit company scope with a global query limit. The annotated baseline tag records the GitHub Actions run for the release commit.

## Odoo 20 integration

The module upgrade on Odoo `20.0+e-20261202` passed all 20 post-install tests on `inv00_capability_studio_validation`. Local build log `build_20261211-124932_odoo20_manual.log` records the successful upgrade, test run and restart. The 35 tracked addon files matched their deployed copies by SHA-256. `/web/health` returned HTTP 200 and the latest 60 container log lines contained no errors, critical messages or tracebacks.

The synthetic multi-company test grants the initiating user access to A and B while their session is active only in A. An explicit A+B query returns records from both companies, excludes shared records and applies one limit across the result. Single-company requests return only their assigned records. Revoking B invalidates execution with the previously compiled IR, and an A+B request from a B-only user is denied in full. The existing suite also exercises legacy active-company reads.

## Regression against the original holdout

The private regression recorded in the handoff reports all eight functional checks passing (H01–H08) for the explicit A+B Source 1.1 contract, with no fixture records persisted. The literal score under the original rubric is **85/100**. The rubric reserves 15 points for reuse with an unchanged compiler core, and v0.4 changes the type checker and interpreter. The frozen v0.3 scores remain **15/100** for the first contract and **90/100** for the corrected contract.

The aggregate holdout result comes from the private run recorded before the final review fixes. The final candidate reran the offline and Odoo synthetic suites. The next independent holdout remains pending.

## Review and reuse

The review compared the full diff with `d9a29e1`, including the two schemas, the workflow, and the path from metadata discovery to Odoo reads. It resolved malformed version and scope values escaping as Python exceptions, membership over Date and DateTime lists reaching the ORM with invalid conversion, and negated predicates treating zero as missing for non-optional numeric fields. The release suites exercise malformed version and scope values, negative membership over datetimes, and a negative comparison against zero. The compiler checks model read access before inspecting company ownership.

| Production component | Lines added | Lines removed |
| --- | ---: | ---: |
| Compiler | 90 | 27 |
| Interpreter | 17 | 12 |
| Odoo read adapter | 57 | 24 |
| Type discovery | 38 | 0 |
| Capability model method | 6 | 0 |
| Addon manifest | 1 | 1 |

Counts use `git diff --numstat`. The seven registered primitives run through the same interpreter, with zero new primitives and zero business-scenario dispatch branches.

Explicit scope requires a readable, direct `company_id` on the queried model. It excludes shared records and rejects monetary fields until a cross-company currency policy is defined. The compiler stays read-only.

## Performance against v0.3

`python specs/006-capability-compiler-v04/benchmark.py` compares `d9a29e1` with the release candidate on the three unchanged Source 1.0 contracts and the same synthetic adapter. Compilation starts from JSON bytes. Interpretation starts from a compiled plan and includes IR validation, recompilation, the synthetic read and rendering. The benchmark checks equality of the complete rendered outputs across versions. Each series alternates version order across nine paired batches per contract and phase, with 30 warm-up calls and 200 measured calls per batch. Values are medians of batch means in milliseconds per operation. Host: Windows 11, Core i7-1365U, Python 3.14.10.

| Contract | Phase | Series 1 v0.3 → v0.4 | Change | Series 2 v0.3 → v0.4 | Change |
| --- | --- | ---: | ---: | ---: | ---: |
| Collections | Compile | 0.669 → 0.738 | +10.3% | 1.186 → 1.218 | +2.7% |
| Collections | Interpret | 1.069 → 1.394 | +30.4% | 1.775 → 1.890 | +6.5% |
| CRM | Compile | 0.821 → 0.841 | +2.4% | 1.359 → 1.499 | +10.3% |
| CRM | Interpret | 1.209 → 1.293 | +7.0% | 2.416 → 2.256 | −6.7% |
| Inventory | Compile | 0.770 → 0.917 | +19.0% | 2.317 → 1.843 | −20.4% |
| Inventory | Interpret | 1.318 → 1.321 | +0.3% | 5.507 → 5.574 | +1.2% |

Collections cost more in both series, with an observed interpretation increase of 0.12–0.33 ms. The host timings varied substantially between series and some comparisons changed direction. The data support identical outputs on these contracts and quantify the observed local timings. They do not establish an overall release latency delta. This benchmark does not include PostgreSQL, Odoo ORM latency or explicit multi-company requests. Explicit scope has no equivalent operation in v0.3.
