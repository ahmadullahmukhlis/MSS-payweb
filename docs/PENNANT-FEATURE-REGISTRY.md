# Feature registry

Declare named Feature definitions with deterministic rollout percentages in basis points and optional principal eligibility policies. Features.snapshot evaluates all selected flags using one persistent assignment query; explicit assignments override rollout, but never bypass eligibility. Pass trusted server-side identity and principal values. Results are a point-in-time snapshot; do not use flags as authorization. Arbitrary rich feature values, distributed invalidation and administrative rollout UI are still separate.
