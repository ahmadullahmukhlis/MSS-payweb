# MSS PyWeb validation

Rule-based request validation and atomic bounded batch validation. Laravel Illuminate-inspired companion distribution using the matching core.

Use validate_batch(Validator({'name': 'required|string'}, reject_unknown=True), rows) for bounded validation of multiple records. A batch with any invalid record raises an indexed error and returns no partial result. It performs no persistence.

Build with `python -m build packages/validation`. Install with the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
