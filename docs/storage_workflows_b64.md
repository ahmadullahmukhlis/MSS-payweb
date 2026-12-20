# Expose bounded local storage text JSON and cross-disk copy workflows

Legacy text and JSON defaults remain unbounded for compatibility. Callers should supply explicit byte budgets for untrusted content. Create-only copying requires a compatible destination.

Ten regression cases.

Run `pytest tests/test_storage_workflows.py tests/test_storage_workflows_b64.py`.
