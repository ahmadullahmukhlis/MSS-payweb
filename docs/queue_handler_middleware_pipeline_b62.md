# Support single-use middleware continuations and bounded registration

Single-use mode is opt-in for compatibility. Middleware remains synchronous; it is not a cross-worker delivery guarantee.

Ten regression cases cover normal, boundary and failure behavior.

Run `pytest tests/test_queue_handler_middleware_pipeline.py tests/test_queue_handler_middleware_pipeline_b62.py`.
