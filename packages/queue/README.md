# MSS PyWeb queue

Transactional job dispatch and worker services. Laravel Illuminate-inspired companion distribution using the matching core.

enqueue_batch(queue, items) accepts registered job name, JSON payload and delay tuples. It owns a single transaction, bounds aggregate payload size and validates all items before dispatch. Callers remain responsible for authorization and worker configuration.

Build with `python -m build packages/queue`. Install with matching core wheel. Not published to PyPI. Full Laravel parity is not claimed.
