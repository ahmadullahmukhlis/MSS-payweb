# Validated queue handler payload adapter

Register this adapter with Queue.register to validate payloads before executing a handler. Invalid payloads follow the existing queue failure and retry behavior. Use strict Pydantic models where coercion is undesirable.

Run `pytest tests/test_queue_handler_typed_validation.py`.
