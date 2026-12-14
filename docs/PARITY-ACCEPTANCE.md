# Functional parity acceptance inventory

This checklist is an initial scoped engineering baseline against Laravel 13.x documentation and the previously selected 33 package workstreams. It is not an exhaustive count of Laravel's API surface and must be expanded when individual upstream sections are audited. Python-native functional equivalents are the target, not PHP source or syntax compatibility.

Run `python scripts/parity_acceptance.py` for the remaining scoped acceptance count, or `python scripts/parity_acceptance.py --group socialite` for a workstream. The optional `--require-complete` gate returns nonzero while any tracked criterion is unresolved. The checker validates the ledger structure, not the remote truth of CI evidence; a maintainer must review successful run results before setting a criterion to verified.

Initial inventory: 164 criteria across 51 workstreams (33 package and 18 core). 40 cite existing implementations, 34 cite open PRs, and 90 require detailed assessment. No acceptance criterion is marked verified on creation. This does not imply all unresolved criteria are missing code. Each verified entry requires a reviewed exact commit, successful CI run and named acceptance checks.

The currently observed failures of the Framework tests and Companion distribution validation runs returned no jobs, so there is no job-level diagnostic evidence available. Do not disable tests or rewrite acceptance status to hide failures. Resolve GitHub Actions execution/billing/settings or workflow errors using the actual repository diagnostics before declaring release readiness.

References: the linked Laravel 13.x documentation index and selected package documentation in PARITY-ACCEPTANCE.json. Pin the upstream release/driver versions during each detailed audit. The existing PARITY.md is a historical roadmap and must not be treated as a current tested-feature census.
