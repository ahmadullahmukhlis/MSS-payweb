# Composable queue handler middleware

Register JobPipeline as a normal synchronous Queue handler. Trusted middleware can validate, instrument or transform payloads and must invoke the continuation at most once. Exceptions propagate into the existing retry mechanism. Context-aware handlers need a separate adapter.

Run `pytest tests/test_queue_handler_middleware_pipeline.py`.
