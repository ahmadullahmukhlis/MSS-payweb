# MSS PyWeb pipeline

Composable synchronous middleware and single-use continuations. Illuminate-inspired companion using the matching core.

Pipeline(steps).run(value, destination) executes synchronous middleware in order, allowing short-circuiting and enforcing a single-use continuation. It reuses the existing JobPipeline runtime. Middleware is trusted application code.

Build with `python -m build packages/pipeline` and install alongside the matching core wheel. Not yet published to PyPI. Full Laravel parity is not claimed.
