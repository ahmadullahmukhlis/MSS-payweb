# Add bounded embedding input validation with optional vector response contracts

Existing module enhancement; review stricter validation boundaries when upgrading.

```python
BoundedEmbeddingProvider(provider,max_bytes=4096,dimension=768)
```

## Regression contracts
1. legacy
2. exact bytes
3. byte overflow
4. invalid unicode
5. blank
6. dimension match
7. dimension mismatch
8. nonfinite
9. boolean vector
10. completion forwarded

Run `python -m pytest tests/test_ai_embedding_input_byte_limit.py tests/test_ai_embedding_input_byte_limit_b45.py`.
