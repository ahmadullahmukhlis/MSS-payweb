# Add strict and context-aware typed queue handler modes

Updates existing framework functionality. New optional parameters preserve the default calling convention.

```python
queue.register('job',validated_handler(Payload,handler,strict=True,with_context=True),with_context=True)
```

## Regression contracts
1. validated payload
2. legacy coercion
3. strict rejection
4. strict valid
5. context forwarded
6. context typed
7. invalid no call
8. handler error
9. invalid schema
10. invalid mode

Run `python -m pytest tests/test_queue_handler_typed_validation.py tests/test_queue_handler_typed_validation_b42.py`.
