# Enforce a separate per-run agent tool invocation budget

Agent supports an optional per-run tool-call budget independent of the existing maximum model steps. The budget is checked before invoking a tool; zero permits answer-only runs.
