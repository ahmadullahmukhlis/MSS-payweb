# MSS PyWeb collections

Fluent collections and bounded lazy batching. Illuminate-inspired companion using the matching core.

Iterate bounded_batches(rows, size=100, maximum=10000) to process collections incrementally. Exceeding the total limit raises when the iterator is consumed; earlier batches may already have been processed. No memory-size or execution-time guarantee.

Build with `python -m build packages/collections` and install with the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
